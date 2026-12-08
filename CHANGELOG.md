# Changelog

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
