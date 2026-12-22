"""Generate the calibration, sensitivity and data-quality figures.

Every figure comes from real runs of civic_monitor on SYNTHETIC records
(simulated shear building, ILLUSTRATIVE constants). Also writes
``docs/_static/data/figure_numbers.json`` with the numbers quoted in the docs.
Needs matplotlib, which is not a project dependency:

    uv run --with matplotlib python scripts/figures/make_figures_extra.py
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from civic_monitor.baseline import build_baseline
from civic_monitor.change import detect_change
from civic_monitor.identify import identify
from civic_monitor.ingest import check_all
from civic_monitor.synth import (
    SynthStructure,
    simulate,
    true_frequencies_hz,
    with_clipping,
    with_gap,
)

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "_static" / "img"
DATA = ROOT / "docs" / "_static" / "data"
OUT.mkdir(parents=True, exist_ok=True)
DATA.mkdir(parents=True, exist_ok=True)

BLUE, ORANGE, GREEN, RED, GREY = "#0072B2", "#E69F00", "#009E73", "#D55E00", "#666666"
TAG = "SYNTHETIC data (illustrative shear building)"
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
ST = SynthStructure()
TRUE = true_frequencies_hz(ST)
NUMBERS: dict[str, object] = {}


def tag(fig) -> None:
    fig.text(0.99, 0.01, TAG, ha="right", va="bottom", fontsize=7, color=GREY)


def fig_coverage(n_trials: int = 60) -> None:
    """Interval coverage and the effect of the finite-window widening, per mode."""
    hits = np.zeros(3)
    widths = [[], [], []]
    for s in range(n_trials):
        est = identify(simulate(ST, seed=1000 + s, duration_s=900.0), seed=s)
        for j, q in enumerate(est.frequencies):
            lo, hi = q.interval
            hits[j] += lo <= TRUE[j] <= hi
            widths[j].append(hi - lo)
    cov = hits / n_trials
    se = np.sqrt(cov * (1 - cov) / n_trials)
    NUMBERS["coverage"] = {
        "n_trials": n_trials,
        "coverage": [round(float(c), 3) for c in cov],
        "binomial_se": [round(float(e), 3) for e in se],
        "median_width_hz": [round(float(np.median(w)), 4) for w in widths],
    }
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    x = np.arange(3)
    ax.errorbar(
        x,
        cov,
        yerr=1.96 * se,
        fmt="o",
        color=BLUE,
        capsize=4,
        label="observed coverage (+/- 1.96 SE)",
    )
    ax.axhline(0.95, color=RED, ls="--", label="nominal 0.95")
    ax.set_xticks(x, [f"mode {j + 1}\n{TRUE[j]:.2f} Hz" for j in range(3)])
    ax.set_ylim(0.7, 1.02)
    ax.set_ylabel("fraction of 95 % intervals containing the true frequency")
    ax.set_title(f"Interval coverage over {n_trials} seeded records (900 s each)")
    ax.legend(loc="lower right", fontsize=8)
    tag(fig)
    fig.tight_layout()
    fig.savefig(OUT / "coverage.png", dpi=140)
    plt.close(fig)


def fig_width_vs_duration() -> None:
    """Interval width of mode 1 against record length, with the number of windows."""
    durations = [420.0, 600.0, 900.0, 1500.0, 2400.0]
    rows = []
    for d in durations:
        w = []
        for s in range(12):
            est = identify(simulate(ST, seed=2000 + s, duration_s=d), seed=s, n_modes=1)
            lo, hi = est.frequencies[0].interval
            w.append(hi - lo)
        rows.append(
            (
                d,
                int(d // 60),
                float(np.median(w)),
                float(np.percentile(w, 10)),
                float(np.percentile(w, 90)),
            )
        )
    NUMBERS["width_vs_duration"] = [
        {"duration_s": r[0], "windows": r[1], "median_width_hz": round(r[2], 4)} for r in rows
    ]
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    d = np.array([r[0] for r in rows]) / 60
    ax.plot(d, [r[2] for r in rows], "o-", color=BLUE, label="median over 12 records")
    ax.fill_between(
        d,
        [r[3] for r in rows],
        [r[4] for r in rows],
        color=BLUE,
        alpha=0.2,
        label="10th to 90th percentile",
    )
    ax.set_xlabel("record length (minutes, one 60 s window per minute)")
    ax.set_ylabel("width of the 95 % interval, mode 1 (Hz)")
    ax.set_title("More windows, narrower interval")
    ax.legend(fontsize=8)
    tag(fig)
    fig.tight_layout()
    fig.savefig(OUT / "interval_vs_duration.png", dpi=140)
    plt.close(fig)


def fig_probability_vs_shift(n_seeds: int = 12) -> None:
    """Change probability and alarm fraction against the applied shift, 2 % threshold."""
    shifts = np.array([0.0, -0.005, -0.01, -0.015, -0.02, -0.025, -0.03, -0.04, -0.05])
    base = build_baseline(identify(simulate(ST, seed=1, duration_s=900.0), seed=1), seed=1)
    mean_p, lo_p, hi_p, alarm = [], [], [], []
    for sh in shifts:
        ps, al = [], []
        for s in range(n_seeds):
            est = identify(
                simulate(ST, seed=3000 + s, duration_s=600.0, shift=float(sh)), seed=s, n_modes=3
            )
            res = detect_change(base, est, threshold=0.02, seed=s)
            ps.append(res.modes[0].probability.value)
            al.append(res.modes[0].alarm)
        mean_p.append(np.mean(ps))
        lo_p.append(np.min(ps))
        hi_p.append(np.max(ps))
        alarm.append(np.mean(al))
    NUMBERS["probability_vs_shift"] = {
        "threshold": 0.02,
        "n_seeds": n_seeds,
        "shift": [float(s) for s in shifts],
        "mean_probability": [round(float(p), 3) for p in mean_p],
        "alarm_fraction": [round(float(a), 3) for a in alarm],
    }
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    x = -100 * shifts
    ax.fill_between(x, lo_p, hi_p, color=BLUE, alpha=0.2, label="min to max over seeds")
    ax.plot(x, mean_p, "o-", color=BLUE, label="mean change probability")
    ax.plot(x, alarm, "s--", color=ORANGE, label="fraction of seeds with an alarm")
    ax.axvline(2.0, color=GREY, ls=":", label="threshold (2 %)")
    ax.axhline(0.95, color=RED, ls="--", lw=0.8, label="alarm probability 0.95")
    ax.set_xlabel("applied frequency drop (%)")
    ax.set_ylabel("mode 1, probability |shift| > 2 %")
    ax.set_title(f"Change probability against the true shift ({n_seeds} seeds per point)")
    ax.legend(fontsize=7, loc="center right")
    tag(fig)
    fig.tight_layout()
    fig.savefig(OUT / "probability_vs_shift.png", dpi=140)
    plt.close(fig)


def fig_threshold_sensitivity() -> None:
    """Change probability for one fixed period as the owner's threshold varies."""
    base = build_baseline(identify(simulate(ST, seed=1, duration_s=900.0), seed=1), seed=1)
    est = identify(simulate(ST, seed=11, duration_s=600.0, shift=-0.03), seed=11)
    thetas = np.linspace(0.002, 0.06, 15)
    rows = [
        detect_change(base, est, threshold=float(t), seed=5, n_sim=400).modes[0] for t in thetas
    ]
    NUMBERS["threshold_sensitivity"] = {
        "applied_shift": -0.03,
        "threshold": [round(float(t), 4) for t in thetas],
        "probability": [round(m.probability.value, 3) for m in rows],
        "false_alarm_rate": [round(m.false_alarm_rate.value, 3) for m in rows],
    }
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    ax.plot(
        100 * thetas,
        [m.probability.value for m in rows],
        "o-",
        color=BLUE,
        label="change probability",
    )
    ax.plot(
        100 * thetas,
        [m.false_alarm_rate.value for m in rows],
        "s-",
        color=ORANGE,
        label="stated false-alarm rate",
    )
    ax.axvline(3.0, color=GREY, ls=":", label="applied drop (3 %)")
    ax.set_xlabel("owner's threshold (% of baseline frequency)")
    ax.set_ylabel("probability")
    ax.set_title("One period, many thresholds (mode 1, applied drop 3 %)")
    ax.legend(fontsize=8)
    tag(fig)
    fig.tight_layout()
    fig.savefig(OUT / "threshold_sensitivity.png", dpi=140)
    plt.close(fig)


