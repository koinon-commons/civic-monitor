import re
from pathlib import Path

import pytest

DOCS = Path(__file__).resolve().parent.parent / "docs"
FENCE = re.compile(r"^```python example\n(.*?)^```", re.DOTALL | re.MULTILINE)


def _examples() -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    for page in sorted(DOCS.rglob("*.md")):
        for i, block in enumerate(FENCE.findall(page.read_text(encoding="utf-8"))):
            found.append((f"{page.relative_to(DOCS).as_posix()}#{i}", block))
    return found


@pytest.mark.parametrize(("name", "code"), _examples(), ids=lambda v: v if "\n" not in v else "")
def test_criterion_D2_docs_example_runs(name, code):
    exec(compile(code, name, "exec"), {"__name__": "__docs_example__"})
