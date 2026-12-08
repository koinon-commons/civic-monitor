import numpy as np
import pytest
from koinon_schema.provenance import Provenance

from civic_monitor.baseline import build_baseline
from civic_monitor.change import ChangeError, detect_change
from civic_monitor.identify import ModalEstimate, identify
from civic_monitor.synth import SynthStructure, simulate

STRUCT = SynthStructure()


def _fake_estimate(freq, temps, sensor="s", prov=Provenance.SYNTHETIC):
    n = len(freq)
    return ModalEstimate(
        sensor_id=sensor,
        provenance=prov,
        frequencies=[],
        window_freq_hz=np.asarray(freq, dtype=float).reshape(n, -1),
        window_start_s=np.arange(n) * 60.0,
        window_temp_c=None if temps is None else np.asarray(temps, dtype=float),
        n_windows_total=n,
        skipped_windows=[],
        sample_rate_hz=50.0,
        window_s=60.0,
        segment_s=30.0,
        level=0.95,
        n_boot=10,
        seed=0,
        freqs_hz=np.array([]),
        mean_psd=np.array([]),
    )


def _baseline(seed=0, n=20, temps=None):
    rng = np.random.default_rng(seed)
    n = n if temps is None else temps.size
    freq = 4.0 + 0.02 * rng.standard_normal(n)
    if temps is not None:
        freq = freq - 0.01 * (temps - temps.mean())
    return build_baseline(_fake_estimate(freq, temps), seed=1)


def test_no_shift_gives_low_probability_and_large_shift_gives_high():
    bl = _baseline()
    rng = np.random.default_rng(5)
    same = _fake_estimate(4.0 + 0.02 * rng.standard_normal(12), None)
    moved = _fake_estimate(4.2 + 0.02 * rng.standard_normal(12), None)
    low = detect_change(bl, same, threshold=0.02, seed=1).modes[0]
    high = detect_change(bl, moved, threshold=0.02, seed=1).modes[0]
    assert low.probability.value < 0.2 and not low.alarm
    assert high.probability.value > 0.99 and high.alarm
    assert high.shift_rel.interval is not None
    assert 0.03 < high.shift_rel.interval[0] < high.shift_rel.interval[1] < 0.07


def test_result_has_uncertainty_seed_and_provenance():
    bl = _baseline()
    new = _fake_estimate(4.05 + 0.02 * np.random.default_rng(2).standard_normal(10), None)
    a = detect_change(bl, new, threshold=0.01, seed=9)
    b = detect_change(bl, new, threshold=0.01, seed=9)
    m = a.modes[0]
    assert a.seed == 9 and a.provenance is Provenance.SYNTHETIC
    assert m.probability.samples == b.modes[0].probability.samples
    for q in (m.shift_rel, m.probability, m.false_alarm_rate):
        assert q.provenance is Provenance.SYNTHETIC
        assert q.interval is not None and q.samples
    assert 0.0 <= m.false_alarm_rate.value <= 1.0
    assert m.probability.unit == "probability"


def test_temperature_term_removes_a_temperature_driven_shift():
    temps = np.linspace(5.0, 25.0, 30)
    bl = _baseline(temps=temps)
    new_t = np.full(10, 35.0)
    rng = np.random.default_rng(3)
    new = _fake_estimate(
        4.0 - 0.01 * (new_t - temps.mean()) + 0.02 * rng.standard_normal(10), new_t
    )
    m = detect_change(bl, new, threshold=0.01, seed=2).modes[0]
    assert m.probability.value < 0.2
    plain = _baseline()
    m_plain = detect_change(plain, _fake_estimate(new.window_freq_hz[:, 0], None), 0.01, 2).modes[0]
    assert m_plain.probability.value > 0.9


def test_refuses_mismatches_and_bad_arguments():
    bl = _baseline()
    ok = _fake_estimate(np.full(5, 4.0), None)
    with pytest.raises(ChangeError, match="threshold"):
        detect_change(bl, ok, threshold=0.0, seed=1)
    with pytest.raises(ChangeError, match="alarm_probability"):
        detect_change(bl, ok, threshold=0.01, seed=1, alarm_probability=1.0)
    with pytest.raises(ChangeError, match="different sensors"):
        detect_change(bl, _fake_estimate(np.full(5, 4.0), None, sensor="other"), 0.01, 1)
    with pytest.raises(ChangeError, match="modes"):
        detect_change(bl, _fake_estimate(np.full((5, 2), 4.0), None), 0.01, 1)
    with pytest.raises(ChangeError, match="at least 2"):
        detect_change(bl, _fake_estimate(np.full(1, 4.0), None), 0.01, 1)
    with_t = _baseline(temps=np.linspace(5.0, 25.0, 20))
    with pytest.raises(ChangeError, match="temperature"):
        detect_change(with_t, ok, 0.01, 1)


def test_synthetic_pipeline_detects_a_known_shift():
    base = identify(simulate(STRUCT, 1, 900.0), seed=1)
    bl = build_baseline(base, seed=1)
    new = identify(simulate(STRUCT, 2, 600.0, shift=-0.05), seed=2)
    res = detect_change(bl, new, threshold=0.02, seed=3)
    assert all(m.alarm for m in res.modes)
    assert all(m.shift_rel.value < -0.04 for m in res.modes)
