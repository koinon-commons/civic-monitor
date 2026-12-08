# Decisions

- D-001: pyproject version `0.1.0a1` (PEP 440 form of tag `v0.1.0-alpha.1`), so the version tracks the latest tag.
- D-002: ruff docstring rules use the numpy convention; tests and scripts are exempt.
- D-003: identify resamples whole windows (bootstrap), not samples, because samples within a window are strongly correlated.
- D-004: identify sums the three axis spectra, so a mode visible on any axis is found; it does not report mode shapes.
- D-005: identify uses the sample rate implied by timestamps, not the stated rate, because the time axis is what the data actually record; a mismatch is reported by ingest.
- D-006: baseline uses a flat prior on coefficients and Jeffreys prior on the variance, to avoid inventing prior constants not backed by a source file.
- D-007: baseline scatter is the window-to-window scatter, which includes spectral estimation noise; change must compare period means using scatter divided by the square root of the number of windows.
- D-008: the test generator in tests/conftest.py is a stand-in until the synth module exists; the formal M1 coverage test uses synth. Measured informal coverage of the nominal 95 % interval was about 91 % (60 trials, 3 modes).
