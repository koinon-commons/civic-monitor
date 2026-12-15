# Worked examples

Every block runs in the test suite (`tests/test_docs_examples.py`), and the outputs shown were produced by `scripts/figures/make_examples_output.py`. All data are **SYNTHETIC**.

## 1. Identify natural frequencies

Simulate 15 minutes of roof acceleration, cut it into 60 s windows and estimate the first three natural frequencies with 95 % intervals.

```python example
from civic_monitor.identify import identify
from civic_monitor.synth import SynthStructure, simulate, true_frequencies_hz

structure = SynthStructure()
record = simulate(structure, seed=1, duration_s=900.0)
estimate = identify(record, seed=1)
print("true Hz", true_frequencies_hz(structure).round(3))
for j, q in enumerate(estimate.frequencies, 1):
    print(f"mode {j}: {q.value:.3f} Hz, 95% [{q.interval[0]:.3f}, {q.interval[1]:.3f}]")
```

Output:

```text
true Hz [2.003 5.613 8.112]
mode 1: 2.005 Hz, 95% [1.975, 2.024]
mode 2: 5.651 Hz, 95% [5.570, 5.666]
mode 3: 8.103 Hz, 95% [8.090, 8.199]
```

All three intervals contain the simulated truth. The coverage of these intervals over many records is measured in the README.

![Spectra with peaks](_static/img/spectra.png)

## 2. Baseline and change probability

Build a baseline from that estimate, then compare an unchanged period and a period whose frequencies are 4 % lower, using a 2 % threshold.

```python example
from civic_monitor.baseline import build_baseline
from civic_monitor.change import detect_change
from civic_monitor.identify import identify
from civic_monitor.synth import SynthStructure, simulate

structure = SynthStructure()
baseline = build_baseline(identify(simulate(structure, seed=1, duration_s=900.0), seed=1), seed=1)
for shift in (0.0, -0.04):
    new = identify(simulate(structure, seed=11, duration_s=600.0, shift=shift), seed=2)
    mode1 = detect_change(baseline, new, threshold=0.02, seed=2).modes[0]
    print(
        f"shift {shift:+.2f}: P(change)={mode1.probability.value:.3f} "
        f"alarm={mode1.alarm} false-alarm rate={mode1.false_alarm_rate.value:.3f}"
    )
```

Output (mode 1):

```text
shift +0.00: P(change)=0.009 alarm=False FAR=0.000
shift -0.04: P(change)=1.000 alarm=True FAR=0.000
```

The posterior of the shift for several periods is plotted below.

![Shift posterior and change probability](_static/img/posteriors.png)

## 3. Data-quality warnings

`ingest.check_all` flags gaps, clipping and sample-rate problems instead of repairing them.

```python example
from civic_monitor.ingest import check_all
from civic_monitor.synth import SynthStructure, simulate, with_gap

record = with_gap(simulate(SynthStructure(), seed=3, duration_s=300.0), 100.0, 5.0)
print([w.code for w in check_all(record)])
```

Output:

```text
['GAP']
```

## 4. Report over several periods

`write_report` renders an HTML report with a trend, per-period tables and a `SYNTHETIC` banner. The README quick start writes one; the trend it summarises looks like this:

![Trend over periods](_static/img/trend.png)

A change probability is a prompt for an engineer to inspect, never a verdict on whether a building is fit for use.
