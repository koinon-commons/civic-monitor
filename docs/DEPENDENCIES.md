# Dependencies

| Package | Licence | Why |
|---|---|---|
| numpy | BSD-3-Clause | array maths |
| scipy | BSD-3-Clause | spectral estimation (Welch) and distributions |
| pydantic | MIT | typed records |
| koinon-schema | Apache-2.0 | shared `Assessment`, `Quantity`, provenance (local editable path) |
| pytest, ruff, pyright | MIT / MIT / MIT | dev only |
- `packaging` (dev only): parses tag and project versions in the D3 test. Apache-2.0 or BSD-2-Clause.
- `mkdocs-material` (CI only, MIT): builds the docs site in `.github/workflows/docs.yml` with `uv run --no-project --with`; not a project dependency.
