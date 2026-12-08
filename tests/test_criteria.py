"""Acceptance criteria M1 to M6 and D1, D3, D4 (D2 lives in test_docs_examples.py).

gates.json already listed D1 to D4 when this file was written, so it was not
edited; the documentation criteria are tests here (see docs/DECISIONS.md D-009).
"""

import re
import runpy
import subprocess
import tomllib
from pathlib import Path

import numpy as np
from koinon_schema.provenance import Provenance
from packaging.version import Version

import civic_monitor
from civic_monitor.baseline import build_baseline
from civic_monitor.change import detect_change
from civic_monitor.identify import identify
from civic_monitor.ingest import check_all
from civic_monitor.report import BANNER_TEXT, PeriodReport, assessment_for_period, render_html
from civic_monitor.synth import (
    SynthStructure,
    simulate,
    true_frequencies_hz,
    with_clipping,
    with_gap,
)

ROOT = Path(__file__).resolve().parent.parent
STRUCT = SynthStructure()
TRUE_HZ = true_frequencies_hz(STRUCT)

# Nominal 95 % window-bootstrap interval of `identify`. Measured on 1000 seeded
# trials: 0.937, 0.948, 0.961 by mode (pooled 0.949). The test asks for 0.95
# within sampling error: with n trials per mode the binomial standard deviation
# of a coverage fraction is sqrt(0.95 * 0.05 / n), and the floor is 3 of them
# below 0.95 (one-sided), for each mode (n trials) and pooled (3 n trials).
# See docs/METHODS.md.
M1_TRIALS = 200
M1_NOMINAL = 0.95
M1_TOL_SIGMAS = 3.0
M1_FLOOR_PER_MODE = M1_NOMINAL - M1_TOL_SIGMAS * (M1_NOMINAL * (1 - M1_NOMINAL) / M1_TRIALS) ** 0.5
M1_FLOOR_POOLED = (
    M1_NOMINAL - M1_TOL_SIGMAS * (M1_NOMINAL * (1 - M1_NOMINAL) / (3 * M1_TRIALS)) ** 0.5
)

M2_TRIALS = 200
M2_THRESHOLD = 0.003
M2_SIGMAS = 3.5


def test_criterion_M1_identify_interval_coverage_on_synthetic_records():
    hits = np.zeros(3)
    for i in range(M1_TRIALS):
        est = identify(simulate(STRUCT, 1000 + i, 900.0), seed=i)
        for j, q in enumerate(est.frequencies):
            assert q.interval is not None
            hits[j] += q.interval[0] <= TRUE_HZ[j] <= q.interval[1]
    per_mode = hits / M1_TRIALS
    assert per_mode.min() >= M1_FLOOR_PER_MODE, per_mode
    assert hits.sum() / (3 * M1_TRIALS) >= M1_FLOOR_POOLED, per_mode


def test_criterion_M2_alarm_rate_matches_stated_false_alarm_rate_without_change():
    alarms = np.zeros(3)
    stated = np.zeros(3)
    for i in range(M2_TRIALS):
        base = build_baseline(identify(simulate(STRUCT, 1000 + i, 900.0), seed=i, n_boot=10), i)
        new = identify(simulate(STRUCT, 9000 + i, 600.0), seed=i, n_boot=10)
        res = detect_change(base, new, M2_THRESHOLD, seed=i, n_sim=400)
        for j, m in enumerate(res.modes):
            alarms[j] += m.alarm
            stated[j] += m.false_alarm_rate.value
    observed = alarms / M2_TRIALS
    expected = stated / M2_TRIALS
    se = np.sqrt(np.maximum(expected, 1.0 / M2_TRIALS) * (1 - expected) / M2_TRIALS)
    assert expected.max() > 0.01, "threshold too large for the check to mean anything"
    assert np.all(np.abs(observed - expected) <= M2_SIGMAS * se), (observed, expected, se)


def test_criterion_M3_larger_shift_never_lowers_mean_change_probability():
    shifts = [0.0, 0.005, 0.01, 0.02, 0.04]
    mean_p = np.zeros((len(shifts), 3))
    n_seeds = 20
    for i in range(n_seeds):
        bl = build_baseline(identify(simulate(STRUCT, 1000 + i, 900.0), seed=i, n_boot=10), i)
        for s, shift in enumerate(shifts):
            new = identify(simulate(STRUCT, 7000 + i, 600.0, shift=shift), seed=i, n_boot=10)
            res = detect_change(bl, new, 0.02, seed=i, n_sim=50)
            mean_p[s] += np.array([m.probability.value for m in res.modes]) / n_seeds
    assert np.all(np.diff(mean_p, axis=0) >= 0.0), mean_p
    assert np.all(np.diff(mean_p.mean(axis=1)) > 0.0), mean_p


