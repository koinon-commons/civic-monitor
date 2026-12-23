# Contributing

Project home: https://github.com/koinon-commons

- Licence: Apache-2.0. Dependencies must be MIT, BSD, Apache-2.0, ISC, PSF or MPL-2.0.
- Every quantity carries a provenance tag (`MEASURED`, `ASSUMED`, `DEFAULT`, `SYNTHETIC`, `ILLUSTRATIVE`).
- Every result carries uncertainty. No bare numbers for risks, ranks, frequencies or probabilities.
- No safety verdicts anywhere. These tools help prioritise inspection by an engineer.
- No personal data in any schema.
- Constants come from files in `sources/`, or are tagged `ILLUSTRATIVE` or `DEFAULT` and stated where they are used.
- Run `uv run python scripts/gate.py` before proposing a change.
- Commit subjects start with `feat:`, `fix:`, `test:`, `docs:`, `refactor:`, `chore:` or `wip:`.
- Tutorial notebooks in `docs/tutorials/` hold their real outputs; refresh them with `uv run --with nbclient --with nbformat --with ipykernel python scripts/docs/run_notebooks.py` after a change that alters a printed number.
- Figures come from `scripts/figures/`; do not hand-edit images or add data that did not come from a run.
