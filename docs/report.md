# report

**Purpose.** Produce a static HTML trend page and one `Assessment` record per monitoring period.

**Inputs.** For each period a `PeriodReport`: a label, the period's `ModalEstimate`, its `ChangeResult` and its data-quality warnings (from `ingest`, or `check_all` for an in-memory record).

**Outputs.**

- `render_html` and `write_report`: one self-contained HTML file with an inline SVG of change probability per period and mode, the alarm level, a table per period, and every data-quality warning listed by its code (`GAP`, `CLIPPING`, `SAMPLE_RATE_MISMATCH`, `SAMPLE_RATE_DRIFT`, `NON_MONOTONIC_TIME`). The page has no scripts and loads nothing from the network.
- `assessment_for_period`: a `koinon_schema` `Assessment` with `frequency_hz_<j>`, `shift_rel_<j>`, `change_probability_<j>`, `false_alarm_rate_<j>` and `quality_warning_count`. `overall_provenance` is the least direct tag, so `SYNTHETIC` inputs give a `SYNTHETIC` record.

**Banner rule.** If the provenance is `SYNTHETIC` or `ILLUSTRATIVE` the page begins with a banner saying the numbers do not describe any real building. The page also states that a change probability is a prompt for an engineer to inspect, not a verdict.

**Uncertainty.** Every result in the record carries samples or an interval; the page prints the intervals of frequencies and of change probabilities. What each interval represents is stated in the `identify` and `change` pages.

**Example.** Run by the test suite.

```python example
from civic_monitor.baseline import build_baseline
from civic_monitor.change import detect_change
from civic_monitor.identify import identify
from civic_monitor.ingest import check_all
from civic_monitor.report import BANNER_TEXT, PeriodReport, assessment_for_period, render_html
from civic_monitor.synth import SynthStructure, simulate, with_gap

structure = SynthStructure()
baseline = build_baseline(identify(simulate(structure, 1, 900.0), seed=1), seed=1)
record = with_gap(simulate(structure, 2, 600.0), start_s=100.0, length_s=2.0)
estimate = identify(record, seed=2)
change = detect_change(baseline, estimate, 0.02, 3)
period = PeriodReport("week 1", estimate, change, check_all(record))
page = render_html("demo-building", [period])
assert BANNER_TEXT in page and "<code>GAP</code>" in page
assessment = assessment_for_period("demo-building", period, seed=3)
assert assessment.overall_provenance.value == "SYNTHETIC"
```