def test_criterion_M4_gap_and_clipping_are_named_in_the_report():
    bl = build_baseline(identify(simulate(STRUCT, 1, 900.0), seed=1, n_boot=10), 1)
    for damage, code in ((lambda r: with_gap(r, 100.0, 2.0), "GAP"), (with_clipping, "CLIPPING")):
        rec = damage(simulate(STRUCT, 2, 600.0))
        warns = check_all(rec)
        assert code in {w.code for w in warns}
        est = identify(rec, seed=1, n_boot=10)
        page = render_html("b", [PeriodReport("p", est, detect_change(bl, est, 0.02, 1), warns)])
        assert f"<code>{code}</code>" in page


def test_criterion_M5_every_output_is_synthetic_and_shows_the_banner(tmp_path):
    bl = build_baseline(identify(simulate(STRUCT, 1, 900.0), seed=1, n_boot=10), 1)
    est = identify(simulate(STRUCT, 2, 600.0, shift=-0.03), seed=2, n_boot=10)
    period = PeriodReport("p", est, detect_change(bl, est, 0.02, 2), [])
    assessment = assessment_for_period("b", period, seed=2)
    assert assessment.overall_provenance is Provenance.SYNTHETIC
    assert all(q.provenance is Provenance.SYNTHETIC for q in assessment.results.values())
    assert all(m.probability.provenance is Provenance.SYNTHETIC for m in period.change.modes)
    assert BANNER_TEXT in render_html("b", [period])
    out = runpy.run_path(str(ROOT / "examples" / "quickstart.py"))["main"](tmp_path)
    assert BANNER_TEXT in out["html_path"].read_text(encoding="utf-8")
    assert out["assessment"].overall_provenance is Provenance.SYNTHETIC


FORBIDDEN = re.compile(r"\b(safe|unsafe|cleared|condemned)\b", re.IGNORECASE)


def test_criterion_M6_no_verdict_phrases_in_package_or_report():
    for path in sorted((ROOT / "src").rglob("*")):
        if path.suffix in {".py", ".html", ".txt", ".md", ".j2"}:
            text = path.read_text(encoding="utf-8")
            assert FORBIDDEN.search(text) is None, path
    bl = build_baseline(identify(simulate(STRUCT, 1, 900.0), seed=1, n_boot=10), 1)
    est = identify(simulate(STRUCT, 2, 600.0, shift=-0.1), seed=2, n_boot=10)
    page = render_html("b", [PeriodReport("p", est, detect_change(bl, est, 0.02, 2), [])])
    assert FORBIDDEN.search(page) is None


def test_criterion_D1_every_module_has_a_docs_page():
    modules = [
        p.stem for p in (ROOT / "src" / "civic_monitor").glob("*.py") if p.stem != "__init__"
    ]
    assert modules
    missing = [m for m in modules if not (ROOT / "docs" / f"{m}.md").is_file()]
    assert missing == []


def _git(*args: str) -> str:
    out = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True)
    return out.stdout


def test_criterion_D3_changelog_covers_every_tag_and_version_matches_latest():
    tags = [t for t in _git("tag", "--list").split() if t]
    assert tags
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    sections = set(re.findall(r"^## (\S+)", changelog, flags=re.MULTILINE))
    assert [t for t in tags if t not in sections] == []
    latest = max(tags, key=lambda t: Version(t.lstrip("v")))
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert Version(pyproject["project"]["version"]) == Version(latest.lstrip("v"))
    assert Version(civic_monitor.__version__) == Version(latest.lstrip("v"))


ALLOWED_PREFIX = re.compile(r"^(feat|fix|test|docs|refactor|chore|wip): \S")
ATTRIBUTION = re.compile(
    r"co-authored-by|generated with|signed-off-by|\b(claude|anthropic|gpt|gemini|copilot)\b",
    re.IGNORECASE,
)


def test_criterion_D4_commit_subjects_have_prefix_and_no_attribution():
    messages = [m for m in _git("log", "--format=%B%x00").split("\x00") if m.strip()]
    assert messages
    for message in messages:
        subject = message.strip().splitlines()[0]
        assert ALLOWED_PREFIX.match(subject), subject
        assert ATTRIBUTION.search(message) is None, message
