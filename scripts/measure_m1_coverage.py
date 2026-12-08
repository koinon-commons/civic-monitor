"""Measure the coverage of the `identify` interval on seeded synthetic records.

Usage: ``uv run python scripts/measure_m1_coverage.py [n_trials]`` (default 1000).
Trial ``i`` simulates seed ``1000 + i`` and bootstraps with seed ``i``, the same
seeds the M1 test uses for its first trials. Output is SYNTHETIC.
"""

from __future__ import annotations

import sys

import numpy as np

from civic_monitor.identify import identify
from civic_monitor.synth import SynthStructure, simulate, true_frequencies_hz


def main(n_trials: int) -> None:
    """Print per-mode and pooled coverage with binomial standard errors."""
    structure = SynthStructure()
    true_hz = true_frequencies_hz(structure)
    hits = np.zeros(true_hz.size)
    for i in range(n_trials):
        est = identify(simulate(structure, 1000 + i, 900.0), seed=i)
        for j, q in enumerate(est.frequencies):
            assert q.interval is not None
            hits[j] += q.interval[0] <= true_hz[j] <= q.interval[1]
    p = hits / n_trials
    se = np.sqrt(p * (1.0 - p) / n_trials)
    for j in range(p.size):
        print(f"mode {j + 1}: coverage {p[j]:.3f} (binomial se {se[j]:.3f})")
    pooled = hits.sum() / (p.size * n_trials)
    pooled_se = np.sqrt(pooled * (1.0 - pooled) / (p.size * n_trials))
    print(f"pooled: coverage {pooled:.3f} (binomial se {pooled_se:.3f}), {n_trials} trials")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 1000)
