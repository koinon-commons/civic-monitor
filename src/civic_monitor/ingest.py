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
