# Gate report: civic-monitor v0.1.1

Command: `uv run python scripts/gate.py`. Result: 16 of 16 criteria and all 5 checks pass; 57 tests.

| ID | Status | Test |
|---|---|---|
| M1 | PASS | `test_criterion_M1_...`: 200 seeded trials, coverage of the true frequency by the reported 0.95 interval at least 0.904 per mode and 0.923 pooled (3 binomial standard deviations below 0.95). Measured on 1000 trials: 0.937, 0.948, 0.961 by mode, pooled 0.949 |
| M2 | PASS | `test_criterion_M2_...`: 200 seeded no-change trials, alarm rate within 3.5 standard errors of the stated false-alarm rate (threshold 0.3 %) |
| M3 | PASS | `test_criterion_M3_...`: 20 seeds, shifts 0 to 4 %, mean change probability non-decreasing |
| M4 | PASS | `test_criterion_M4_...`: `GAP` and `CLIPPING` named in the HTML |
| M5 | PASS | `test_criterion_M5_...`: assessment and every result `SYNTHETIC`, banner in report and example |
| M6 | PASS | `test_criterion_M6_...`: no verdict phrases in `src/` or the rendered report |
| D1 | PASS | every module has a `docs/` page |
| D2 | PASS | every `python example` block in `docs/` runs |
| D3 | PASS | `CHANGELOG.md` covers every tag; version matches latest tag |
| D4 | PASS | commit subjects have allowed prefixes; no attribution lines |

## What is synthetic, illustrative or stubbed

- All test data is `SYNTHETIC`. The simulated structure's masses (1e5 kg), stiffnesses (8e7 N/m), damping ratio (0.02) and sensor noise fraction (0.05) are `ILLUSTRATIVE`; no `sources/` file backs them.
- Tuning defaults (windows, thresholds, alarm probability 0.95, simulation counts) are `DEFAULT`.
- Nothing is stubbed. There is no methods adapter in this repo.
- The repo has not been validated on measured building data.

## What I am unsure about

- M1 coverage is measured on one synthetic structure (2 % damping, white excitation). In v0.1.0 coverage was 0.89, 0.95, 0.99 by mode and M1 stated 0.90 pooled and 0.80 per mode; v0.1.1 calibrated the interval (D-017). Mode 1 (0.937, standard error 0.008) remains slightly under 0.95.
- The false-alarm rate depends on the model: unchanged window scatter, independent windows, normal window frequencies. It matched on synthetic data; measured data may differ, and temperature effects are not simulated (D-014).
- `gates.json` already had D1 to D4, so those are tests (D-009). D4 does not enforce the 72-character subject limit; one alpha.1 subject has 73 characters (D-016).
- The M2 threshold was chosen so the stated false-alarm rate is about 3 %; at a larger threshold the criterion would pass trivially (D-013).
