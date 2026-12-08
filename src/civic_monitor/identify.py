"""Estimate natural frequencies from ambient vibration.

Method: Welch power spectral density per fixed-length window, averaged across
windows, with peaks picked from the average and refined by a parabola through
the log of the velocity spectrum (acceleration spectrum divided by f squared).
Uncertainty comes from resampling whole windows with replacement (bootstrap),
repeating the peak search on every resample; the percentile interval is widened
for the small number of windows (see ``interval_widening``).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from koinon_schema.models import Quantity
from koinon_schema.provenance import Provenance
from scipy.signal import find_peaks, welch
from scipy.stats import norm
from scipy.stats import t as student_t

from civic_monitor.ingest import AccelRecord


class IdentifyError(ValueError):
    """Raised when a record cannot support frequency identification."""


# DEFAULT tuning choices (tag DEFAULT). None comes from a paper or a standard.
WINDOW_S_DEFAULT = 60.0
SEGMENT_S_DEFAULT = 30.0
N_MODES_DEFAULT = 3
N_BOOT_DEFAULT = 1000
LEVEL_DEFAULT = 0.95
MIN_WINDOWS_DEFAULT = 6
BAND_MIN_HZ_DEFAULT = 0.5
HALFWIDTH_NEIGHBOUR_FRACTION = 0.4
HALFWIDTH_RELATIVE_CAP = 0.15


@dataclass
class ModalEstimate:
    """Natural-frequency estimates for one sensor over one period.

    Attributes
    ----------
    sensor_id : str
        Sensor label.
    provenance : Provenance
        Inherited from the input record, so any ``SYNTHETIC`` input gives a
        ``SYNTHETIC`` estimate.
    frequencies : list of Quantity
        One per mode, ascending, in hertz. ``value`` is the peak of the
        all-window mean spectrum; ``samples`` are the bootstrap peaks;
        ``interval`` is the central percentile interval at ``level``, widened
        about the value by ``interval_widening``; ``std_dev`` is the raw
        bootstrap standard deviation. The interval represents sampling
        variability across windows only. It does not include sensor bias or
        model error. Measured coverage is stated in ``docs/METHODS.md``.
    window_freq_hz : numpy.ndarray
        Per-window peak frequency in hertz, shape ``(n_windows, n_modes)``,
        for valid windows only. Used by the baseline.
    window_start_s : numpy.ndarray
        Start time of each valid window, in seconds.
    window_temp_c : numpy.ndarray or None
        Mean temperature in each valid window in degrees Celsius, if present.
    n_windows_total : int
        Windows that fit in the record, valid or not.
    skipped_windows : list of int
        Indices of windows left out because they contain a gap or are short.
    sample_rate_hz : float
        Rate implied by the median timestamp step, in hertz.
    window_s, segment_s : float
        Window and Welch segment lengths in seconds.
    level : float
        Coverage level of ``interval``.
    n_boot : int
        Number of bootstrap resamples.
    seed : int
        Seed of the resampling random generator.
    freqs_hz, mean_psd : numpy.ndarray
        Frequency axis and all-window mean spectrum (summed over axes),
        in hertz and squared input units per hertz.
    notes : list of str
        Plain-language remarks, for example fewer modes found than requested.
    """

    sensor_id: str
    provenance: Provenance
    frequencies: list[Quantity]
    window_freq_hz: np.ndarray
    window_start_s: np.ndarray
    window_temp_c: np.ndarray | None
    n_windows_total: int
    skipped_windows: list[int]
    sample_rate_hz: float
    window_s: float
    segment_s: float
    level: float
    n_boot: int
    seed: int
    freqs_hz: np.ndarray
    mean_psd: np.ndarray
    notes: list[str] = field(default_factory=list)


def interval_widening(n_windows: int, level: float) -> float:
    """Factor that widens a window-bootstrap percentile interval.

    Resampling ``n`` windows with replacement gives a spread smaller than the
    sampling spread by ``sqrt((n - 1) / n)``, and a spread estimated from ``n``
    windows is itself uncertain, which a normal quantile ignores. The factor
    is ``sqrt(n / (n - 1)) * t(level, n - 1) / z(level)``: the first term
    undoes the resampling shrinkage, the second replaces the normal quantile
    by the Student quantile with ``n - 1`` degrees of freedom.

    Parameters
    ----------
    n_windows : int
        Number of windows resampled, at least 2.
    level : float
        Coverage level of the interval, in (0, 1).

    Returns
    -------
    float
        Dimensionless factor, greater than 1. It multiplies the distance from
        the point estimate to each interval end. It is a deterministic
        function of its inputs, so it carries no uncertainty and no tag.
    """
    p = 0.5 + 0.5 * level
    return float(
        np.sqrt(n_windows / (n_windows - 1.0)) * student_t.ppf(p, n_windows - 1.0) / norm.ppf(p)
    )


def _parabolic_peak(freqs: np.ndarray, psd: np.ndarray, lo: int, hi: int) -> np.ndarray:
    """Peak frequency in ``freqs[lo:hi+1]`` for each row of ``psd``.

    Parameters
    ----------
    freqs : numpy.ndarray
        Frequency axis in hertz, shape ``(nf,)``.
    psd : numpy.ndarray
        Spectra, shape ``(rows, nf)``.
    lo, hi : int
        Inclusive index range of the search band.

    Returns
    -------
    numpy.ndarray
        Refined peak frequency in hertz per row. A parabola is fitted through
        the log spectrum at the maximum and its two neighbours; at the edge of
        the spectrum the grid frequency is returned.
    """
    sub = psd[:, lo : hi + 1]
    k = np.argmax(sub, axis=1) + lo
    out = freqs[k].astype(float)
    inner = (k > 0) & (k < freqs.size - 1)
    rows = np.flatnonzero(inner)
    if rows.size:
        kk = k[rows]
        ym = np.log(np.maximum(psd[rows, kk - 1], 1e-300))
        y0 = np.log(np.maximum(psd[rows, kk], 1e-300))
        yp = np.log(np.maximum(psd[rows, kk + 1], 1e-300))
        denom = ym - 2.0 * y0 + yp
        shift = np.zeros_like(denom)
        ok = denom < 0.0
        shift[ok] = 0.5 * (ym[ok] - yp[ok]) / denom[ok]
        shift = np.clip(shift, -0.5, 0.5)
        df = freqs[1] - freqs[0]
        out[rows] = freqs[kk] + shift * df
    return out


def _window_spectra(
    record: AccelRecord, fs: float, window_s: float, segment_s: float
) -> tuple[np.ndarray, np.ndarray, list[int], np.ndarray, np.ndarray | None, int]:
    """Welch spectrum (summed over axes) of every gap-free window.

    Returns
    -------
    tuple
        ``(freqs, spectra, skipped, starts, temps, n_total)``.
    """
    t = record.time_s
    n_total = int(np.floor((t[-1] - t[0] + 1.0 / fs) / window_s + 1e-9))
    expected = int(round(window_s * fs))
    nperseg = int(round(segment_s * fs))
    spectra: list[np.ndarray] = []
    starts: list[float] = []
    temps: list[float] = []
    skipped: list[int] = []
    freqs = np.array([])
    for k in range(n_total):
        t0 = t[0] + k * window_s
        i0, i1 = np.searchsorted(t, [t0, t0 + window_s], side="left")
        seg_t = t[i0:i1]
        if seg_t.size < expected - 2 or (seg_t.size > 1 and np.max(np.diff(seg_t)) > 1.5 / fs):
            skipped.append(k)
            continue
        freqs, pxx = welch(
            record.accel[i0:i1],
            fs=fs,
            nperseg=nperseg,
            noverlap=nperseg // 2,
            detrend="constant",
            axis=0,
        )
        spectra.append(pxx.sum(axis=1))
        starts.append(float(t0))
        if record.temperature_c is not None:
            temps.append(float(np.mean(record.temperature_c[i0:i1])))
    temp_arr = np.asarray(temps) if record.temperature_c is not None else None
    return freqs, np.asarray(spectra), skipped, np.asarray(starts), temp_arr, n_total


def identify(
    record: AccelRecord,
    seed: int,
    n_modes: int = N_MODES_DEFAULT,
    window_s: float = WINDOW_S_DEFAULT,
    segment_s: float = SEGMENT_S_DEFAULT,
    n_boot: int = N_BOOT_DEFAULT,
    level: float = LEVEL_DEFAULT,
    band_hz: tuple[float, float] | None = None,
    min_windows: int = MIN_WINDOWS_DEFAULT,
) -> ModalEstimate:
    """Estimate the first natural frequencies of a structure from one record.

    Parameters
    ----------
    record : AccelRecord
        Ambient-vibration record, acceleration in any consistent unit.
    seed : int
        Seed for the bootstrap. It is stored in the result.
    n_modes : int
        Number of spectral peaks to report, chosen by prominence and returned
        in ascending frequency order.
    window_s, segment_s : float
        Window length (the resampling unit) and Welch segment length, in
        seconds. Provenance of the defaults: ``DEFAULT``.
    n_boot : int
        Number of bootstrap resamples of whole windows.
    level : float
        Coverage level of the reported interval, in (0, 1).
    band_hz : tuple of float or None
        Search band in hertz. Default: from 0.5 Hz (``DEFAULT``) to 40 % of the
        sample rate.
    min_windows : int
        Fewest valid windows allowed. Fewer cannot support a resampling
        interval, so an error is raised instead.

    Returns
    -------
    ModalEstimate
        Frequencies in hertz as ``Quantity`` objects with bootstrap samples,
        standard deviation and interval, tagged with the record's provenance.
        Windows containing a gap are skipped and listed, not repaired.

    Raises
    ------
    IdentifyError
        If time is not increasing, there are too few valid windows, or no
        spectral peak is found.
    """
    if record.n_samples < 16 or np.any(np.diff(record.time_s) <= 0.0):
        raise IdentifyError("record is too short or its time does not strictly increase")
    if not 0.0 < level < 1.0:
        raise IdentifyError("level must lie strictly between 0 and 1")
    fs = 1.0 / float(np.median(np.diff(record.time_s)))
    freqs, spectra, skipped, starts, temps, n_total = _window_spectra(
        record, fs, window_s, segment_s
    )
    nw = spectra.shape[0] if spectra.ndim == 2 else 0
    if nw < min_windows:
        raise IdentifyError(
            f"{nw} valid windows of {window_s:g} s; at least {min_windows} are needed "
            f"({len(skipped)} skipped for gaps)"
        )
    f_lo, f_hi = band_hz if band_hz is not None else (BAND_MIN_HZ_DEFAULT, 0.4 * fs)
    b_lo = int(np.searchsorted(freqs, f_lo))
    b_hi = int(np.searchsorted(freqs, f_hi))
    mean_psd = spectra.mean(axis=0)
    # Peaks are located on the acceleration spectrum, then refined on the velocity
    # spectrum (acceleration divided by f**2), whose peak sits at the natural
    # frequency for a damped mode under white force; the acceleration peak is
    # above it by a factor of about 1 + zeta**2.
    inv_f2 = np.zeros_like(freqs)
    inv_f2[freqs > 0.0] = freqs[freqs > 0.0] ** -2
    spectra = spectra * inv_f2
    mean_vel = spectra.mean(axis=0)
    peaks, props = find_peaks(mean_psd[b_lo : b_hi + 1], prominence=0.0)
    if peaks.size == 0:
        raise IdentifyError("no spectral peak found in the search band")
    keep = np.argsort(props["prominences"])[::-1][:n_modes]
    grid_idx = np.sort(peaks[keep]) + b_lo
    notes: list[str] = []
    if grid_idx.size < n_modes:
        notes.append(f"only {grid_idx.size} of {n_modes} requested peaks found")

    f0 = np.array(
        [
            float(
                _parabolic_peak(
                    freqs, mean_vel[None, :], max(i - 1, 0), min(i + 1, freqs.size - 1)
                )[0]
            )
            for i in grid_idx
        ]
    )

    bands: list[tuple[int, int]] = []
    for j, f in enumerate(f0):
        others = np.delete(f0, j)
        hw = HALFWIDTH_RELATIVE_CAP * f
        if others.size:
            hw = min(hw, HALFWIDTH_NEIGHBOUR_FRACTION * float(np.min(np.abs(others - f))))
        bands.append((int(np.searchsorted(freqs, f - hw)), int(np.searchsorted(freqs, f + hw))))

    rng = np.random.default_rng(seed)
    counts = rng.multinomial(nw, np.full(nw, 1.0 / nw), size=n_boot)
    boot_psd = counts @ spectra / nw

    quantities: list[Quantity] = []
    window_freqs = np.empty((nw, f0.size))
    alpha = 100.0 * (1.0 - level) / 2.0
    # Small-sample widening of the percentile interval (see docs/METHODS.md).
    widen = interval_widening(nw, level)
    for j, (lo, hi) in enumerate(bands):
        draws = _parabolic_peak(freqs, boot_psd, lo, hi)
        window_freqs[:, j] = _parabolic_peak(freqs, spectra, lo, hi)
        lo_q, hi_q = np.percentile(draws, [alpha, 100.0 - alpha])
        lo_q = f0[j] - widen * (f0[j] - lo_q)
        hi_q = f0[j] + widen * (hi_q - f0[j])
        quantities.append(
            Quantity(
                value=float(f0[j]),
                unit="Hz",
                provenance=record.provenance,
                std_dev=float(np.std(draws, ddof=1)),
                samples=[float(v) for v in draws],
                interval=(float(lo_q), float(hi_q)),
                source_note=(
                    f"Welch peak, {nw} windows of {window_s:g} s, "
                    f"{n_boot} window bootstraps, seed {seed}; interval at level {level:g}"
                ),
            )
        )
    return ModalEstimate(
        sensor_id=record.sensor_id,
        provenance=record.provenance,
        frequencies=quantities,
        window_freq_hz=window_freqs,
        window_start_s=starts,
        window_temp_c=temps,
        n_windows_total=n_total,
        skipped_windows=skipped,
        sample_rate_hz=fs,
        window_s=window_s,
        segment_s=segment_s,
        level=level,
        n_boot=n_boot,
        seed=seed,
        freqs_hz=freqs,
        mean_psd=mean_psd,
        notes=notes,
    )
