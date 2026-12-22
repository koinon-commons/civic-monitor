"""Static HTML trend page and one ``Assessment`` record per period.

The page is a single self-contained file: no scripts, no fonts, no network.
It shows every data-quality warning by name, a banner whenever any input is
``SYNTHETIC`` or ``ILLUSTRATIVE``, and never a verdict on a building.
"""

from __future__ import annotations

import html
from dataclasses import dataclass, field
from pathlib import Path

from koinon_schema.models import Assessment, Quantity
from koinon_schema.provenance import Provenance, combine, requires_banner

from civic_monitor import __version__
from civic_monitor.change import ChangeResult
from civic_monitor.identify import ModalEstimate
from civic_monitor.ingest import QualityWarning

BANNER_TEXT = (
    "SYNTHETIC OR ILLUSTRATIVE DATA: these numbers come from simulated or placeholder inputs. "
    "They do not describe any real building."
)
DISCLAIMER_TEXT = (
    "A change probability is a prompt for an engineer to inspect the building. "
    "It is not a verdict and says nothing about whether the building may be used."
)
_COLOURS = ("#1b6ca8", "#b5541a", "#2d7d46", "#7a3c9c", "#555555")


@dataclass
class PeriodReport:
    """Everything the report needs about one monitoring period.

    Attributes
    ----------
    label : str
        Human label of the period, for example ``"2026-W14"``.
    estimate : ModalEstimate
        Frequencies identified in this period.
    change : ChangeResult
        Change probabilities against the baseline.
    warnings : list of QualityWarning
        Data-quality warnings of the period's records, from ``ingest``.
    """

    label: str
    estimate: ModalEstimate
    change: ChangeResult
    warnings: list[QualityWarning] = field(default_factory=list)


def _exact_count(n: int, prov: Provenance, note: str) -> Quantity:
    """Return an exact count as a ``Quantity`` with a zero-width interval."""
    return Quantity(
        value=float(n),
        unit="count",
        provenance=prov,
        std_dev=0.0,
        interval=(float(n), float(n)),
        source_note=note,
    )


def assessment_for_period(building_id: str, period: PeriodReport, seed: int) -> Assessment:
    """Build the ``Assessment`` record for one period.

    Parameters
    ----------
    building_id : str
        Identifier of the building (a code, never a person).
    period : PeriodReport
        The period's estimate, change result and warnings.
    seed : int
        Seed recorded in the assessment (the change seed is already stored in
        the result; this is the owner's run seed).

    Returns
    -------
    Assessment
        Results per mode: ``frequency_hz_<j>``, ``shift_rel_<j>``,
        ``change_probability_<j>``, ``false_alarm_rate_<j>``, plus
        ``quality_warning_count``. Every result has samples or an interval.
        ``overall_provenance`` is the least direct tag among inputs and
        results, so ``SYNTHETIC`` inputs give a ``SYNTHETIC`` record.
    """
    prov = combine([period.estimate.provenance, period.change.provenance])
    results: dict[str, Quantity] = {}
    for j, q in enumerate(period.estimate.frequencies):
        results[f"frequency_hz_{j}"] = q
    for mc in period.change.modes:
        j = mc.mode_index
        results[f"shift_rel_{j}"] = mc.shift_rel
        results[f"change_probability_{j}"] = mc.probability
        results[f"false_alarm_rate_{j}"] = mc.false_alarm_rate
    results["quality_warning_count"] = _exact_count(
        len(period.warnings), prov, ", ".join(sorted({w.code for w in period.warnings})) or "none"
    )
    return Assessment(
        building_id=building_id,
        method_name="civic_monitor.change",
        method_version=__version__,
        inputs={"accelerometer_record": period.estimate.provenance, "baseline": prov},
        results=results,
        seed=seed,
    )


