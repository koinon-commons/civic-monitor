# change

**Purpose.** For a new period, give the posterior probability that each natural frequency has shifted by more than a threshold the owner sets, and state the false-alarm rate of the alarm rule at that threshold.

**Inputs.** A `Baseline` (from `baseline`), a `ModalEstimate` of the new period (from `identify`; same sensor, same number of modes), a relative `threshold` with no default (0.02 means 2 %), a seed, and an `alarm_probability` (default 0.95, `DEFAULT`).

**Method.** See `METHODS.md`. The new period's mean frequency gets a posterior from the baseline's posterior draws and the new window frequencies. The shift is `mu_new / mu_baseline - 1` at equal temperature. The change probability is the posterior probability that `|shift|` exceeds the threshold. The false-alarm rate is found by simulating no-change periods from the baseline posterior and counting how often the same rule would fire.

**Outputs.** A `ChangeResult` with one `ModeChange` per mode:

- `shift_rel`: posterior of the relative shift, with samples and a 95 % interval;
- `probability`: change probability, with batch samples and a 95 % Monte Carlo interval;
- `false_alarm_rate`: probability that the alarm fires when nothing changed, with a 95 % Monte Carlo interval;
- `alarm`: whether the probability exceeds `alarm_probability`.

Provenance is the least direct tag of the baseline and the new estimate, so `SYNTHETIC` inputs give `SYNTHETIC` outputs.

**Uncertainty.** The intervals on the probability and the false-alarm rate reflect only the number of draws and simulations. They do not cover error in the model. The false-alarm rate holds if window scatter is unchanged, windows are independent and the baseline model is right. On synthetic records the alarm rate was checked against it (criterion M2); on measured data this has not been checked.

**Example.** Run by the test suite.

```python example
from civic_monitor.baseline import build_baseline
from civic_monitor.change import detect_change
from civic_monitor.identify import identify
from civic_monitor.synth import SynthStructure, simulate

structure = SynthStructure()
baseline = build_baseline(identify(simulate(structure, 1, 900.0), seed=1), seed=1)
new = identify(simulate(structure, 2, 600.0, shift=-0.05), seed=2)
result = detect_change(baseline, new, threshold=0.02, seed=3)
mode = result.modes[0]
assert mode.alarm and mode.probability.value > 0.95
assert mode.false_alarm_rate.interval is not None
assert result.provenance.value == "SYNTHETIC"
```
