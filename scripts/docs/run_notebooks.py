"""Execute the tutorial notebooks and store their real outputs in the .ipynb files.

Needs nbclient, nbformat and ipykernel, which are docs tooling and not project dependencies.

    uv run --with nbclient --with nbformat --with ipykernel python scripts/docs/run_notebooks.py
"""

from __future__ import annotations

from pathlib import Path

import nbformat
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[2]
PAGES = ROOT / "docs" / "tutorials"


def main() -> int:
    """Run every tutorial notebook in its own folder and write the outputs back."""
    for path in sorted(PAGES.glob("[0-9]*.ipynb")):
        nb = nbformat.read(path, as_version=4)
        client = NotebookClient(
            nb, timeout=300, kernel_name="python3", resources={"metadata": {"path": str(PAGES)}}
        )
        client.execute()
        nbformat.write(nb, path)
        print(f"{path.name}: ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
