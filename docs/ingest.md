# ingest

**Purpose.** Read accelerometer records from CSV and report data-quality problems. Nothing is repaired, filled, dropped or resampled.

**Inputs.** A CSV with columns `time` (s), `x`, `y`, `z`, `sensor_id`, `sample_rate` (Hz) and optionally `temperature` (degrees Celsius). A provenance tag for the file (`MEASURED` by default, `SYNTHETIC` for simulated files). A sensor id names a device, never a person.

**Outputs.** One `AccelRecord` per sensor id, carrying the samples as read, the provenance tag and a list of `QualityWarning` objects.

| Warning code | Meaning | Defaults (tag `DEFAULT`) |
|---|---|---|
| `GAP` | a time step larger than `gap_factor` times the median step | `gap_factor = 1.5` |
| `NON_MONOTONIC_TIME` | time does not strictly increase | none |
| `CLIPPING` | at least `min_count` samples at the peak (or known full-scale) value on an axis | `min_count = 3` |
| `SAMPLE_RATE_MISMATCH` | timestamps imply a rate that differs from the stated rate | tolerance 1 % |
| `SAMPLE_RATE_DRIFT` | first and second halves of the record imply different rates | tolerance 1 % |

The default thresholds are tuning choices, not numbers from a paper or a standard. Counts and times in warnings are exact, so no uncertainty applies to them. The clipping check is a heuristic and can miss clipping that leaves no repeated peak value.

**Example.** Run by the test suite.

```python example
import tempfile
from pathlib import Path

from civic_monitor.ingest import ingest
from koinon_schema.provenance import Provenance

times = [i * 0.01 for i in range(100)] + [1.05 + i * 0.01 for i in range(50)]
rows = ["time,x,y,z,sensor_id,sample_rate"]
rows += [f"{t:.4f},0.1,0.0,0.0,s1,100" for t in times]
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "demo.csv"
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")
    records = ingest(path, Provenance.SYNTHETIC)
codes = [w.code for w in records[0].warnings]
assert "GAP" in codes
assert records[0].provenance is Provenance.SYNTHETIC
```
