# API reference

Generated from the docstrings. Every public function states units and provenance in its docstring.

## Public names at a glance

| Module | Public names |
|---|---|
| `civic_monitor.ingest` | `AccelRecord`, `QualityWarning`, `IngestError`, `read_csv`, `ingest`, `check_all`, `check_gaps`, `check_clipping`, `check_sample_rate` |
| `civic_monitor.identify` | `ModalEstimate`, `IdentifyError`, `identify`, `interval_widening` |
| `civic_monitor.baseline` | `Baseline`, `ModeBaseline`, `BaselineError`, `build_baseline` |
| `civic_monitor.change` | `ChangeResult`, `ModeChange`, `ChangeError`, `detect_change` |
| `civic_monitor.report` | `PeriodReport`, `assessment_for_period`, `render_html`, `write_report`, `BANNER_TEXT`, `DISCLAIMER_TEXT` |
| `civic_monitor.synth` | `SynthStructure`, `SynthError`, `simulate`, `true_frequencies_hz`, `with_gap`, `with_clipping` |

Every error class derives from `ValueError`.

## ingest

::: civic_monitor.ingest

## identify

::: civic_monitor.identify

## baseline

::: civic_monitor.baseline

## change

::: civic_monitor.change

## report

::: civic_monitor.report

## synth

::: civic_monitor.synth
