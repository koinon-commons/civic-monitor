"""Reference distribution of each natural frequency from an initial period.

Model, per mode, on the per-window peak frequencies of the initial period::

    f_w = mu + b * (T_w - T_ref) + e_w,    e_w ~ Normal(0, sigma^2)

``b`` is fitted only if the record has a temperature column with enough spread.
Parameters get the standard non-informative posterior for a linear model with
normal errors (flat prior on the coefficients, Jeffreys prior on sigma^2), so
every quantity comes with posterior samples.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from koinon_schema.models import Quantity
from koinon_schema.provenance import Provenance

from civic_monitor.identify import ModalEstimate

# DEFAULT tuning choices (tag DEFAULT).
MIN_WINDOWS_DEFAULT = 8
MIN_TEMP_RANGE_C_DEFAULT = 1.0
N_SAMPLES_DEFAULT = 1000
LEVEL_DEFAULT = 0.95


class BaselineError(ValueError):
    """Raised when the initial period cannot support a baseline."""


def _draw(
    beta_hat: np.ndarray,
    chol: np.ndarray,
    rss: float,
    dof: int,
    n: int,
    rng: np.random.Generator,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Draw ``n`` posterior samples of intercept, slope and scatter.

    Uses ``sigma^2 = rss / chi2_dof`` and ``beta | sigma^2 ~ N(beta_hat, sigma^2 (X'X)^-1)``
    (``chol`` is the Cholesky factor of ``(X'X)^-1``). Returns the intercept and slope in
    hertz and hertz per degree Celsius (slope zeros if no temperature term) and the scatter
    in hertz.
    """
    sigma2 = rss / rng.chisquare(dof, size=n)
    z = rng.standard_normal((n, beta_hat.size))
    beta = beta_hat + np.sqrt(sigma2)[:, None] * (z @ chol.T)
    slope = beta[:, 1] if beta.shape[1] > 1 else np.zeros(n)
    return beta[:, 0], slope, np.sqrt(sigma2)


