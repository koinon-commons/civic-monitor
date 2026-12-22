"""Probability that a natural frequency has shifted, and the false-alarm rate.

For each mode the new period's mean frequency gets a posterior built from the
baseline's posterior draws (mean, temperature slope, window scatter) and the
new period's per-window frequencies. The reported probability is the posterior
probability that the relative shift exceeds the owner's threshold in size. An
alarm is raised when that probability exceeds ``alarm_probability``; the
false-alarm rate of that rule is computed by simulating no-change periods from
the baseline posterior. See ``docs/change.md`` and ``docs/METHODS.md``.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from koinon_schema.models import Quantity
from koinon_schema.provenance import Provenance, combine

from civic_monitor.baseline import Baseline, ModeBaseline
from civic_monitor.identify import ModalEstimate

# DEFAULT tuning choices (tag DEFAULT).
ALARM_PROBABILITY_DEFAULT = 0.95
N_SAMPLES_DEFAULT = 1000
N_SIM_DEFAULT = 2000
N_BATCHES = 20
WILSON_Z = 1.959964  # standard normal 97.5 % point, for a 95 % Monte Carlo interval


class ChangeError(ValueError):
    """Raised when the new period cannot be compared with the baseline."""


@dataclass
class ModeChange:
    """Change result for one mode.

    Attributes
    ----------
    mode_index : int
        Index into the ascending frequency list.
    shift_rel : Quantity
        Posterior of the relative shift ``f_new / f_baseline - 1`` at equal
        temperature, dimensionless (fraction, not percent), with posterior
        samples and a central 95 % interval.
    probability : Quantity
        Posterior probability that ``|shift| > threshold``, dimensionless in
        [0, 1]. Samples are the probabilities of equal batches of posterior
        draws; the interval is a 95 % Monte Carlo interval. Both reflect only
        the number of draws, not model error.
    alarm : bool
        Whether the probability exceeds the alarm probability.
    false_alarm_rate : Quantity
        Probability that the alarm rule fires when nothing has changed, in
        [0, 1], for this threshold, number of new windows and baseline. The
        interval is a 95 % Monte Carlo interval from the simulation count.
    """

    mode_index: int
    shift_rel: Quantity
    probability: Quantity
    alarm: bool
    false_alarm_rate: Quantity


@dataclass
class ChangeResult:
    """Change results for one sensor and one new period.

    Attributes
    ----------
    sensor_id : str
        Sensor label.
    provenance : Provenance
        Inherited from the baseline and the new estimate (least direct wins).
    threshold : float
        Owner's relative-shift threshold, dimensionless (0.02 means 2 %).
    alarm_probability : float
        Probability above which a mode raises an alarm.
    n_windows_new : int
        Number of valid windows in the new period.
    modes : list of ModeChange
        One per mode, ascending frequency.
    seed : int
        Seed of the random generator used for every draw.
    notes : list of str
        Plain-language remarks on assumptions.
    """

    sensor_id: str
    provenance: Provenance
    threshold: float
    alarm_probability: float
    n_windows_new: int
    modes: list[ModeChange]
    seed: int
    notes: list[str] = field(default_factory=list)


def _wilson(k: int, n: int) -> tuple[float, float]:
    """95 % Wilson score interval for ``k`` successes in ``n`` trials."""
    p = k / n
    z2 = WILSON_Z**2
    centre = (p + z2 / (2 * n)) / (1.0 + z2 / n)
    half = WILSON_Z * np.sqrt(p * (1 - p) / n + z2 / (4 * n * n)) / (1.0 + z2 / n)
    return float(max(centre - half, 0.0)), float(min(centre + half, 1.0))


def _prob_quantity(indicator: np.ndarray, prov: Provenance, note: str) -> Quantity:
    """Probability from a 0/1 array, with batch samples and a Monte Carlo interval."""
    n = indicator.size
    batches = np.array_split(indicator.astype(float), N_BATCHES)
    return Quantity(
        value=float(indicator.mean()),
        unit="probability",
        provenance=prov,
        std_dev=float(np.std([b.mean() for b in batches], ddof=1)),
        samples=[float(b.mean()) for b in batches],
        interval=_wilson(int(indicator.sum()), n),
        source_note=note,
    )


def _mode_change(
    mode: ModeBaseline,
    y_new: np.ndarray,
    temp_offset: float,
    threshold: float,
    alarm_probability: float,
    n_samples: int,
    n_sim: int,
    prov: Provenance,
    rng: np.random.Generator,
) -> ModeChange:
    """Change result for one mode.

    Draws the new period's mean from the baseline posterior (window scatter taken from the
    baseline, divided by the square root of the number of new windows), converts it to a
    relative shift at equal temperature, and returns the probability that the shift exceeds
    ``threshold``. The false-alarm rate comes from ``n_sim`` simulated unchanged periods.
    """
    n_new = y_new.size
    mu0, b0, s0 = mode.draw(n_samples, rng)
    ybar = float(np.mean(y_new))
    z = rng.standard_normal(n_samples)
    mu_new = ybar - b0 * temp_offset + s0 / np.sqrt(n_new) * z
    shift = mu_new / mu0 - 1.0
    big = np.abs(shift) > threshold
    lo, hi = np.percentile(shift, [2.5, 97.5])
    shift_q = Quantity(
        value=float(np.mean(shift)),
        unit="fraction",
        provenance=prov,
        std_dev=float(np.std(shift, ddof=1)),
        samples=[float(v) for v in shift],
        interval=(float(lo), float(hi)),
        source_note="posterior of relative frequency shift at equal temperature",
    )
    prob_q = _prob_quantity(big, prov, f"P(|shift| > {threshold:g}), {n_samples} posterior draws")

    mu_t, b_t, s_t = mode.draw(n_sim, rng)
    ybar_sim = mu_t + b_t * temp_offset + s_t / np.sqrt(n_new) * rng.standard_normal(n_sim)
    z_post = rng.standard_normal((n_sim, n_samples))
    mu_new_sim = (ybar_sim[:, None] - b0[None, :] * temp_offset) + s0[None, :] / np.sqrt(
        n_new
    ) * z_post
    p_sim = np.mean(np.abs(mu_new_sim / mu0[None, :] - 1.0) > threshold, axis=1)
    fired = p_sim > alarm_probability
    far_q = _prob_quantity(
        fired,
        prov,
        f"alarm rate over {n_sim} simulated no-change periods of {n_new} windows",
    )
    return ModeChange(
        mode.mode_index, shift_q, prob_q, bool(prob_q.value > alarm_probability), far_q
    )


def detect_change(
    baseline: Baseline,
    estimate: ModalEstimate,
    threshold: float,
    seed: int,
    alarm_probability: float = ALARM_PROBABILITY_DEFAULT,
    n_samples: int = N_SAMPLES_DEFAULT,
    n_sim: int = N_SIM_DEFAULT,
) -> ChangeResult:
    """Probability that each frequency has shifted by more than a threshold.

    Model: the new period's window frequencies have mean ``mu_new`` (at the
    baseline's temperature relation) and the baseline's window scatter; the
    posterior of ``mu_new`` uses the baseline's posterior draws of scatter and
    temperature slope. The shift is ``mu_new / mu_baseline - 1``.

    Parameters
    ----------
    baseline : Baseline
        From :func:`civic_monitor.baseline.build_baseline`.
    estimate : ModalEstimate
        From :func:`civic_monitor.identify.identify` on the new period, same
        sensor and same number of modes.
    threshold : float
        Relative shift, dimensionless, above which a change counts (0.02 is
        2 %). Set by the owner; there is no default.
    seed : int
        Seed for all draws. It is stored in the result.
    alarm_probability : float
        An alarm is raised when the change probability exceeds this value.
        Provenance of the default: ``DEFAULT``.
    n_samples : int
        Posterior draws for the change probability.
    n_sim : int
        Simulated no-change periods for the false-alarm rate.

    Returns
    -------
    ChangeResult
        Per mode: relative shift, change probability and false-alarm rate, all
        ``Quantity`` objects with samples or an interval, tagged with the least
        direct provenance of the inputs. The false-alarm rate holds only if
        window scatter is unchanged, windows are independent, and the baseline
        model is right; it is a property of the model, not a guarantee.

    Raises
    ------
    ChangeError
        If sensors or mode counts differ, there are fewer than 2 new windows,
        a threshold or probability is out of range, or the baseline has a
        temperature term and the new period has no temperatures.
    """
    if threshold <= 0.0:
        raise ChangeError("threshold must be positive")
    if not 0.0 < alarm_probability < 1.0:
        raise ChangeError("alarm_probability must lie strictly between 0 and 1")
    if estimate.sensor_id != baseline.sensor_id:
        raise ChangeError("baseline and new period are from different sensors")
    n_modes = len(baseline.modes)
    if estimate.window_freq_hz.shape[1] != n_modes:
        raise ChangeError(
            f"new period has {estimate.window_freq_hz.shape[1]} modes, baseline has {n_modes}"
        )
    n_new = estimate.window_freq_hz.shape[0]
    if n_new < 2:
        raise ChangeError("at least 2 valid windows are needed in the new period")
    prov = combine([baseline.provenance, estimate.provenance])
    rng = np.random.default_rng(seed)
    notes = ["window scatter is assumed unchanged from the baseline"]
    modes: list[ModeChange] = []
    for mode in baseline.modes:
        offset = 0.0
        if mode.temp_slope_hz_per_c is not None and mode.reference_temp_c is not None:
            if estimate.window_temp_c is None:
                raise ChangeError("baseline has a temperature term but the new period has none")
            offset = float(np.mean(estimate.window_temp_c)) - mode.reference_temp_c
        modes.append(
            _mode_change(
                mode,
                estimate.window_freq_hz[:, mode.mode_index],
                offset,
                threshold,
                alarm_probability,
                n_samples,
                n_sim,
                prov,
                rng,
            )
        )
    return ChangeResult(
        estimate.sensor_id, prov, threshold, alarm_probability, n_new, modes, seed, notes
    )
