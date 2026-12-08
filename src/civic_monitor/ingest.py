"""Read accelerometer records from CSV and report data-quality problems.

Nothing is repaired. Gaps, clipping and sample-rate drift are reported as
named warnings and the samples are returned exactly as read.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from koinon_schema.provenance import Provenance

REQUIRED_COLUMNS = ("time", "x", "y", "z", "sensor_id", "sample_rate")
OPTIONAL_COLUMNS = ("temperature",)


class IngestError(ValueError):
    """Raised when a CSV file cannot be interpreted as accelerometer records."""


@dataclass(frozen=True)
class QualityWarning:
    """A named data-quality warning.

    Attributes
    ----------
    code : str
        Stable name, for example ``GAP``, ``CLIPPING`` or ``SAMPLE_RATE_DRIFT``.
    message : str
        Human-readable description.
    detail : dict
        Numbers behind the warning (seconds, counts, ratios), as plain floats.
    """

    code: str
    message: str
    detail: dict[str, float] = field(default_factory=dict)


@dataclass
class AccelRecord:
    """One sensor's accelerometer samples.

    Attributes
    ----------
    sensor_id : str
        Sensor label. Describes a device, never a person.
    time_s : numpy.ndarray
        Sample times in seconds, shape ``(n,)``, in file order.
    accel : numpy.ndarray
        Acceleration in the file's units, shape ``(n, 3)`` for x, y, z.
    nominal_rate_hz : float
        Sample rate stated in the file, in hertz.
    temperature_c : numpy.ndarray or None
        Temperature in degrees Celsius per sample, if the file has the column.
    provenance : Provenance
        Provenance tag of the samples. Tags propagate to every derived result.
    warnings : list of QualityWarning
        Data-quality warnings found by :func:`ingest`.
    """

    sensor_id: str
    time_s: np.ndarray
    accel: np.ndarray
    nominal_rate_hz: float
    temperature_c: np.ndarray | None = None
    provenance: Provenance = Provenance.MEASURED
    warnings: list[QualityWarning] = field(default_factory=list)

    @property
    def n_samples(self) -> int:
        """Number of samples in the record."""
        return int(self.time_s.shape[0])


def read_csv(path: str | Path, provenance: Provenance = Provenance.MEASURED) -> list[AccelRecord]:
    """Read accelerometer records from a CSV file, one record per sensor id.

    Parameters
    ----------
    path : str or Path
        CSV with columns ``time`` (s), ``x``, ``y``, ``z``, ``sensor_id``,
        ``sample_rate`` (Hz) and optionally ``temperature`` (degrees Celsius).
    provenance : Provenance
        Tag applied to the samples. Use ``SYNTHETIC`` for simulated files.

    Returns
    -------
    list of AccelRecord
        One record per distinct sensor id, rows kept in file order, tagged
        with ``provenance``. No uncertainty applies: samples are returned as read.

    Raises
    ------
    IngestError
        If a required column is missing or a value is not a finite number.
    """
    with Path(path).open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        header = [h.strip() for h in (reader.fieldnames or [])]
        missing = [c for c in REQUIRED_COLUMNS if c not in header]
        if missing:
            raise IngestError(f"missing required columns: {', '.join(missing)}")
        has_temp = "temperature" in header
        rows: dict[str, list[list[float]]] = {}
        rates: dict[str, float] = {}
        for line_no, row in enumerate(reader, start=2):
            sid = (row["sensor_id"] or "").strip()
            if not sid:
                raise IngestError(f"line {line_no}: empty sensor_id")
            try:
                values = [float(row[c]) for c in ("time", "x", "y", "z")]
                rate = float(row["sample_rate"])
                temp = float(row["temperature"]) if has_temp else 0.0
            except (TypeError, ValueError) as exc:
                raise IngestError(f"line {line_no}: not a number ({exc})") from exc
            if not all(np.isfinite(values + [rate, temp])) or rate <= 0.0:
                raise IngestError(f"line {line_no}: non-finite value or non-positive rate")
            rows.setdefault(sid, []).append([*values, temp])
            rates.setdefault(sid, rate)
    records: list[AccelRecord] = []
    for sid, data in rows.items():
        arr = np.asarray(data, dtype=float)
        records.append(
            AccelRecord(
                sensor_id=sid,
                time_s=arr[:, 0].copy(),
                accel=arr[:, 1:4].copy(),
                nominal_rate_hz=rates[sid],
                temperature_c=arr[:, 4].copy() if has_temp else None,
                provenance=provenance,
            )
        )
    return records


GAP_FACTOR_DEFAULT = 1.5  # DEFAULT: a step longer than 1.5 median steps counts as a gap


def check_gaps(record: AccelRecord, gap_factor: float = GAP_FACTOR_DEFAULT) -> list[QualityWarning]:
    """Find missing samples and out-of-order timestamps.

    Parameters
    ----------
    record : AccelRecord
        Record to inspect. It is not modified.
    gap_factor : float
        A time step larger than ``gap_factor`` times the median step is a gap.
        Provenance of the default: ``DEFAULT``.

    Returns
    -------
    list of QualityWarning
        One ``GAP`` warning per gap (detail: ``start_s``, ``duration_s``,
        ``missing_samples``) and one ``NON_MONOTONIC_TIME`` warning if time
        does not strictly increase. Counts and seconds are exact, so no
        uncertainty applies.
    """
    out: list[QualityWarning] = []
    if record.n_samples < 3:
        return out
    dt = np.diff(record.time_s)
    if np.any(dt <= 0.0):
        out.append(
            QualityWarning(
                "NON_MONOTONIC_TIME",
                f"sensor {record.sensor_id}: time does not strictly increase",
                {"n_bad_steps": float(np.sum(dt <= 0.0))},
            )
        )
        return out
    step = float(np.median(dt))
    for i in np.flatnonzero(dt > gap_factor * step):
        missing = float(np.round(dt[i] / step) - 1.0)
        out.append(
            QualityWarning(
                "GAP",
                f"sensor {record.sensor_id}: gap of {dt[i]:.4g} s after t={record.time_s[i]:.6g} s",
                {
                    "start_s": float(record.time_s[i]),
                    "duration_s": float(dt[i]),
                    "missing_samples": missing,
                },
            )
        )
    return out


CLIP_MIN_COUNT_DEFAULT = 3  # DEFAULT: this many samples stuck at the peak value counts as clipping


def check_clipping(
    record: AccelRecord,
    full_scale: float | None = None,
    min_count: int = CLIP_MIN_COUNT_DEFAULT,
) -> list[QualityWarning]:
    """Detect samples stuck at a saturation level.

    Parameters
    ----------
    record : AccelRecord
        Record to inspect. It is not modified.
    full_scale : float or None
        Sensor full-scale magnitude in the file's units, if known. If None, the
        largest absolute value on each axis is treated as the possible limit.
    min_count : int
        Samples at the limit needed to raise a warning. Provenance of the
        default: ``DEFAULT``.

    Returns
    -------
    list of QualityWarning
        One ``CLIPPING`` warning per affected axis (detail: ``axis`` as 0, 1 or
        2, ``n_samples``, ``fraction``, ``level``). Counts are exact, so no
        uncertainty applies. This is a heuristic: it can miss clipping that
        leaves no repeated peak value.
    """
    out: list[QualityWarning] = []
    for axis, name in enumerate("xyz"):
        mag = np.abs(record.accel[:, axis])
        if mag.size == 0:
            continue
        level = float(full_scale) if full_scale is not None else float(np.max(mag))
        if level <= 0.0:
            continue
        n_at = int(np.sum(mag >= level * (1.0 - 1e-9)))
        if n_at >= min_count:
            out.append(
                QualityWarning(
                    "CLIPPING",
                    f"sensor {record.sensor_id}: {n_at} samples on axis {name} "
                    f"at level {level:.6g}",
                    {
                        "axis": float(axis),
                        "n_samples": float(n_at),
                        "fraction": n_at / mag.size,
                        "level": level,
                    },
                )
            )
    return out


RATE_TOLERANCE_DEFAULT = 0.01  # DEFAULT: 1 % relative difference in sample rate is reported


def check_sample_rate(
    record: AccelRecord, tolerance: float = RATE_TOLERANCE_DEFAULT
) -> list[QualityWarning]:
    """Compare the stated sample rate with the rate the timestamps imply.

    Parameters
    ----------
    record : AccelRecord
        Record to inspect. It is not modified.
    tolerance : float
        Relative difference that triggers a warning. Provenance of the
        default: ``DEFAULT``.

    Returns
    -------
    list of QualityWarning
        ``SAMPLE_RATE_MISMATCH`` if the median step implies a rate different
        from the stated one, and ``SAMPLE_RATE_DRIFT`` if the first and second
        halves of the record imply different rates (detail: rates in hertz and
        the relative difference). The rates are medians of exact timestamps;
        no resampling uncertainty applies. Skipped when time is not increasing
        or the record has fewer than 8 samples.
    """
    out: list[QualityWarning] = []
    if record.n_samples < 8:
        return out
    dt = np.diff(record.time_s)
    if np.any(dt <= 0.0):
        return out
    est = 1.0 / float(np.median(dt))
    rel = abs(est - record.nominal_rate_hz) / record.nominal_rate_hz
    if rel > tolerance:
        out.append(
            QualityWarning(
                "SAMPLE_RATE_MISMATCH",
                f"sensor {record.sensor_id}: timestamps imply {est:.6g} Hz, "
                f"file states {record.nominal_rate_hz:.6g} Hz",
                {"estimated_hz": est, "nominal_hz": record.nominal_rate_hz, "relative": rel},
            )
        )
    half = dt.size // 2
    first = 1.0 / float(np.median(dt[:half]))
    second = 1.0 / float(np.median(dt[half:]))
    drift = abs(second - first) / first
    if drift > tolerance:
        out.append(
            QualityWarning(
                "SAMPLE_RATE_DRIFT",
                f"sensor {record.sensor_id}: rate changes from {first:.6g} Hz to {second:.6g} Hz",
                {"first_half_hz": first, "second_half_hz": second, "relative": drift},
            )
        )
    return out


def ingest(path: str | Path, provenance: Provenance = Provenance.MEASURED) -> list[AccelRecord]:
    """Read a CSV file and attach every data-quality warning to its record.

    Parameters
    ----------
    path : str or Path
        CSV file; see :func:`read_csv` for the columns.
    provenance : Provenance
        Tag applied to the samples.

    Returns
    -------
    list of AccelRecord
        Records exactly as read, each with ``warnings`` filled from
        :func:`check_gaps`, :func:`check_clipping` and :func:`check_sample_rate`.
        Nothing is repaired, dropped or resampled.
    """
    records = read_csv(path, provenance)
    for rec in records:
        rec.warnings = check_all(rec)
    return records


def check_all(record: AccelRecord) -> list[QualityWarning]:
    """Run every data-quality check on one in-memory record.

    Parameters
    ----------
    record : AccelRecord
        Record to inspect. It is not modified.

    Returns
    -------
    list of QualityWarning
        Gap, clipping and sample-rate warnings together, as :func:`ingest`
        attaches them. Counts and rates are exact, so no uncertainty applies.
    """
    return [*check_gaps(record), *check_clipping(record), *check_sample_rate(record)]