@dataclass
class ModeBaseline:
    """Reference distribution for one mode.

    Attributes
    ----------
    mode_index : int
        Index into the estimate's ascending frequency list.
    n_windows : int
        Number of windows the fit used.
    reference_temp_c : float or None
        Temperature at which ``mean_hz`` applies, in degrees Celsius, or None
        if no temperature term was fitted.
    mean_hz : Quantity
        Mean frequency at the reference temperature, in hertz. Samples are
        posterior draws; the interval is the central posterior interval.
    scatter_hz : Quantity
        Window-to-window standard deviation of the per-window frequency, in
        hertz, with posterior samples. It includes spectral estimation noise
        within a window as well as real variation.
    temp_slope_hz_per_c : Quantity or None
        Frequency change per degree Celsius, with posterior samples, or None.
    beta_hat : numpy.ndarray
        Least-squares coefficients (intercept, then slope if fitted).
    chol_xtx_inv : numpy.ndarray
        Cholesky factor of ``(X'X)^-1``, used to draw coefficients.
    rss : float
        Residual sum of squares of the fit, in hertz squared.
    dof : int
        Residual degrees of freedom.
    """

    mode_index: int
    n_windows: int
    reference_temp_c: float | None
    mean_hz: Quantity
    scatter_hz: Quantity
    temp_slope_hz_per_c: Quantity | None
    beta_hat: np.ndarray
    chol_xtx_inv: np.ndarray
    rss: float
    dof: int

    def draw(self, n: int, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Draw parameters from the posterior.

        Parameters
        ----------
        n : int
            Number of draws.
        rng : numpy.random.Generator
            Seeded generator supplied by the caller.

        Returns
        -------
        tuple of numpy.ndarray
            ``(mu, slope, sigma)``, each of shape ``(n,)``: mean frequency at
            the reference temperature and slope (zeros if not fitted), in hertz
            and hertz per degree Celsius, and window scatter in hertz. The draws
            are the uncertainty about the baseline.
        """
        return _draw(self.beta_hat, self.chol_xtx_inv, self.rss, self.dof, n, rng)


@dataclass
class Baseline:
    """Reference distributions for every identified mode of one sensor.

    Attributes
    ----------
    sensor_id : str
        Sensor label.
    provenance : Provenance
        Inherited from the estimate; ``SYNTHETIC`` input gives ``SYNTHETIC``.
    modes : list of ModeBaseline
        One per mode, ascending frequency.
    seed : int
        Seed used for the stored posterior samples.
    level : float
        Coverage level of the stored intervals.
    notes : list of str
        Plain-language remarks, for example that no temperature term was fitted.
    """

    sensor_id: str
    provenance: Provenance
    modes: list[ModeBaseline]
    seed: int
    level: float
    notes: list[str] = field(default_factory=list)


def _quantity(
    value: float, unit: str, draws: np.ndarray, level: float, provenance: Provenance, note: str
) -> Quantity:
    """Wrap posterior ``draws`` as a ``Quantity`` with a central interval at ``level``."""
    alpha = 100.0 * (1.0 - level) / 2.0
    lo, hi = np.percentile(draws, [alpha, 100.0 - alpha])
    return Quantity(
        value=float(value),
        unit=unit,
        provenance=provenance,
        std_dev=float(np.std(draws, ddof=1)),
        samples=[float(v) for v in draws],
        interval=(float(lo), float(hi)),
        source_note=note,
    )


def build_baseline(
    estimate: ModalEstimate,
    seed: int,
    n_samples: int = N_SAMPLES_DEFAULT,
    level: float = LEVEL_DEFAULT,
    min_windows: int = MIN_WINDOWS_DEFAULT,
    min_temp_range_c: float = MIN_TEMP_RANGE_C_DEFAULT,
) -> Baseline:
    """Build the reference distribution of each frequency from an initial period.

    Parameters
    ----------
    estimate : ModalEstimate
        Result of :func:`civic_monitor.identify.identify` on the initial period.
    seed : int
        Seed for the posterior samples. It is stored in the result.
    n_samples : int
        Posterior draws kept per quantity.
    level : float
        Coverage level of the stored intervals, in (0, 1).
    min_windows : int
        Fewest windows allowed. Provenance of the default: ``DEFAULT``.
    min_temp_range_c : float
        Smallest temperature range, in degrees Celsius, for which a temperature
        term is fitted. Provenance of the default: ``DEFAULT``.

    Returns
    -------
    Baseline
        Per mode: mean frequency, window scatter and, if fitted, temperature
        slope, as ``Quantity`` objects with posterior samples and intervals.
        The tag of the estimate carries through. The intervals represent
        parameter uncertainty under the model above; they do not cover a
        different structural state or a non-linear temperature effect.

    Raises
    ------
    BaselineError
        If there are fewer than ``min_windows`` windows.
    """
    n_win = estimate.window_freq_hz.shape[0]
    if n_win < min_windows:
        raise BaselineError(f"{n_win} windows in the initial period; at least {min_windows} needed")
    temps = estimate.window_temp_c
    notes: list[str] = []
    use_temp = False
    t_ref: float | None = None
    if temps is None:
        notes.append("no temperature column: no temperature term fitted")
    elif float(np.ptp(temps)) < min_temp_range_c:
        notes.append(
            f"temperature range {float(np.ptp(temps)):.3g} degC is below "
            f"{min_temp_range_c:g} degC: no temperature term fitted"
        )
    else:
        use_temp = True
        t_ref = float(np.mean(temps))
    if use_temp and temps is not None and t_ref is not None:
        x = np.column_stack([np.ones(n_win), temps - t_ref])
    else:
        x = np.ones((n_win, 1))
    xtx_inv = np.linalg.inv(x.T @ x)
    chol = np.linalg.cholesky(xtx_inv)
    dof = n_win - x.shape[1]
    rng = np.random.default_rng(seed)
    modes: list[ModeBaseline] = []
    for j in range(estimate.window_freq_hz.shape[1]):
        y = estimate.window_freq_hz[:, j]
        beta = xtx_inv @ (x.T @ y)
        rss = float(np.sum((y - x @ beta) ** 2))
        if rss <= 0.0:
            raise BaselineError(f"mode {j}: zero residual scatter; the data cannot be a baseline")
        mu, slope, sigma = _draw(beta, chol, rss, dof, n_samples, rng)
        prov = estimate.provenance
        slope_q = None
        if use_temp:
            slope_q = _quantity(
                beta[1], "Hz/degC", slope, level, prov, "temperature slope of frequency"
            )
        modes.append(
            ModeBaseline(
                mode_index=j,
                n_windows=n_win,
                reference_temp_c=t_ref,
                mean_hz=_quantity(
                    beta[0], "Hz", mu, level, prov, f"posterior of mean frequency, seed {seed}"
                ),
                scatter_hz=_quantity(
                    float(np.sqrt(rss / dof)), "Hz", sigma, level, prov, "window-to-window scatter"
                ),
                temp_slope_hz_per_c=slope_q,
                beta_hat=beta,
                chol_xtx_inv=chol,
                rss=rss,
                dof=dof,
            )
        )
    return Baseline(estimate.sensor_id, estimate.provenance, modes, seed, level, notes)
