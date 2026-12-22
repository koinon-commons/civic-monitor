# How to run periodic monitoring

Build the baseline once, then compare each new period. Keep the baseline fixed unless you deliberately decide to rebuild it.

```python example
from pathlib import Path
import tempfile

from civic_monitor.baseline import build_baseline
from civic_monitor.change import detect_change
from civic_monitor.identify import identify
from civic_monitor.ingest import check_all
from civic_monitor.report import PeriodReport, write_report
from civic_monitor.synth import SynthStructure, simulate

structure = SynthStructure()
baseline = build_baseline(identify(simulate(structure, seed=1, duration_s=900.0), seed=1), seed=1)

periods = []
for i, shift in enumerate([0.0, 0.0, -0.03], start=1):
    record = simulate(structure, seed=50 + i, duration_s=600.0, shift=shift)
    estimate = identify(record, seed=i)
    change = detect_change(baseline, estimate, threshold=0.02, seed=i, n_sim=300)
    periods.append(PeriodReport(f"period {i}", estimate, change, check_all(record)))

out = write_report(Path(tempfile.mkdtemp()) / "report.html", "demo-building", periods)
assert out.is_file()
```

In a real deployment `simulate` is replaced by `ingest(path)`. Use one seed per period and store it, so a period can be re-run exactly. Each `PeriodReport` can be turned into an `Assessment` with `assessment_for_period` for storage in a shared format.

Rebuild the baseline only when you have reason to believe the structure's normal state has changed (for example after an intended retrofit), and keep the old one for comparison.
