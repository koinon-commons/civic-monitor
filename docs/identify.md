# identify

**Purpose.** Estimate the first few natural frequencies of a structure from ambient vibration, with uncertainty.

**Method.** The record is cut into consecutive windows of `window_s` seconds (default 60 s, `DEFAULT`). Windows that contain a gap are skipped and listed, never repaired. Each window gets a Welch power spectrum (segments of `segment_s`, default 30 s, 50 % overlap, Hann taper) summed over the three axes. The mean spectrum over windows is searched for the `n_modes` most prominent peaks above 0.5 Hz (`DEFAULT`), and each peak is refined by a parabola through the log of the velocity spectrum (the acceleration spectrum divided by f squared, whose peak is at the natural frequency rather than about `zeta^2` above it) at the maximum and its neighbours.

**Uncertainty.** Whole windows are resampled with replacement `n_boot` times (default 1000, `DEFAULT`) with a seeded generator, and the peak search near each mode is repeated on every resample. Each frequency is returned as a `koinon_schema` `Quantity` in hertz with the bootstrap samples, their standard deviation and a central percentile interval (default level 0.95), widened about the peak by the factor `interval_widening(n_windows, level)` (1.13 for 15 windows) to allow for few windows. The interval represents sampling variability across windows. It does not include bias from the sensor or a model error, and it assumes windows are roughly independent.

Measured coverage on `synth` records (1000 seeded trials, 15 windows): 0.937, 0.948 and 0.961 for modes 1 to 3, pooled 0.949 against a nominal 0.95 (`SYNTHETIC`). Criterion M1 tests this with the `synth` module; see `METHODS.md`.

**Inputs.** An `AccelRecord` from `ingest`, and a seed. The seed is stored in the result.

**Outputs.** A `ModalEstimate` with `frequencies` (list of `Quantity`), per-window peak frequencies (used by `baseline`), skipped-window indices, the sample rate implied by the timestamps, the seed, and the average spectrum. The provenance tag of the record carries through: a `SYNTHETIC` record gives `SYNTHETIC` frequencies.

**Limits.** At least 6 valid windows are needed (`DEFAULT`); fewer raises an error instead of returning an interval that means nothing. Closely spaced modes (within a few spectral bins) are not separated.

**Example.** Run by the test suite.

```python example
import numpy as np
from koinon_schema.provenance import Provenance
from scipy.signal import lfilter

from civic_monitor.identify import identify
from civic_monitor.ingest import AccelRecord

rng = np.random.default_rng(0)
fs, n = 100.0, 60000
t = np.arange(n) / fs
zeta, f_true = 0.02, 3.0
wn = 2 * np.pi * f_true
wd = wn * np.sqrt(1 - zeta**2)
h = 2 * zeta * wn**2 * np.exp(-zeta * wn * t[:2000]) * np.sin(wd * t[:2000]) / wd
x = lfilter(h, [1.0], rng.standard_normal(n))
accel = np.column_stack([x, np.zeros(n), np.zeros(n)])
record = AccelRecord("demo", t, accel, fs, None, Provenance.SYNTHETIC)

estimate = identify(record, seed=1, n_modes=1)
q = estimate.frequencies[0]
assert q.provenance is Provenance.SYNTHETIC
assert q.interval is not None and abs(q.value - f_true) < 0.2
```
