# Tutorial 4: a temperature term in the baseline

Natural frequencies of real buildings move with temperature, so a baseline that spans a temperature range should model it, or a warm week looks like damage. `build_baseline` fits a straight line in temperature when the baseline spans at least 1 degree C. This tutorial builds a **SYNTHETIC** record with a known temperature dependence and checks that the fit finds it.

`synth` has no temperature model of its own, so the record is assembled from four seven-minute segments. Each segment is simulated with a frequency shift of `-0.002` per degree C above 15 degrees C, and a temperature column is attached.

## 1. Build the record

```python tutorial
import numpy as np
from koinon_schema.provenance import Provenance

from civic_monitor.ingest import AccelRecord
from civic_monitor.synth import SynthStructure, simulate

structure = SynthStructure()
slope_per_c = -0.002
temps = [5.0, 10.0, 15.0, 22.0]
segments = [
    simulate(structure, seed=30 + i, duration_s=420.0, shift=slope_per_c * (t - 15.0))
    for i, t in enumerate(temps)
]
n = segments[0].n_samples
dt = 1.0 / segments[0].nominal_rate_hz
time_s = np.arange(n * len(segments)) * dt
accel = np.vstack([s.accel for s in segments])
temperature = np.concatenate([np.full(n, t) for t in temps])
record = AccelRecord(
    "synth-temp", time_s, accel, segments[0].nominal_rate_hz, temperature, Provenance.SYNTHETIC
)
print("samples:", record.n_samples, "temperature range (C):", temperature.min(), temperature.max())
```

Output:

```text output
samples: 84000 temperature range (C): 5.0 22.0
```

## 2. Fit

```python tutorial
from civic_monitor.baseline import build_baseline
from civic_monitor.identify import identify

estimate = identify(record, seed=3)
baseline = build_baseline(estimate, seed=3)
mb = baseline.modes[0]
slope = mb.temp_slope_hz_per_c
assert slope is not None
lo, hi = slope.interval
print(f"mode 1 mean at {mb.reference_temp_c:.1f} C: {mb.mean_hz.value:.3f} Hz")
print(f"fitted slope: {slope.value:.4f} Hz/C, 95% [{lo:.4f}, {hi:.4f}]")
print(f"expected: about {slope_per_c * 2.0:.4f} Hz/C (frequency 2.0 Hz times {slope_per_c} per C)")
print("notes:", baseline.notes)
```

Output:

```text output
mode 1 mean at 13.0 C: 2.011 Hz
fitted slope: -0.0048 Hz/C, 95% [-0.0070, -0.0028]
expected: about -0.0040 Hz/C (frequency 2.0 Hz times -0.002 per C)
notes: []
```

The expected slope is the 0.2 % per degree C built into the simulation times the 2.0 Hz frequency. The fitted interval contains it, but it is wide, because the fit rests on only four temperature levels and about 25 windows.

## 3. Compare a warm period

A later period at 25 degrees C with no structural change has lower frequencies purely because of temperature. The temperature-aware baseline removes that effect.

```python tutorial
from civic_monitor.change import detect_change

warm = simulate(
    structure, seed=41, duration_s=600.0, shift=slope_per_c * (25.0 - 15.0), sensor_id="synth-temp"
)
warm.temperature_c = np.full(warm.n_samples, 25.0)
result = detect_change(baseline, identify(warm, seed=4), threshold=0.02, seed=4, n_sim=300)
mc = result.modes[0]
lo, hi = mc.shift_rel.interval
print(
    f"shift at equal temperature: {100 * mc.shift_rel.value:+.2f} % [{100 * lo:+.2f}, {100 * hi:+.2f}]"
)
print(f"P(|shift| > 2 %) = {mc.probability.value:.3f}")
```

Output:

```text output
shift at equal temperature: +0.80 % [-1.05, +2.72]
P(|shift| > 2 %) = 0.100
```

The shift at equal temperature is close to zero, and its interval spans zero, because the lower frequency is explained by the 10 degree warmer day. The interval is wide because the fitted slope is itself uncertain. Without the temperature term the same period would look like a drop of about 2 % (10 degrees times 0.2 % per degree), which is the size of the threshold.

!!! warning "A straight line is an assumption"
    Real temperature effects can be non-linear (for example when ice stiffens a joint). The straight line is the only temperature model this version fits. See [Limitations](../limitations.md).
