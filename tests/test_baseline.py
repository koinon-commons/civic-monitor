import numpy as np
import pytest
from conftest import make_ambient
from koinon_schema.provenance import Provenance

from civic_monitor.baseline import BaselineError, build_baseline
from civic_monitor.identify import ModalEstimate, identify
from civic_monitor.ingest import AccelRecord


def _estimate(freqs, temps=None, provenance=Provenance.SYNTHETIC) -> ModalEstimate:
    freqs = np.asarray(freqs, dtype=float).reshape(len(freqs), -1)
    return ModalEstimate(
        sensor_id="s",
        provenance=provenance,
        frequencies=[],
        window_freq_hz=freqs,
        window_start_s=np.arange(freqs.shape[0]) * 60.0,
        window_temp_c=None if temps is None else np.asarray(temps, dtype=float),
        n_windows_total=freqs.shape[0],
        skipped_windows=[],
        sample_rate_hz=100.0,
        window_s=60.0,
        segment_s=30.0,
        level=0.95,
        n_boot=200,
        seed=0,
        freqs_hz=np.array([]),
        mean_psd=np.array([]),
    )


def test_baseline_recovers_mean_and_scatter_without_temperature():
    rng = np.random.default_rng(0)
    y = 4.0 + 0.03 * rng.standard_normal(60)
    bl = build_baseline(_estimate(y), seed=1)
    m = bl.modes[0]
    assert m.temp_slope_hz_per_c is None
    assert m.mean_hz.interval is not None
    assert m.mean_hz.interval[0] < 4.0 < m.mean_hz.interval[1]
    assert m.scatter_hz.interval is not None
    assert m.scatter_hz.interval[0] < 0.03 < m.scatter_hz.interval[1]
    assert m.mean_hz.unit == "Hz"
    assert any("no temperature column" in n for n in bl.notes)


def test_baseline_fits_temperature_slope_with_interval():
    rng = np.random.default_rng(1)
    temps = np.linspace(5.0, 25.0, 60)
    y = 5.0 - 0.01 * (temps - 15.0) + 0.02 * rng.standard_normal(60)
    m = build_baseline(_estimate(y, temps), seed=2).modes[0]
    slope = m.temp_slope_hz_per_c
    assert slope is not None and slope.interval is not None
    assert slope.interval[0] < -0.01 < slope.interval[1]
    assert slope.unit == "Hz/degC"
    assert m.reference_temp_c == pytest.approx(15.0)
    assert m.mean_hz.interval is not None
    assert m.mean_hz.interval[0] < 5.0 < m.mean_hz.interval[1]


def test_baseline_skips_temperature_term_when_range_is_small():
    rng = np.random.default_rng(2)
    y = 4.0 + 0.03 * rng.standard_normal(20)
    bl = build_baseline(_estimate(y, np.full(20, 12.0)), seed=1)
    assert bl.modes[0].temp_slope_hz_per_c is None
    assert any("below" in n for n in bl.notes)


def test_baseline_is_seeded_and_carries_provenance():
    y = 4.0 + 0.03 * np.random.default_rng(3).standard_normal(30)
    a = build_baseline(_estimate(y), seed=5)
    b = build_baseline(_estimate(y), seed=5)
    assert a.modes[0].mean_hz.samples == b.modes[0].mean_hz.samples
    assert a.seed == 5
    assert a.provenance is Provenance.SYNTHETIC
    assert a.modes[0].mean_hz.provenance is Provenance.SYNTHETIC


def test_baseline_refuses_too_few_windows():
    with pytest.raises(BaselineError, match="at least 8"):
        build_baseline(_estimate([4.0, 4.1, 3.9]), seed=1)


def test_baseline_draw_matches_stored_quantiles():
    y = 4.0 + 0.03 * np.random.default_rng(4).standard_normal(40)
    m = build_baseline(_estimate(y), seed=1).modes[0]
    mu, slope, sigma = m.draw(4000, np.random.default_rng(9))
    assert mu.shape == slope.shape == sigma.shape == (4000,)
    assert np.all(slope == 0.0)
    assert abs(float(np.mean(mu)) - m.mean_hz.value) < 0.01


def test_baseline_end_to_end_with_temperature_dependent_frequency():
    chunks = []
    offset = 0.0
    temps = np.linspace(5.0, 25.0, 16)
    for i, temp in enumerate(temps):
        f = 5.0 - 0.01 * (temp - 15.0)
        c = make_ambient([f], seed=40 + i, duration_s=60.0, temperature_c=temp)
        chunks.append((c.time_s + offset, c.accel, c.temperature_c))
        offset += 60.0
    rec = AccelRecord(
        "e2e",
        np.concatenate([c[0] for c in chunks]),
        np.concatenate([c[1] for c in chunks]),
        100.0,
        np.concatenate([c[2] for c in chunks if c[2] is not None]),
        Provenance.SYNTHETIC,
    )
    est = identify(rec, seed=1, n_modes=1, min_windows=8)
    m = build_baseline(est, seed=2).modes[0]
    slope = m.temp_slope_hz_per_c
    assert slope is not None and slope.interval is not None
    assert slope.interval[0] < -0.01 < slope.interval[1]
