# civic-monitor

Tracks a building's vibration behaviour over time from low-cost accelerometers and reports the probability that its natural frequencies have changed. It runs on your own hardware with your own data.

It does not say whether a building is fit for use, and it has not been validated on measured building data. Its only test data is simulated (`SYNTHETIC`). A change probability is a prompt for an engineer to inspect, never a verdict.

## Quickstart

Install with `uv sync`, then run this (it is executed by `tests/test_readme.py`). It simulates a baseline period and two later periods, and writes `civic_monitor_report/report.html`:

```python quickstart
from pathlib import Path

from civic_monitor.baseline import build_baseline
from civic_monitor.change import detect_change
from civic_monitor.identify import identify
from civic_monitor.ingest import check_all
from civic_monitor.report import PeriodReport, write_report
from civic_monitor.synth import SynthStructure, simulate

structure = SynthStructure()
baseline = build_baseline(identify(simulate(structure, seed=1, duration_s=900.0), seed=1), seed=1)
periods = []
for i, shift in enumerate([0.0, -0.04], start=1):
    record = simulate(structure, seed=10 + i, duration_s=600.0, shift=shift)
    estimate = identify(record, seed=i)
    change = detect_change(baseline, estimate, threshold=0.02, seed=i)
    periods.append(PeriodReport(f"period {i}", estimate, change, check_all(record)))
write_report(Path("civic_monitor_report") / "report.html", "demo-building", periods)
```

The same flow with a `.py` file is `examples/quickstart.py`. For your own data, read a CSV with `civic_monitor.ingest.ingest(path)` (columns: time, three axes, sensor id, sample rate; optional temperature) and use the records in place of `simulate(...)`. The threshold (here 0.02, a 2 % shift) is yours to choose.

## Provenance tags

Every number carries one of `MEASURED`, `ASSUMED`, `DEFAULT`, `SYNTHETIC`, `ILLUSTRATIVE`. Tags propagate: anything computed from `SYNTHETIC` or `ILLUSTRATIVE` input is tagged the same, and the report shows a banner. Everything in the quickstart is `SYNTHETIC`; the simulated structure's masses and stiffnesses are `ILLUSTRATIVE`.

Full description: `docs/index.md`.

Nothing here requires a Phylas product, account or data.
