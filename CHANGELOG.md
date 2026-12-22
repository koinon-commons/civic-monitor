# Changelog

## Unreleased

### Added
- Docs: gallery, theory (equations and references), API reference (mkdocstrings), worked examples; `scripts/figures/make_figures.py` generating every image from `SYNTHETIC` runs; animated frequency-drift GIF and a social-preview image.
- README badges, install note (side-by-side clone with `koinon-schema`) and repository map.
- `CITATION.cff` and `SECURITY.md`.
- GitHub Actions: `ci.yml` (ruff, pyright, pytest, licence gate) and `docs.yml` (mkdocs-material site on GitHub Pages, CI only).
- `mkdocs.yml` over `docs/`.
- Four executed tutorials in `docs/tutorials/` (first assessment, data quality, thresholds and false alarms, temperature) with outputs captured by `scripts/docs/run_tutorials.py`.
- How-to guides (own data, choosing a threshold, periodic monitoring, reading the report), and pages for architecture, design choices, verification, limitations, FAQ, glossary and the changelog.
- Figures from real `SYNTHETIC` runs: interval coverage, interval width against record length, change probability against the true shift, threshold sensitivity, and data-quality warnings (`scripts/figures/make_figures_extra.py`, numbers in `docs/_static/data/figure_numbers.json`).
- Theory sections on the three kinds of uncertainty, why a window bootstrap, and frequency against stiffness; two further references.
- Docstrings on the remaining private helpers; `tests/test_docs_site.py` checks tutorials, docstrings, the API page, figures, navigation and prose rules.

### Changed
- README rewritten (why, what it does, quickstart, gallery, documentation, layout, verification, status, repo map).
- Build-process notes (`DECISIONS.md`, `GATE_REPORT.md`, `NEEDS_SOURCES.md`) removed from the tree; their lasting content is in the design-choices and verification pages.

### Fixed
- None.

## v0.1.1

### Added
- `identify.interval_widening` and `scripts/measure_m1_coverage.py`.

### Changed
- `identify` refines peaks on the velocity spectrum, widens the percentile interval for few windows, and defaults to 1000 resamples (was 200). Frequencies move by about 0.1 % (the old acceleration-peak bias is removed).
- M1 now tests nominal 0.95 coverage within binomial sampling error (200 trials, floors 0.904 per mode and 0.923 pooled) instead of 0.80 per mode and 0.90 pooled.

### Fixed
- The 95 % `identify` interval covered 0.89, 0.95, 0.99 by mode; it now covers 0.937, 0.948, 0.961 (pooled 0.949, 1000 trials).

## v0.1.0

### Added
- `change`: posterior relative shift, change probability and false-alarm rate per mode, with an owner-set threshold.
- `report`: static HTML trend page (inline SVG, no scripts) and one `Assessment` per period, with a provenance banner and named data-quality warnings.
- `synth`: shear-building simulator with a known frequency shift, gap and clipping helpers. All output `SYNTHETIC`.
- `examples/quickstart.py` and the README quickstart.
- Acceptance tests M1 to M6 and D1, D3, D4; `GATE_REPORT.md`.

### Changed
- `ingest.check_all` added; `ingest` uses it. No behaviour change.

### Fixed
- None.

## v0.1.0-alpha.2

### Added
- `synth`, `change` and `report` modules with tests and docs pages.
- Acceptance tests M1 to M6 and D1, D3, D4 (D2 was already a test).

### Changed
- `ingest.check_all` added; `ingest` uses it. No behaviour change.

### Fixed
- None.

## v0.1.0-alpha.1

### Added
- Repository scaffold, gate runner (`scripts/gate.py`), licence gate and `gates.json` with M1-M6 and D1-D4.
- `ingest`: CSV reader with named warnings for gaps, non-monotonic time, clipping, sample-rate mismatch and drift. Nothing is repaired.
- `identify`: Welch spectra per window, parabolic peak refinement, seeded window bootstrap intervals.
- `baseline`: per-mode reference distribution with optional temperature term and posterior samples.
- Docs pages for the three modules and `METHODS.md`.