def _trend_svg(periods: list[PeriodReport]) -> str:
    """Return an inline SVG of change probability per period with the alarm level."""
    w, h, pad = 520, 220, 36
    n = len(periods)
    n_modes = max((len(p.change.modes) for p in periods), default=0)
    x = [pad + (w - 2 * pad) * (i / max(n - 1, 1)) for i in range(n)]

    def y(p: float) -> float:
        """Return the vertical pixel of probability ``p``."""
        return h - pad - (h - 2 * pad) * p

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" role="img" '
        'aria-label="Change probability per period, one line per mode">',
        f'<rect x="{pad}" y="{pad}" width="{w - 2 * pad}" height="{h - 2 * pad}" '
        'fill="none" stroke="#999"/>',
    ]
    if periods:
        alarm = periods[0].change.alarm_probability
        parts.append(
            f'<line x1="{pad}" x2="{w - pad}" y1="{y(alarm):.1f}" y2="{y(alarm):.1f}" '
            'stroke="#c00" stroke-dasharray="4 3"/>'
        )
        parts.append(
            f'<text x="{w - pad}" y="{y(alarm) - 3:.1f}" font-size="10" text-anchor="end" '
            f'fill="#c00">alarm level {alarm:g}</text>'
        )
    for j in range(n_modes):
        pts = " ".join(
            f"{x[i]:.1f},{y(p.change.modes[j].probability.value):.1f}"
            for i, p in enumerate(periods)
            if j < len(p.change.modes)
        )
        colour = _COLOURS[j % len(_COLOURS)]
        parts.append(f'<polyline points="{pts}" fill="none" stroke="{colour}" stroke-width="2"/>')
        parts.append(
            f'<text x="{pad + 4}" y="{pad + 12 + 12 * j}" font-size="10" '
            f'fill="{colour}">mode {j + 1}</text>'
        )
    parts.append(
        f'<text x="{pad}" y="{h - 8}" font-size="10">period 1 to {n} (left to right)</text>'
    )
    parts.append(f'<text x="4" y="{pad + 4}" font-size="10">1</text>')
    parts.append(f'<text x="4" y="{h - pad}" font-size="10">0</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def _fmt_interval(q: Quantity, digits: int = 4) -> str:
    """Format a quantity's interval as ``lo to hi``, or ``n/a`` if it has none."""
    if q.interval is None:
        return "n/a"
    return f"{q.interval[0]:.{digits}g} to {q.interval[1]:.{digits}g}"


def render_html(building_id: str, periods: list[PeriodReport]) -> str:
    """Render the trend page as one self-contained HTML string.

    Parameters
    ----------
    building_id : str
        Identifier shown in the title (a code, never a person).
    periods : list of PeriodReport
        Periods in time order.

    Returns
    -------
    str
        HTML. A banner is included whenever any period's provenance is
        ``SYNTHETIC`` or ``ILLUSTRATIVE``. Every data-quality warning is listed
        by its code. Probabilities are shown with their Monte Carlo interval;
        the alarm column and the false-alarm rate are shown beside them.
    """
    prov = combine([p.change.provenance for p in periods]) if periods else Provenance.MEASURED
    esc = html.escape
    out = [
        "<!DOCTYPE html>",
        '<html lang="en"><head><meta charset="utf-8">',
        f"<title>Vibration change report: {esc(building_id)}</title>",
        "<style>body{font-family:sans-serif;max-width:60em;margin:1em auto;padding:0 1em}"
        "table{border-collapse:collapse}td,th{border:1px solid #bbb;padding:2px 6px;"
        "text-align:right}.banner{background:#fff3cd;border:2px solid #b8860b;padding:.6em;"
        "font-weight:bold}.warn{background:#fde8e8;border:1px solid #c00;padding:.4em;"
        "margin:.3em 0}</style></head><body>",
        f"<h1>Vibration change report: {esc(building_id)}</h1>",
    ]
    if requires_banner(prov):
        out.append(f'<p class="banner" role="alert">{esc(BANNER_TEXT)}</p>')
    out.append(f"<p>Provenance of this report: <strong>{esc(prov.value)}</strong>.</p>")
    out.append(f"<p>{esc(DISCLAIMER_TEXT)}</p>")
    out.append("<h2>Trend of change probability</h2>")
    out.append(_trend_svg(periods))
    out.append("<h2>Periods</h2>")
    for p in periods:
        out.append(f"<h3>{esc(p.label)}</h3>")
        out.append(
            f"<p>{p.change.n_windows_new} valid windows; threshold "
            f"{p.change.threshold:g} (relative); alarm when probability exceeds "
            f"{p.change.alarm_probability:g}; seed {p.change.seed}.</p>"
        )
        if p.warnings:
            out.append("<p><strong>Data-quality warnings:</strong></p>")
            for w in p.warnings:
                out.append(f'<div class="warn"><code>{esc(w.code)}</code>: {esc(w.message)}</div>')
        else:
            out.append("<p>Data-quality warnings: none raised.</p>")
        out.append(
            "<table><tr><th>mode</th><th>frequency (Hz)</th><th>interval (Hz)</th>"
            "<th>change probability</th><th>interval</th><th>false-alarm rate</th>"
            "<th>alarm</th></tr>"
        )
        for mc in p.change.modes:
            f = p.estimate.frequencies[mc.mode_index]
            out.append(
                f"<tr><td>{mc.mode_index + 1}</td><td>{f.value:.4f}</td>"
                f"<td>{esc(_fmt_interval(f))}</td><td>{mc.probability.value:.3f}</td>"
                f"<td>{esc(_fmt_interval(mc.probability, 3))}</td>"
                f"<td>{mc.false_alarm_rate.value:.3f}</td>"
                f"<td>{'yes' if mc.alarm else 'no'}</td></tr>"
            )
        out.append("</table>")
        for note in p.change.notes:
            out.append(f"<p><em>{esc(note)}</em></p>")
    out.append(f"<p><small>civic-monitor {esc(__version__)}. No scripts, no network.</small></p>")
    out.append("</body></html>")
    return "\n".join(out)


def write_report(path: str | Path, building_id: str, periods: list[PeriodReport]) -> Path:
    """Write the trend page to a file.

    Parameters
    ----------
    path : str or Path
        Output file; parent folders are created.
    building_id : str
        Identifier shown in the title.
    periods : list of PeriodReport
        Periods in time order.

    Returns
    -------
    Path
        The file written (UTF-8 HTML). Provenance banner rules as in
        :func:`render_html`.
    """
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(render_html(building_id, periods), encoding="utf-8")
    return target
