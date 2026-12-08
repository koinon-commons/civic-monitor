# baseline

**Purpose.** Build a reference distribution of each natural frequency from an initial period, including dependence on temperature when a temperature column is present.

**Inputs.** A `ModalEstimate` from `identify` run on the initial period (its per-window peak frequencies and per-window mean temperatures), a seed, and a coverage level (default 0.95).

**Model.** For each mode, the per-window frequency is `f = mu + b (T - T_ref) + e`, with `e` normal with variance `sigma^2`. `T_ref` is the mean window temperature. The term `b` is fitted only if the temperature range exceeds 1 degC (`DEFAULT`); otherwise a note says so. At least 8 windows are required (`DEFAULT`).

**Uncertainty.** Parameters are drawn from the standard posterior under a flat prior on the coefficients and a Jeffreys prior on `sigma^2` (see METHODS). Each result is a `Quantity` with posterior samples, standard deviation and a central interval. The intervals describe parameter uncertainty under this model only. They do not cover a different structural state, a non-linear temperature effect, or a window whose peak search jumped to another mode.

**Outputs.** A `Baseline` with one `ModeBaseline` per mode: `mean_hz` (hertz at the reference temperature), `scatter_hz` (window-to-window standard deviation, including spectral estimation noise) and `temp_slope_hz_per_c` (or None). `ModeBaseline.draw(n, rng)` returns joint posterior draws for the `change` module. Provenance is inherited from the estimate.

**Example.** Run by the test suite.

```python example
import numpy as np
from koinon_schema.provenance import Provenance

from civic_monitor.baseline import build_baseline
from civic_monitor.identify import ModalEstimate

rng = np.random.default_rng(0)
temps = np.linspace(5.0, 25.0, 40)
window_freq = (5.0 - 0.01 * (temps - 15.0) + 0.02 * rng.standard_normal(40)).reshape(-1, 1)
estimate = ModalEstimate(
    sensor_id="demo",
    provenance=Provenance.SYNTHETIC,
    frequencies=[],
    window_freq_hz=window_freq,
    window_start_s=np.arange(40) * 60.0,
    window_temp_c=temps,
    n_windows_total=40,
    skipped_windows=[],
    sample_rate_hz=100.0,
    window_s=60.0,
    segment_s=30.0,
    level=0.95,
    n_boot=200,
    seed=0,
    freqs_hz=np.array([]),
    mean_psd=np.array([]),
)
mode = build_baseline(estimate, seed=1).modes[0]
slope = mode.temp_slope_hz_per_c
assert slope is not None and slope.interval is not None
assert slope.interval[0] < -0.01 < slope.interval[1]
assert mode.mean_hz.provenance is Provenance.SYNTHETIC
```
