"""Shared test helper: ambient vibration from resonators driven by white noise.

All data built here is SYNTHETIC. This helper exists only so ``identify`` and
``baseline`` can be tested before the ``synth`` module is written.
"""

import numpy as np
from koinon_schema.provenance import Provenance
from scipy.signal import lfilter

from civic_monitor.ingest import AccelRecord


def make_ambient(
    freqs_hz,
    seed,
    duration_s=900.0,
    fs=100.0,
    zeta=0.02,
    noise=0.05,
    temperature_c=None,
    sensor_id="syn-1",
):
    rng = np.random.default_rng(seed)
    n = int(duration_s * fs)
    t = np.arange(n) / fs
    x = np.zeros(n)
    for k, f in enumerate(freqs_hz):
        wn = 2 * np.pi * f
        wd = wn * np.sqrt(1 - zeta**2)
        h = 2 * zeta * wn**2 * np.exp(-zeta * wn * t[:2000]) * np.sin(wd * t[:2000]) / wd
        x += (1.0 / (1.0 + 0.3 * k)) * np.asarray(lfilter(h, [1.0], rng.standard_normal(n)))
    x += noise * np.std(x) * rng.standard_normal(n)
    accel = np.column_stack([x, 0.3 * np.roll(x, 3), np.zeros(n)])
    temp = None
    if temperature_c is not None:
        temp = np.broadcast_to(np.asarray(temperature_c, dtype=float), (n,)).copy()
    return AccelRecord(sensor_id, t, accel, fs, temp, Provenance.SYNTHETIC)
