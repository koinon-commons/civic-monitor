from pathlib import Path

import numpy as np
import pytest
from civic_monitor.ingest import IngestError, read_csv
from koinon_schema.provenance import Provenance


def _write(path: Path, text: str) -> Path:
    path.write_text(text, encoding="utf-8")
    return path


def test_read_csv_groups_by_sensor_and_tags_provenance(tmp_path):
    p = _write(
        tmp_path / "a.csv",
        "time,x,y,z,sensor_id,sample_rate,temperature\n"
        "0.0,0.1,0.2,0.3,s1,100,10.5\n"
        "0.01,0.2,0.3,0.4,s1,100,10.6\n"
        "0.0,1,2,3,s2,100,11\n",
    )
    recs = read_csv(p, provenance=Provenance.SYNTHETIC)
    assert [r.sensor_id for r in recs] == ["s1", "s2"]
    assert recs[0].n_samples == 2
    assert recs[0].provenance is Provenance.SYNTHETIC
    assert recs[0].nominal_rate_hz == 100.0
    assert recs[0].temperature_c is not None
    np.testing.assert_allclose(recs[0].accel[1], [0.2, 0.3, 0.4])


def test_read_csv_without_temperature_column(tmp_path):
    p = _write(tmp_path / "b.csv", "time,x,y,z,sensor_id,sample_rate\n0,1,2,3,s1,50\n")
    assert read_csv(p, Provenance.SYNTHETIC)[0].temperature_c is None


def test_read_csv_rejects_missing_column(tmp_path):
    p = _write(tmp_path / "c.csv", "time,x,y,sensor_id,sample_rate\n0,1,2,s1,50\n")
    with pytest.raises(IngestError, match="missing required columns: z"):
        read_csv(p)


def test_read_csv_rejects_non_numeric(tmp_path):
    p = _write(tmp_path / "d.csv", "time,x,y,z,sensor_id,sample_rate\n0,a,2,3,s1,50\n")
    with pytest.raises(IngestError, match="line 2"):
        read_csv(p)
