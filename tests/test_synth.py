import numpy as np
import pytest
from koinon_schema.provenance import Provenance

from civic_monitor.identify import identify
from civic_monitor.ingest import check_clipping, check_gaps
from civic_monitor.synth import (
    SynthError,
    SynthStructure,
    simulate,
    true_frequencies_hz,
    with_clipping,
    with_gap,
)

STRUCT = SynthStructure()


def test_true_frequencies_match_closed_form_for_uniform_shear_building():
    f = true_frequencies_hz(STRUCT)
    k_over_m = 8.0e7 / 1.0e5
    expected = [
        np.sqrt(k_over_m * 2.0 * (1.0 - np.cos((2 * j - 1) * np.pi / 7.0))) / (2 * np.pi)
        for j in (1, 2, 3)
    ]
    np.testing.assert_allclose(f, expected, rtol=1e-10)


def test_shift_scales_every_frequency_exactly():
    base = true_frequencies_hz(STRUCT)
    np.testing.assert_allclose(true_frequencies_hz(STRUCT, 0.03), base * 1.03, rtol=1e-10)
    np.testing.assert_allclose(true_frequencies_hz(STRUCT, -0.05), base * 0.95, rtol=1e-10)


def test_simulate_is_seeded_and_synthetic():
    a = simulate(STRUCT, seed=1, duration_s=60.0)
    b = simulate(STRUCT, seed=1, duration_s=60.0)
    c = simulate(STRUCT, seed=2, duration_s=60.0)
    assert a.provenance is Provenance.SYNTHETIC
    np.testing.assert_array_equal(a.accel, b.accel)
    assert not np.array_equal(a.accel, c.accel)
    assert a.accel.shape == (3000, 3)


def test_identify_finds_simulated_frequencies():
    rec = simulate(STRUCT, seed=3)
    est = identify(rec, seed=1)
    np.testing.assert_allclose(
        [q.value for q in est.frequencies], true_frequencies_hz(STRUCT), rtol=0.01
    )


def test_gap_and_clipping_helpers_trigger_ingest_checks():
    rec = simulate(STRUCT, seed=4, duration_s=300.0)
    assert check_gaps(rec) == [] and check_clipping(rec) == []
    gapped = with_gap(rec, 100.0, 2.0)
    assert gapped.n_samples == rec.n_samples - 100
    assert [w.code for w in check_gaps(gapped)] == ["GAP"]
    assert [w.code for w in check_clipping(with_clipping(rec))] == ["CLIPPING"]


def test_bad_structure_and_clip_fraction_raise():
    with pytest.raises(SynthError):
        true_frequencies_hz(SynthStructure(stiffness_n_per_m=(1.0,)))
    with pytest.raises(SynthError):
        with_clipping(simulate(STRUCT, seed=1, duration_s=30.0), 1.5)
