# Changelog

## v0.1.0-alpha.1

### Added
- Repository scaffold, gate runner (`scripts/gate.py`), licence gate and `gates.json` with M1-M6 and D1-D4.
- `ingest`: CSV reader with named warnings for gaps, non-monotonic time, clipping, sample-rate mismatch and drift. Nothing is repaired.
- `identify`: Welch spectra per window, parabolic peak refinement, seeded window bootstrap intervals.
- `baseline`: per-mode reference distribution with optional temperature term and posterior samples.
- Docs pages for the three modules and `METHODS.md`.
