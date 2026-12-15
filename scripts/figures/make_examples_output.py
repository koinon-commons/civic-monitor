"""Print the outputs shown in docs/worked_examples.md (SYNTHETIC data, small CPU run)."""

import numpy as np

from civic_monitor.baseline import build_baseline
from civic_monitor.change import detect_change
from civic_monitor.identify import identify
from civic_monitor.ingest import check_all
from civic_monitor.synth import SynthStructure, simulate, true_frequencies_hz, with_gap

st = SynthStructure()
print("true Hz", np.round(true_frequencies_hz(st), 3))
rec = simulate(st, seed=1, duration_s=900.0)
print("samples", rec.n_samples, "provenance", rec.provenance.name)
est = identify(rec, seed=1)
for j, q in enumerate(est.frequencies, 1):
    print(f"mode {j}: {q.value:.3f} Hz, 95% [{q.interval[0]:.3f}, {q.interval[1]:.3f}]")
print("valid windows", len(est.window_start_s), "of", est.n_windows_total)
base = build_baseline(est, seed=1)
print("baseline scatter mode 1 (Hz)", round(base.modes[0].scatter_hz.value, 4))
for shift in (0.0, -0.04):
    new = identify(simulate(st, seed=11, duration_s=600.0, shift=shift), seed=2)
    chg = detect_change(base, new, threshold=0.02, seed=2)
    m = chg.modes[0]
    print(
        f"shift {shift:+.2f}: P(change)={m.probability.value:.3f} alarm={m.alarm} "
        f"FAR={m.false_alarm_rate.value:.3f} shift_rel={m.shift_rel.value:+.4f}"
    )
gapped = with_gap(simulate(st, seed=3, duration_s=300.0), 100.0, 5.0)
print([w.code if hasattr(w, "code") else w for w in check_all(gapped)][:3])
