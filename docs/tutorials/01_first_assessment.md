# Tutorial 1: a first assessment, end to end

This tutorial runs the whole pipeline once on **SYNTHETIC** data: simulate a baseline period, identify its natural frequencies, build a reference, compare a later period whose frequencies have been lowered by 4 %, and write the HTML report. Every output below was produced by running the code (`scripts/docs/run_tutorials.py`), and the blocks run in order in one namespace. The test suite runs them too.

Nothing here is a real building. The simulated structure has illustrative masses and stiffnesses, so the numbers show how the package behaves, not what a building does.

## 1. A simulated structure

`SynthStructure` is a three-storey shear building. Its undamped natural frequencies are known exactly, which is what lets us check the estimates later.

```python tutorial
from civic_monitor.synth import SynthStructure, simulate, true_frequencies_hz

structure = SynthStructure()
print("true natural frequencies (Hz):", true_frequencies_hz(structure).round(3))

baseline_record = simulate(structure, seed=1, duration_s=900.0)
print("provenance:", baseline_record.provenance.name)
print("samples:", baseline_record.n_samples, "at", baseline_record.nominal_rate_hz, "Hz")
print("accel shape:", baseline_record.accel.shape)
```

Output:

```text output
true natural frequencies (Hz): [2.003 5.613 8.112]
provenance: SYNTHETIC
samples: 45000 at 50.0 Hz
accel shape: (45000, 3)
```

The record is an `AccelRecord`: times, three acceleration axes, the stated sample rate and a provenance tag. The tag is `SYNTHETIC`, and it will follow every number computed from this record.

## 2. Natural frequencies with intervals

`identify` cuts the record into 60 s windows, estimates a spectrum per window, finds the most prominent peaks and bootstraps whole windows to get an interval for each frequency.

```python tutorial
from civic_monitor.identify import identify

baseline_estimate = identify(baseline_record, seed=1)
truth = true_frequencies_hz(structure)
for j, q in enumerate(baseline_estimate.frequencies):
    lo, hi = q.interval
    print(f"mode {j + 1}: {q.value:.3f} Hz  95% [{lo:.3f}, {hi:.3f}]  true {truth[j]:.3f}")
print(
    "windows used:",
    baseline_estimate.window_freq_hz.shape[0],
    "of",
    baseline_estimate.n_windows_total,
)
```

Output:

```text output
mode 1: 2.005 Hz  95% [1.975, 2.024]  true 2.003
mode 2: 5.651 Hz  95% [5.570, 5.666]  true 5.613
mode 3: 8.103 Hz  95% [8.090, 8.199]  true 8.112
windows used: 15 of 15
```

Each frequency is a `koinon_schema` `Quantity`: a value, an interval, a standard deviation and the bootstrap samples. The interval allows for sampling variability across windows only.

## 3. A reference distribution

`build_baseline` fits, per mode, the mean window frequency and its scatter, and keeps posterior draws so that uncertainty about the baseline carries into later comparisons.

```python tutorial
from civic_monitor.baseline import build_baseline

baseline = build_baseline(baseline_estimate, seed=1)
for mb in baseline.modes:
    print(
        f"mode {mb.mode_index + 1}: mean {mb.mean_hz.value:.3f} Hz, "
        f"window scatter {mb.scatter_hz.value:.3f} Hz, windows {mb.n_windows}, "
        f"temperature term fitted: {mb.temp_slope_hz_per_c is not None}"
    )
print("notes:", baseline.notes)
```

Output:

```text output
mode 1: mean 2.001 Hz, window scatter 0.026 Hz, windows 15, temperature term fitted: False
mode 2: mean 5.596 Hz, window scatter 0.075 Hz, windows 15, temperature term fitted: False
mode 3: mean 8.105 Hz, window scatter 0.103 Hz, windows 15, temperature term fitted: False
notes: ['no temperature column: no temperature term fitted']
```

No temperature column was supplied, so no temperature term is fitted and the baseline says so.

## 4. Compare a later period

Simulate ten more minutes in which every natural frequency is 4 % lower, then ask how probable it is that each frequency has moved by more than 2 %. The 2 % is a threshold you choose; there is no default.

```python tutorial
from civic_monitor.change import detect_change

later_record = simulate(structure, seed=11, duration_s=600.0, shift=-0.04)
later_estimate = identify(later_record, seed=11)
change = detect_change(baseline, later_estimate, threshold=0.02, seed=11)
for mc in change.modes:
    lo, hi = mc.shift_rel.interval
    print(
        f"mode {mc.mode_index + 1}: shift {100 * mc.shift_rel.value:+.2f} % "
        f"[{100 * lo:+.2f}, {100 * hi:+.2f}], P(|shift| > 2 %) = {mc.probability.value:.3f}, "
        f"alarm = {mc.alarm}, false-alarm rate = {mc.false_alarm_rate.value:.3f}"
    )
```

Output:

```text output
mode 1: shift -4.55 % [-5.63, -3.44], P(|shift| > 2 %) = 1.000, alarm = True, false-alarm rate = 0.000
mode 2: shift -3.80 % [-4.88, -2.70], P(|shift| > 2 %) = 0.997, alarm = True, false-alarm rate = 0.000
mode 3: shift -3.40 % [-4.42, -2.22], P(|shift| > 2 %) = 0.990, alarm = True, false-alarm rate = 0.000
```

The applied drop was 4 % on every mode. The estimates differ from it (and from each other) because each comes from only ten windows; every interval still contains 4 %. The false-alarm rate answers a different question from the probability: if nothing had changed, how often would this rule fire for this baseline, this threshold and this many new windows?

## 5. The report and the assessment record

```python tutorial
import tempfile
from pathlib import Path

from civic_monitor.ingest import check_all
from civic_monitor.report import PeriodReport, assessment_for_period, write_report

period = PeriodReport("period 1", later_estimate, change, check_all(later_record))
folder = Path(tempfile.mkdtemp())
path = write_report(folder / "report.html", "demo-building", [period])
html = path.read_text(encoding="utf-8")
print("report written, bytes:", len(html.encode("utf-8")))
print("synthetic banner present:", "SYNTHETIC OR ILLUSTRATIVE DATA" in html)

assessment = assessment_for_period("demo-building", period, seed=11)
print("overall provenance:", assessment.overall_provenance.name)
print("result keys:", sorted(assessment.results)[:6], "...")
```

Output:

```text output
report written, bytes: 2763
synthetic banner present: True
overall provenance: SYNTHETIC
result keys: ['change_probability_0', 'change_probability_1', 'change_probability_2', 'false_alarm_rate_0', 'false_alarm_rate_1', 'false_alarm_rate_2'] ...
```

The report carries a banner whenever any input is `SYNTHETIC` or `ILLUSTRATIVE`, and every probability is shown with its interval. The `Assessment` is the machine-readable form; see [Provenance](../glossary.md#provenance).

## What to try next

- [Tutorial 2](02_data_quality.md): what happens with gaps, clipping and a wrong sample rate.
- [Tutorial 3](03_thresholds_and_false_alarms.md): how the threshold changes the answer.
- [Tutorial 4](04_temperature.md): fitting a temperature term.
