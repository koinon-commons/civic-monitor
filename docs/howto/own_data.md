# How to use your own data

## 1. Write the CSV

One row per sample, with these columns (header names exact, order free):

| Column | Meaning |
|---|---|
| `time` | sample time in seconds, increasing |
| `x`, `y`, `z` | acceleration on each axis, in any consistent unit |
| `sensor_id` | a label for the device, never a person |
| `sample_rate` | the rate the device states, in hertz |
| `temperature` | optional, degrees Celsius |

A file may hold several sensors; `ingest` returns one `AccelRecord` per sensor id.

## 2. Read it and look at the warnings

```python example
import tempfile
from pathlib import Path

from koinon_schema.provenance import Provenance

from civic_monitor.ingest import ingest
from civic_monitor.synth import SynthStructure, simulate

record = simulate(SynthStructure(), seed=2, duration_s=30.0)
path = Path(tempfile.mkdtemp()) / "demo.csv"
lines = ["time,x,y,z,sensor_id,sample_rate"]
for t, (x, y, z) in zip(record.time_s, record.accel, strict=True):
    lines.append(f"{t:.4f},{float(x)!r},{float(y)!r},{float(z)!r},demo,50")
path.write_text("\n".join(lines) + "\n", encoding="utf-8")

records = ingest(path, provenance=Provenance.SYNTHETIC)
assert records[0].sensor_id == "demo"
print([w.code for w in records[0].warnings])
```

Use `Provenance.MEASURED` (the default) for real data. Any warning must be read before trusting the period; see [Tutorial 2](../tutorials/02_data_quality.ipynb).

## 3. Use the records in place of `simulate`

Everything after `ingest` takes an `AccelRecord`, so replace `simulate(...)` in [Tutorial 1](../tutorials/01_first_assessment.ipynb) with the record you read. Use at least six valid 60 s windows for the baseline and for each later period.

## Things that commonly go wrong

- Time stamps in milliseconds: the timestamps then imply a rate one thousandth of the stated one and `SAMPLE_RATE_MISMATCH` appears.
- A different sample rate per file: keep periods comparable, or the search band changes.
- A `temperature` column with blank or non-numeric cells: every cell must be a finite number, or `IngestError` is raised naming the line.
