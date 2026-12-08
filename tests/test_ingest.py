from pathlib import Path

import numpy as np
import pytest
from koinon_schema.provenance import Provenance

from civic_monitor.ingest import (
    AccelRecord,
    IngestError,
    check_clipping,
    check_gaps,
    check_sample_rate,
    ingest,
    read_csv,
)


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


def _rec(t, a=None, rate=100.0):
    t = np.asarray(t, dtype=float)
    a = np.zeros((t.size, 3)) if a is None else a
    return AccelRecord("s1", t, a, rate, provenance=Provenance.SYNTHETIC)


def test_check_gaps_finds_missing_samples():
    t = np.concatenate([np.arange(0, 1, 0.01), np.arange(1.05, 2, 0.01)])
    w = check_gaps(_rec(t))
    assert [x.code for x in w] == ["GAP"]
    # last sample before the gap is 0.99 s, next is 1.05 s: a 0.06 s step, 5 samples missing
    assert w[0].detail["missing_samples"] == 5.0
    assert w[0].detail["duration_s"] == pytest.approx(0.06, abs=1e-9)


def test_check_gaps_clean_record_has_no_warning():
    assert check_gaps(_rec(np.arange(0, 1, 0.01))) == []


def test_check_gaps_flags_non_monotonic_time():
    w = check_gaps(_rec([0.0, 0.01, 0.005, 0.02]))
    assert [x.code for x in w] == ["NON_MONOTONIC_TIME"]


def test_check_clipping_flags_flat_top_axis_only():
    t = np.arange(0, 2, 0.01)
    a = np.zeros((t.size, 3))
    a[:, 0] = np.clip(3.0 * np.sin(2 * np.pi * 1.3 * t), -1.0, 1.0)
    a[:, 1] = 0.5 * np.sin(2 * np.pi * 2.1 * t + 0.3)
    w = check_clipping(_rec(t, a))
    assert [x.code for x in w] == ["CLIPPING"]
    assert w[0].detail["axis"] == 0.0
    assert w[0].detail["level"] == 1.0
    assert w[0].detail["n_samples"] >= 3


def test_check_clipping_uses_known_full_scale():
    t = np.arange(0, 1, 0.01)
    a = np.zeros((t.size, 3))
    a[10:14, 2] = 2.0
    a[20, 2] = 5.0
    assert check_clipping(_rec(t, a)) == []
    w = check_clipping(_rec(t, a), full_scale=2.0)
    # the four samples at 2.0 plus the one beyond full scale at 5.0
    assert w[0].detail["n_samples"] == 5.0


def test_check_sample_rate_mismatch_and_drift():
    t = np.concatenate([np.arange(0, 1, 0.01), 1.0 + np.arange(0, 1, 0.02)])
    codes = [x.code for x in check_sample_rate(_rec(t, rate=100.0))]
    assert codes == ["SAMPLE_RATE_DRIFT"]
    codes = [x.code for x in check_sample_rate(_rec(np.arange(0, 1, 0.01), rate=200.0))]
    assert codes == ["SAMPLE_RATE_MISMATCH"]


def test_check_sample_rate_clean():
    assert check_sample_rate(_rec(np.arange(0, 2, 0.01), rate=100.0)) == []


def test_ingest_attaches_warnings_and_does_not_repair(tmp_path):
    t = np.concatenate([np.arange(0, 1, 0.01), np.arange(1.05, 2, 0.01)])
    lines = ["time,x,y,z,sensor_id,sample_rate"]
    lines += [f"{ti:.4f},0.1,0.0,0.0,s1,100" for ti in t]
    p = _write(tmp_path / "g.csv", "\n".join(lines) + "\n")
    recs = ingest(p, Provenance.SYNTHETIC)
    assert recs[0].n_samples == t.size
    assert "GAP" in [w.code for w in recs[0].warnings]
