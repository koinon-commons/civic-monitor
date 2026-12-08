"""End-to-end demonstration on simulated data. Everything here is SYNTHETIC.

Run: ``uv run python examples/quickstart.py``. The test suite runs this file.
"""

import sys
from pathlib import Path

from civic_monitor.baseline import build_baseline
from civic_monitor.change import detect_change
from civic_monitor.identify import identify
from civic_monitor.ingest import check_all
from civic_monitor.report import PeriodReport, assessment_for_period, write_report
from civic_monitor.synth import SynthStructure, simulate

THRESHOLD = 0.02  # relative frequency shift the owner cares about (2 %)


def main(out_dir: Path) -> dict:
    """Simulate a baseline and two periods, then write the report.

    Parameters
    ----------
    out_dir : Path
        Folder for ``report.html``.

    Returns
    -------
    dict
        ``html_path`` and the last period's ``assessment``. Everything is
        tagged ``SYNTHETIC``.
    """
    structure = SynthStructure()
    baseline = build_baseline(identify(simulate(structure, seed=1, duration_s=900.0), seed=1), 1)
    periods = []
    for i, shift in enumerate([0.0, -0.04], start=1):
        record = simulate(structure, seed=10 + i, duration_s=600.0, shift=shift)
        estimate = identify(record, seed=i)
        change = detect_change(baseline, estimate, threshold=THRESHOLD, seed=i)
        periods.append(PeriodReport(f"period {i}", estimate, change, check_all(record)))
    html_path = write_report(Path(out_dir) / "report.html", "demo-building", periods)
    assessment = assessment_for_period("demo-building", periods[-1], seed=2)
    return {"html_path": html_path, "assessment": assessment}


if __name__ == "__main__":
    result = main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("civic_monitor_report"))
    print(f"wrote {result['html_path']}")
    print(f"overall provenance: {result['assessment'].overall_provenance.value}")
