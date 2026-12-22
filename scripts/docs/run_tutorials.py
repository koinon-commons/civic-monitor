"""Execute the tutorial pages and write their real outputs into them.

A tutorial page holds fenced blocks tagged ``python tutorial``. Blocks run in
order in one shared namespace per page. The text a block prints is stored in
the ``text output`` fence that follows it (created if absent).

    uv run python scripts/docs/run_tutorials.py          # rewrite outputs in place
    uv run python scripts/docs/run_tutorials.py --check  # run only, change nothing
"""

from __future__ import annotations

import contextlib
import io
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAGES = ROOT / "docs" / "tutorials"
BLOCK = re.compile(
    r"(?P<code>^```python tutorial\n(?P<src>.*?)^```\n)"
    r"(?:\nOutput:\n\n^```text output\n.*?^```\n)?",
    re.DOTALL | re.MULTILINE,
)


def execute(text: str, name: str = "page") -> str:
    """Run every tutorial block of ``text`` and return the text with fresh outputs."""
    namespace: dict[str, object] = {"__name__": "__tutorial__"}
    counter = 0

    def run(match: re.Match[str]) -> str:
        nonlocal counter
        counter += 1
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            exec(compile(match.group("src"), f"{name}#{counter}", "exec"), namespace)
        printed = buffer.getvalue().rstrip("\n")
        out = match.group("code")
        if printed:
            out += f"\nOutput:\n\n```text output\n{printed}\n```\n"
        return out

    return BLOCK.sub(run, text)


def main(argv: list[str]) -> int:
    """Rewrite (or with ``--check`` only run) every tutorial page."""
    check = "--check" in argv
    for page in sorted(PAGES.glob("[0-9]*.md")):
        text = page.read_text(encoding="utf-8")
        new = execute(text, page.name)
        if not check and new != text:
            page.write_text(new, encoding="utf-8")
        print(f"{page.name}: ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
