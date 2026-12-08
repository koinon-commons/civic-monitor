import re
from pathlib import Path

from civic_monitor.report import BANNER_TEXT

README = Path(__file__).resolve().parent.parent / "README.md"
FENCE = re.compile(r"^```python quickstart\n(.*?)^```", re.DOTALL | re.MULTILINE)


def test_readme_quickstart_runs_and_writes_a_bannered_report(tmp_path, monkeypatch):
    blocks = FENCE.findall(README.read_text(encoding="utf-8"))
    assert len(blocks) == 1
    monkeypatch.chdir(tmp_path)
    exec(compile(blocks[0], "README quickstart", "exec"), {"__name__": "__quickstart__"})
    page = (tmp_path / "civic_monitor_report" / "report.html").read_text(encoding="utf-8")
    assert BANNER_TEXT in page
