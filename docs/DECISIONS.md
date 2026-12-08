# Decisions

- D-001: pyproject version `0.1.0a1` (PEP 440 form of tag `v0.1.0-alpha.1`), so the version tracks the latest tag.
- D-002: ruff docstring rules use the numpy convention; tests and scripts are exempt.
- D-003: identify resamples whole windows (bootstrap), not samples, because samples within a window are strongly correlated.
- D-004: identify sums the three axis spectra, so a mode visible on any axis is found; it does not report mode shapes.
- D-005: identify uses the sample rate implied by timestamps, not the stated rate, because the time axis is what the data actually record; a mismatch is reported by ingest.
- D-006: baseline uses a flat prior on coefficients and Jeffreys prior on the variance, to avoid inventing prior constants not backed by a source file.
- D-007: baseline scatter is the window-to-window scatter, which includes spectral estimation noise; change must compare period means using scatter divided by the square root of the number of windows.
- D-008: the test generator in tests/conftest.py is a stand-in until the synth module exists; the formal M1 coverage test uses synth. Measured informal coverage of the nominal 95 % interval was about 91 % (60 trials, 3 modes).
- D-009: `gates.json` already listed D1 to D4 and may not be edited (rule 10), so the documentation criteria are tests named `criterion_D1`, `criterion_D3` and `criterion_D4` in `tests/test_criteria.py`; D2 was already in `tests/test_docs_examples.py`.
- D-010: the change threshold is relative (a fraction of the baseline frequency) and has no default, because the owner decides what counts as a change.
- D-011: change uses the baseline's window scatter for the new period and the baseline's posterior draws, so the false-alarm rate is computed from the model alone. The alarm probability default 0.95 is `DEFAULT`, not from a source.
- D-012: M1 states coverage fractions of 0.90 pooled and 0.80 per mode for a nominal 0.95 interval, from measured coverage 0.89 / 0.95 / 0.99; the shortfall comes from the acceleration-peak bias of about 0.1 %, which the window bootstrap does not include.
- D-013: M2 uses a 0.3 % threshold so the stated false-alarm rate is large enough (about 3 %) for the comparison to mean something; at 2 % it is near zero and any alarm rate would match. Tolerance is 3.5 binomial standard errors over 200 seeded trials.
- D-014: synth has no temperature dependence in this version; the temperature path of baseline and change is tested with hand-built estimates.
- D-015: `check_all` was added to `ingest` so in-memory records (synth) get the same warnings as files.
- D-016: criterion D4 checks the prefix and attribution rules only, as `gates.json` words it. The 72-character subject limit is a convention (one alpha.1 subject has 73) and history is not rewritten.
- D-017: v0.1.1 corrects the `identify` interval so nominal 0.95 holds (M1 now tests 0.95 within 3 binomial standard deviations). This supersedes D-008 and D-012, whose 0.90 and 0.80 floors reflected the old, miscalibrated interval. Changes: peaks refined on the velocity spectrum, interval widened by `sqrt(n/(n-1)) t/z`, 1000 resamples by default. Rejected: zero-padding the Welch grid (more peak noise, same bias). Fixed within three attempts, so the fallback of keeping the old thresholds was not used. `gates.json` and `scripts/gate.py` are untouched; the M1 test changed under the owner's authorisation for this unit.
