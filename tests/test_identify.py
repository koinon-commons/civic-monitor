import numpy as np
import pytest
from conftest import make_ambient
from koinon_schema.provenance import Provenance

from civic_monitor.identify import N_BOOT_DEFAULT, IdentifyError, identify


def test_identify_recovers_known_frequencies_with_interval():
    rec = make_ambient([2.0, 5.5, 9.0], seed=1)
    est = identify(rec, seed=7)
    got = [q.value for q in est.frequencies]
    np.testing.assert_allclose(got, [2.0, 5.5, 9.0], atol=0.1)
    for q, f in zip(est.frequencies, [2.0, 5.5, 9.0], strict=True):
        assert q.unit == "Hz"
        assert q.samples is not None and len(q.samples) == N_BOOT_DEFAULT
        assert q.interval is not None and q.interval[0] <= q.interval[1]
        assert q.std_dev is not None and q.std_dev > 0.0
        assert abs(q.value - f) < 0.1


def test_identify_is_seeded_and_tagged_synthetic():
    rec = make_ambient([2.0, 5.5], seed=2)
    a = identify(rec, seed=3, n_modes=2)
    b = identify(rec, seed=3, n_modes=2)
    c = identify(rec, seed=4, n_modes=2)
    assert a.frequencies[0].samples == b.frequencies[0].samples
    assert a.frequencies[0].samples != c.frequencies[0].samples
    assert a.seed == 3
    assert all(q.provenance is Provenance.SYNTHETIC for q in a.frequencies)
    assert a.provenance is Provenance.SYNTHETIC


def test_identify_window_frequencies_shape():
    rec = make_ambient([3.0, 7.0], seed=5, duration_s=600.0)
    est = identify(rec, seed=1, n_modes=2)
    assert est.window_freq_hz.shape == (10, 2)
    assert est.window_start_s.shape == (10,)
    assert est.window_temp_c is None


def test_identify_skips_windows_with_gaps_and_does_not_repair():
    rec = make_ambient([3.0], seed=6, duration_s=600.0)
    keep = np.ones(rec.n_samples, dtype=bool)
    keep[7000:7050] = False  # 0.5 s gap inside window 1
    rec.time_s, rec.accel = rec.time_s[keep], rec.accel[keep]
    est = identify(rec, seed=1, n_modes=1)
    assert 1 in est.skipped_windows
    assert est.window_freq_hz.shape[0] == 9


def test_identify_refuses_too_few_windows():
    rec = make_ambient([3.0], seed=8, duration_s=200.0)
    with pytest.raises(IdentifyError, match="valid windows"):
        identify(rec, seed=1, n_modes=1)


def test_identify_interval_coverage_sanity():
    """Informal check; the formal coverage criterion belongs to the synth unit."""
    hits, total = 0, 0
    for seed in range(20):
        est = identify(make_ambient([2.0, 5.5], seed=100 + seed, duration_s=600.0), seed, n_modes=2)
        for q, f in zip(est.frequencies, [2.0, 5.5], strict=True):
            assert q.interval is not None
            hits += int(q.interval[0] <= f <= q.interval[1])
            total += 1
    assert hits / total >= 0.7
