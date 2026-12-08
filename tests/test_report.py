from koinon_schema.models import Assessment
from koinon_schema.provenance import Provenance

from civic_monitor.baseline import build_baseline
from civic_monitor.change import detect_change
from civic_monitor.identify import identify
from civic_monitor.ingest import check_all
from civic_monitor.report import (
    BANNER_TEXT,
    PeriodReport,
    assessment_for_period,
    render_html,
    write_report,
)
from civic_monitor.synth import SynthStructure, simulate, with_clipping, with_gap

STRUCT = SynthStructure()


def _periods(shifts=(0.0, -0.05), damage=None):
    bl = build_baseline(identify(simulate(STRUCT, 1, 900.0), seed=1), seed=1)
    periods = []
    for i, shift in enumerate(shifts):
        rec = simulate(STRUCT, 10 + i, 600.0, shift=shift)
        if damage is not None and i == len(shifts) - 1:
            rec = damage(rec)
        warns = check_all(rec)
        est = identify(rec, seed=i)
        periods.append(PeriodReport(f"period-{i + 1}", est, detect_change(bl, est, 0.02, i), warns))
    return periods


def test_check_all_collects_every_warning_kind():
    rec = with_clipping(with_gap(simulate(STRUCT, 1, 300.0), 100.0, 2.0))
    assert {w.code for w in check_all(rec)} == {"GAP", "CLIPPING"}


def test_assessment_is_valid_synthetic_and_has_uncertainty_on_every_result():
    p = _periods()[1]
    a = assessment_for_period("bldg-001", p, seed=5)
    assert isinstance(a, Assessment)
    assert a.overall_provenance is Provenance.SYNTHETIC
    assert a.seed == 5 and a.building_id == "bldg-001"
    for key, q in a.results.items():
        assert q.provenance is Provenance.SYNTHETIC, key
        assert q.interval is not None or q.samples, key
    assert "change_probability_0" in a.results and "false_alarm_rate_2" in a.results
    assert a.results["quality_warning_count"].value == 0.0
    Assessment.model_validate_json(a.model_dump_json())


def test_html_has_banner_trend_and_no_external_resources():
    page = render_html("bldg-001", _periods())
    assert BANNER_TEXT in page
    assert "<svg" in page and "<polyline" in page
    assert "period-1" in page and "period-2" in page
    lowered = page.lower()
    assert "<script" not in lowered and "http://" not in lowered.replace(
        "http://www.w3.org/2000/svg", ""
    )
    assert "https://" not in lowered


def test_html_names_gap_and_clipping_warnings():
    gap = render_html("b", _periods(damage=lambda r: with_gap(r, 100.0, 2.0)))
    assert "<code>GAP</code>" in gap
    clip = render_html("b", _periods(damage=with_clipping))
    assert "<code>CLIPPING</code>" in clip
    clean = render_html("b", _periods())
    assert "<code>GAP</code>" not in clean and "none raised" in clean


def test_write_report_creates_file(tmp_path):
    out = write_report(tmp_path / "sub" / "report.html", "b", _periods())
    text = out.read_text(encoding="utf-8")
    assert text.startswith("<!DOCTYPE html>") and BANNER_TEXT in text
