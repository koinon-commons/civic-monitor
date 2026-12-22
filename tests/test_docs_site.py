"""Checks on the documentation site: tutorials run, docstrings exist, links and figures resolve."""

import ast
import importlib
import importlib.util
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
SRC = ROOT / "src" / "civic_monitor"


def _load_runner():
    spec = importlib.util.spec_from_file_location(
        "run_tutorials", ROOT / "scripts" / "docs" / "run_tutorials.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


TUTORIALS = sorted((DOCS / "tutorials").glob("[0-9]*.md"))


@pytest.mark.parametrize("page", TUTORIALS, ids=lambda p: p.name)
def test_tutorial_runs_and_has_an_output_for_every_printing_block(page):
    runner = _load_runner()
    text = page.read_text(encoding="utf-8")
    assert "```python tutorial" in text
    fresh = runner.execute(text, page.name)
    # Platform digits may differ, but the shape of each stored output must match a fresh run.
    assert fresh.count("```text output") == text.count("```text output")
    assert len(fresh.splitlines()) == len(text.splitlines())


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
