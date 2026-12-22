# Architecture

`civic-monitor` is six small modules. Each takes plain typed objects in and returns plain typed objects out; nothing keeps hidden state, and every random step takes a seed that is stored in the result.

## Modules and the types between them

| Module | Takes | Returns | Role |
|---|---|---|---|
| `ingest` | CSV path | `list[AccelRecord]` | read samples, attach `QualityWarning`s, repair nothing |
| `identify` | `AccelRecord`, seed | `ModalEstimate` | natural frequencies with intervals; per-window peaks |
| `baseline` | `ModalEstimate`, seed | `Baseline` | reference distribution per mode, posterior draws |
| `change` | `Baseline`, `ModalEstimate`, threshold, seed | `ChangeResult` | shift posterior, change probability, alarm, false-alarm rate |
| `report` | `PeriodReport` list | HTML file, `Assessment` | trend page and the shared machine-readable record |
| `synth` | `SynthStructure`, seed | `AccelRecord` | simulated test data and deliberate damage |

`Quantity`, `Assessment` and `Provenance` come from the shared `koinon-schema` package. A `Quantity` is a value with a unit, a provenance tag, an optional standard deviation, samples and an interval. Results that are exact counts carry a zero-width interval rather than no interval, so there are no bare numbers.

## Design rules that shape the code

- **Nothing is repaired.** Gaps, clipping and rate problems are named and reported. Windows with gaps are skipped, not filled.
- **Uncertainty everywhere.** Frequencies have bootstrap intervals, the baseline has posterior draws, probabilities have Monte Carlo intervals, and the false-alarm rate is stated next to every probability.
- **Provenance propagates.** A `SYNTHETIC` record gives `SYNTHETIC` frequencies, a `SYNTHETIC` baseline and a report with a banner.
- **No verdicts.** Wording that says a building is safe or unsafe is excluded from `src/` and from the rendered report, and a test checks it.
- **Seeded.** The same seed gives the same result on the same platform; the seed is stored in the result.

## Where each decision is explained

See [Design choices](design.md) for why the bootstrap resamples windows, why the velocity spectrum is used for peak refinement, why the threshold has no default, and similar choices. The equations are in [Theory](theory.md) and [Methods](METHODS.md).
