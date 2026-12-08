"""Simulated structure for tests and demonstrations.

A linear shear building with a few degrees of freedom, derived in
``docs/synth.md``. Everything produced here is tagged ``SYNTHETIC``. The mass,
stiffness and damping values are ``ILLUSTRATIVE``: they are not taken from any
building, paper or standard.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
from koinon_schema.provenance import Provenance
from scipy.linalg import eigh
from scipy.signal import cont2discrete, lfilter

from civic_monitor.ingest import AccelRecord

# ILLUSTRATIVE values: chosen so the first three frequencies are near 2, 5.6
# and 8.1 Hz. No source file backs them.
MASS_KG_ILLUSTRATIVE = 1.0e5
STIFFNESS_N_PER_M_ILLUSTRATIVE = 8.0e7
DAMPING_RATIO_ILLUSTRATIVE = 0.02
SENSOR_NOISE_FRACTION_ILLUSTRATIVE = 0.05


class SynthError(ValueError):
    """Raised for an impossible simulated structure."""


@dataclass(frozen=True)
class SynthStructure:
    """Shear building with one lumped mass and one stiffness per storey.

    Attributes
    ----------
    mass_kg : tuple of float
        Floor masses from the lowest storey up, in kilograms. ``ILLUSTRATIVE``.
    stiffness_n_per_m : tuple of float
        Storey stiffnesses from the ground up, in newtons per metre.
        ``ILLUSTRATIVE``.
    damping_ratio : float
        Modal damping ratio, dimensionless, the same for every mode.
        ``ILLUSTRATIVE``.
    """

    mass_kg: tuple[float, ...] = (MASS_KG_ILLUSTRATIVE,) * 3
    stiffness_n_per_m: tuple[float, ...] = (STIFFNESS_N_PER_M_ILLUSTRATIVE,) * 3
    damping_ratio: float = DAMPING_RATIO_ILLUSTRATIVE


def _matrices(structure: SynthStructure, shift: float) -> tuple[np.ndarray, np.ndarray]:
    """Mass and stiffness matrices with every storey stiffness scaled for ``shift``."""
    n = len(structure.mass_kg)
    if n < 1 or len(structure.stiffness_n_per_m) != n:
        raise SynthError("need one stiffness per mass, and at least one storey")
    if shift <= -1.0:
        raise SynthError("shift must be greater than -1")
    scale = (1.0 + shift) ** 2
    k = np.asarray(structure.stiffness_n_per_m, dtype=float) * scale
    stiff = np.zeros((n, n))
    for i in range(n):
        stiff[i, i] += k[i]
        if i + 1 < n:
            stiff[i, i] += k[i + 1]
            stiff[i, i + 1] -= k[i + 1]
            stiff[i + 1, i] -= k[i + 1]
    return np.diag(np.asarray(structure.mass_kg, dtype=float)), stiff


def true_frequencies_hz(structure: SynthStructure, shift: float = 0.0) -> np.ndarray:
    """Undamped natural frequencies of the simulated structure.

    Parameters
    ----------
    structure : SynthStructure
        The structure.
    shift : float
        Fractional change of every natural frequency, dimensionless. Storey
        stiffnesses are scaled by ``(1 + shift)**2``, which scales every
        frequency by exactly ``1 + shift``.

    Returns
    -------
    numpy.ndarray
        Frequencies in hertz, ascending. Exact for the model, so no
        uncertainty applies. Provenance: ``SYNTHETIC`` (inputs are
        ``ILLUSTRATIVE``).
    """
    mass, stiff = _matrices(structure, shift)
    w2 = eigh(stiff, mass, eigvals_only=True)
    return np.sqrt(w2) / (2.0 * np.pi)


def simulate(
    structure: SynthStructure,
    seed: int,
    duration_s: float = 900.0,
    fs: float = 50.0,
    shift: float = 0.0,
    sensor_noise_fraction: float = SENSOR_NOISE_FRACTION_ILLUSTRATIVE,
    sensor_id: str = "synth-1",
    start_s: float = 0.0,
) -> AccelRecord:
    """Simulate roof acceleration under random floor forces.

    Independent white-noise forces act on every floor. Each mode is a damped
    resonator discretised exactly (zero-order hold), so its pole sits at the
    true frequency. The roof acceleration is the mode-shape-weighted sum of the
    modal accelerations. Axis x carries the signal plus sensor noise; axes y
    and z carry sensor noise only.

    Parameters
    ----------
    structure : SynthStructure
        The structure.
    seed : int
        Seed of the random generator.
    duration_s, fs : float
        Record length in seconds and sample rate in hertz.
    shift : float
        Fractional change of every natural frequency (see
        :func:`true_frequencies_hz`).
    sensor_noise_fraction : float
        Standard deviation of white sensor noise as a fraction of the signal
        standard deviation, dimensionless. ``ILLUSTRATIVE``.
    sensor_id : str
        Sensor label.
    start_s : float
        Time of the first sample, in seconds.

    Returns
    -------
    AccelRecord
        Acceleration in arbitrary consistent units, no temperature column,
        tagged ``SYNTHETIC``. The randomness is fully set by ``seed``.
    """
    mass, stiff = _matrices(structure, shift)
    w2, phi = eigh(stiff, mass)
    omega = np.sqrt(w2)
    n_dof = omega.size
    n = int(round(duration_s * fs))
    dt = 1.0 / fs
    burn = int(round(30.0 * fs))
    rng = np.random.default_rng(seed)
    forces = rng.standard_normal((n + burn, n_dof))
    modal_force = forces @ phi
    zeta = structure.damping_ratio
    roof = np.zeros(n + burn)
    for j in range(n_dof):
        discrete: tuple = cont2discrete(  # type: ignore[assignment]
            ([1.0, 0.0, 0.0], [1.0, 2.0 * zeta * omega[j], omega[j] ** 2]), dt, method="zoh"
        )
        qdd = lfilter(np.ravel(discrete[0]), np.ravel(discrete[1]), modal_force[:, j])
        roof += phi[-1, j] * qdd
    roof = roof[burn:]
    sd = float(np.std(roof))
    noise = sensor_noise_fraction * sd * rng.standard_normal((n, 3))
    accel = noise.copy()
    accel[:, 0] += roof
    time_s = start_s + np.arange(n) * dt
    return AccelRecord(sensor_id, time_s, accel, fs, None, Provenance.SYNTHETIC)


def with_gap(record: AccelRecord, start_s: float, length_s: float) -> AccelRecord:
    """Copy of a record with samples removed, leaving a gap in time.

    Parameters
    ----------
    record : AccelRecord
        Source record; not modified.
    start_s, length_s : float
        Start and length of the removed span, in seconds from the first sample.

    Returns
    -------
    AccelRecord
        Same provenance as the input (``SYNTHETIC`` for this module's records).
        The data are not repaired afterwards; the gap is the point.
    """
    t0 = float(record.time_s[0])
    drop = (record.time_s >= t0 + start_s) & (record.time_s < t0 + start_s + length_s)
    keep = ~drop
    temp = None if record.temperature_c is None else record.temperature_c[keep]
    return replace(record, time_s=record.time_s[keep], accel=record.accel[keep], temperature_c=temp)


def with_clipping(record: AccelRecord, fraction_of_peak: float = 0.5) -> AccelRecord:
    """Copy of a record with the x axis saturated at a fraction of its peak.

    Parameters
    ----------
    record : AccelRecord
        Source record; not modified.
    fraction_of_peak : float
        Saturation level as a fraction of the largest absolute x value, in
        (0, 1).

    Returns
    -------
    AccelRecord
        Same provenance as the input. Samples beyond the level are set to it.
    """
    if not 0.0 < fraction_of_peak < 1.0:
        raise SynthError("fraction_of_peak must lie strictly between 0 and 1")
    accel = record.accel.copy()
    level = fraction_of_peak * float(np.max(np.abs(accel[:, 0])))
    accel[:, 0] = np.clip(accel[:, 0], -level, level)
    return replace(record, accel=accel)
