# Getting started

## Install

`civic-monitor` depends on `koinon-schema` through a path dependency (`../koinon-schema`), so clone the two repositories side by side:

```text
koinon/
  koinon-schema/
  civic-monitor/
```

```text
git clone https://github.com/koinon-commons/koinon-schema
git clone https://github.com/koinon-commons/civic-monitor
cd civic-monitor
uv sync
```

Python 3.12 or later. The runtime dependencies are NumPy, SciPy, pydantic and `koinon-schema`; see [Dependencies](DEPENDENCIES.md). It runs on a CPU, and the quickstart finishes in seconds.

## Run the quickstart

```text
uv run python examples/quickstart.py
```

It simulates a baseline and two later periods, then writes `civic_monitor_report/report.html`. Open that file in a browser. The page carries a banner because the data are simulated.

## Run the tests

```text
uv run pytest -q
uv run python scripts/gate.py
```

`scripts/gate.py` runs the acceptance criteria listed in `gates.json` together with the lint, type and licence checks. The criteria are described on the [Verification](verification.md) page. The whole suite takes a few minutes because the coverage criteria run hundreds of seeded trials.

## Build the docs

The site is built with mkdocs-material, which is not a project dependency:

```text
uv run --no-project --with mkdocs-material --with mkdocs-jupyter --with "mkdocstrings[python]" mkdocs build --strict
```

To refresh the stored outputs in the tutorial notebooks, and the figures:

```text
uv run --with nbclient --with nbformat --with ipykernel python scripts/docs/run_notebooks.py
uv run --with matplotlib --with pillow python scripts/figures/make_figures.py
uv run --with matplotlib python scripts/figures/make_figures_extra.py
```

## Next

Follow [Tutorial 1](tutorials/01_first_assessment.ipynb), or go to [How to use your own data](howto/own_data.md).