def fig_quality() -> None:
    """A clean record, a record with a gap and a record with clipping, with the warnings found."""
    clean = simulate(ST, seed=4, duration_s=300.0)
    gap = with_gap(clean, start_s=120.0, length_s=15.0)
    clip = with_clipping(clean, fraction_of_peak=0.5)
    cases = [("clean", clean), ("15 s gap at t = 120 s", gap), ("clipped at 50 % of peak", clip)]
    NUMBERS["quality"] = {name: sorted({w.code for w in check_all(rec)}) for name, rec in cases}
    fig, axes = plt.subplots(3, 1, figsize=(7.2, 5.4), sharex=True)
    for ax, (name, rec) in zip(axes, cases, strict=True):
        ax.plot(rec.time_s, rec.accel[:, 0], lw=0.5, color=BLUE)
        codes = ", ".join(sorted({w.code for w in check_all(rec)})) or "none"
        ax.set_title(f"{name}: warnings {codes}", fontsize=9, loc="left")
        ax.set_ylabel("accel. (x axis)")
    axes[-1].set_xlabel("time (s)")
    tag(fig)
    fig.tight_layout()
    fig.savefig(OUT / "quality_warnings.png", dpi=140)
    plt.close(fig)


def main() -> None:
    t0 = time.time()
    fig_quality()
    fig_threshold_sensitivity()
    fig_width_vs_duration()
    fig_probability_vs_shift()
    fig_coverage()
    (DATA / "figure_numbers.json").write_text(json.dumps(NUMBERS, indent=2), encoding="utf-8")
    print(json.dumps(NUMBERS, indent=2))
    print(f"done in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
