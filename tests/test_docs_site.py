"""Checks on the documentation site: tutorials run, docstrings exist, links and figures resolve."""

import ast
import contextlib
import importlib
import io
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
SRC = ROOT / "src" / "civic_monitor"


TUTORIALS = sorted((DOCS / "tutorials").glob("[0-9]*.ipynb"))


def _code_cells(page):
    cells = json.loads(page.read_text(encoding="utf-8"))["cells"]
    return [c for c in cells if c["cell_type"] == "code"]


@pytest.mark.parametrize("page", TUTORIALS, ids=lambda p: p.name)
def test_tutorial_notebook_runs_and_stores_an_output_for_every_printing_cell(page, monkeypatch):
    monkeypatch.chdir(page.parent)
    cells = _code_cells(page)
    assert len(cells) >= 3
    namespace: dict[str, object] = {"__name__": "__tutorial__"}
    for number, cell in enumerate(cells, start=1):
        source = "".join(cell["source"])
        stored = cell["outputs"]
        if source.startswith("from IPython.display import Image"):
            # A figure cell: a stored image output must exist and the file must be there.
            assert any("image/png" in o.get("data", {}) for o in stored), f"{page.name}#{number}"
            assert (page.parent / source.split('filename="')[1].split('"')[0]).is_file()
            continue
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            exec(compile(source, f"{page.name}#{number}", "exec"), namespace)
        printed = buffer.getvalue()
        streams = [o for o in stored if o["output_type"] == "stream" and o["name"] == "stdout"]
        assert bool(printed.strip()) == bool(streams), f"{page.name}#{number}"
        if streams:
            # Platform digits may differ, but the shape of each stored output must match.
            assert len("".join("".join(o["text"]) for o in streams).splitlines()) == len(
                printed.splitlines()
            )


def _definitions():
    for path in sorted(SRC.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        yield path.name, "<module>", tree
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
                yield path.name, node.name, node


@pytest.mark.parametrize(
    ("file", "name", "node"), list(_definitions()), ids=lambda v: v if isinstance(v, str) else ""
)
def test_every_module_class_and_function_has_a_docstring(file, name, node):
    assert ast.get_docstring(node), f"{file}:{name} has no docstring"


def test_api_page_lists_only_names_that_exist():
    page = (DOCS / "api.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\| `civic_monitor\.(\w+)` \| (.+) \|$", page, flags=re.MULTILINE)
    assert len(rows) == 6
    for module_name, names in rows:
        module = importlib.import_module(f"civic_monitor.{module_name}")
        for name in re.findall(r"`(\w+)`", names):
            assert hasattr(module, name), f"{module_name}.{name}"


def test_api_page_lists_every_public_function_and_class():
    page = (DOCS / "api.md").read_text(encoding="utf-8")
    for path in sorted(SRC.glob("*.py")):
        if path.stem == "__init__":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in tree.body:
            if isinstance(node, ast.FunctionDef | ast.ClassDef) and not node.name.startswith("_"):
                assert f"`{node.name}`" in page, f"{path.stem}.{node.name} missing from api.md"


def test_no_em_dashes_in_prose_or_source():
    files = [ROOT / "README.md", ROOT / "CONTRIBUTING.md", *DOCS.rglob("*.md"), *SRC.glob("*.py")]
    bad = [str(f.relative_to(ROOT)) for f in files if "—" in f.read_text(encoding="utf-8")]
    assert bad == []


def test_every_docs_page_is_in_the_navigation():
    nav = (ROOT / "mkdocs.yml").read_text(encoding="utf-8")
    missing = [
        p.relative_to(DOCS).as_posix()
        for p in DOCS.rglob("*.md")
        if p.relative_to(DOCS).as_posix() not in nav
    ]
    assert missing == []


def test_images_referenced_by_docs_and_readme_exist():
    pattern = re.compile(r"!\[[^\]]*\]\(([^)]+)\)|<img src=\"([^\"]+)\"")
    for page in [ROOT / "README.md", *DOCS.rglob("*.md")]:
        for match in pattern.finditer(page.read_text(encoding="utf-8")):
            target = match.group(1) or match.group(2)
            if target.startswith("http"):
                continue
            image = (page.parent / target).resolve()
            assert image.is_file() and image.stat().st_size > 1000, f"{page.name}: {target}"


def test_figure_numbers_are_consistent_with_the_text():
    numbers = json.loads((DOCS / "_static" / "data" / "figure_numbers.json").read_text("utf-8"))
    cov = numbers["coverage"]
    assert cov["n_trials"] == 60
    assert all(0.8 <= c <= 1.0 for c in cov["coverage"])
    verification = (DOCS / "verification.md").read_text(encoding="utf-8")
    for c in cov["coverage"]:
        assert f"{c:.3f}" in verification
    widths = [row["median_width_hz"] for row in numbers["width_vs_duration"]]
    assert widths[-1] < widths[0]
    assert numbers["quality"]["clean"] == []
    assert numbers["quality"]["15 s gap at t = 120 s"] == ["GAP"]


def test_no_process_documents_in_the_public_tree():
    for name in ("DECISIONS.md", "GATE_REPORT.md", "NEEDS_SOURCES.md"):
        assert not list(ROOT.glob(name)) and not (DOCS / name).exists()
