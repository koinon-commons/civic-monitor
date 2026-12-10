# civic-monitor

[![CI](https://github.com/koinon-commons/civic-monitor/actions/workflows/ci.yml/badge.svg)](https://github.com/koinon-commons/civic-monitor/actions/workflows/ci.yml)
![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue)
[![Licence: Apache-2.0](https://img.shields.io/badge/licence-Apache--2.0-green)](LICENSE)
[![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-261230)](https://docs.astral.sh/ruff/)
![Status: alpha](https://img.shields.io/badge/status-alpha-orange)

Tracks a building's vibration behaviour over time from low-cost accelerometers and reports the probability that its natural frequencies have changed. It runs on your own hardware with your own data.

It does not say whether a building is fit for use, and it has not been validated on measured building data. Its only test data is simulated (`SYNTHETIC`). A change probability is a prompt for an engineer to inspect, never a verdict.

## Quickstart

### Install

This repo depends on `koinon-schema` through a path dependency (`../koinon-schema`), so clone the two repos side by side:

```text
koinon/
  koinon-schema/
  civic-monitor/
```

```text
git clone https://github.com/koinon-commons/koinon-schema
git clone https://github.com/koinon-commons/civic-monitor
cd civic-monitor
uv sync
```

### Run

With the install done, run this (it is executed by `tests/test_readme.py`). It simulates a baseline period and two later periods, and writes `civic_monitor_report/report.html`:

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

## Measured interval coverage

The 95 % interval that `identify` reports for each natural frequency was checked on 1000 seeded `SYNTHETIC` records: it contained the true frequency in 0.937, 0.948 and 0.961 of cases for modes 1 to 3 (binomial standard errors 0.006 to 0.008), pooled 0.949 (0.004). Criterion M1 tests 0.95 within sampling error on 200 trials per mode (floors 0.904 per mode, 0.923 pooled). This holds on simulated records only; reproduce with `uv run python scripts/measure_m1_coverage.py`.

## Repository map

| Path | Contents |
|---|---|
| `src/civic_monitor/` | the package: `ingest`, `identify`, `baseline`, `change`, `report`, `synth` |
| `tests/` | unit tests and the acceptance criteria M1 to M6 and D1 to D4 |
| `docs/` | one page per module, `METHODS.md`, `DECISIONS.md`, `DEPENDENCIES.md`, `NEEDS_SOURCES.md` |
| `examples/` | `quickstart.py`, the runnable form of the quickstart above |
| `scripts/` | `gate.py` (runs every check), `license_gate.py`, `measure_m1_coverage.py` |
| `gates.json`, `GATE_REPORT.md` | acceptance criteria and the last gate result |

Full description: `docs/index.md`.

Nothing here requires a Phylas product, account or data.
