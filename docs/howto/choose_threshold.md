# How to choose a threshold

`detect_change` needs a `threshold`: the fractional shift in natural frequency above which you would want someone to look. It is not a safety limit.

1. **Start from the noise.** The baseline reports each mode's window scatter. A threshold below the scatter divided by the square root of the number of new windows cannot be resolved. In [Tutorial 1](../tutorials/01_first_assessment.ipynb) mode 1 has a scatter of 0.026 Hz on 2.0 Hz, about 1.3 % per window and about 0.4 % for ten windows.
2. **Look at the stated false-alarm rate.** Try the threshold on a period you believe is unchanged. The rate shown with each probability tells you how often the rule would fire for no reason.
3. **Think in engineering terms.** A frequency drop of a few per cent corresponds to a stiffness loss of about twice that (frequency scales with the square root of stiffness for fixed mass). Whether that matters is for the engineer responsible.
4. **Re-read it after a season.** Temperature and occupancy move frequencies; check the first few periods against the threshold before acting on alarms.

```python example
from civic_monitor.baseline import build_baseline
from civic_monitor.change import detect_change
from civic_monitor.identify import identify
from civic_monitor.synth import SynthStructure, simulate

structure = SynthStructure()
baseline = build_baseline(identify(simulate(structure, seed=1, duration_s=900.0), seed=1), seed=1)
estimate = identify(simulate(structure, seed=21, duration_s=600.0), seed=21)
for theta in (0.003, 0.01, 0.02):
    mc = detect_change(baseline, estimate, threshold=theta, seed=1, n_sim=300).modes[0]
    print(
        f"threshold {100 * theta:.1f} %: P={mc.probability.value:.3f} false-alarm={mc.false_alarm_rate.value:.3f}"
    )
```

The figure in [Tutorial 3](../tutorials/03_thresholds_and_false_alarms.ipynb) shows the same trade-off for one period over a range of thresholds.
