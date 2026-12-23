"""Cut two short excerpts of real accelerometer data for Tutorial 5.

Source: Chiachio-Ruano, J. et al., "Long-term ambient vibration data of a real cultural heritage
building, Hospital Real of Granada (Spain)", Zenodo, doi:10.5281/zenodo.17358241, licence CC-BY-4.0.
The record is an 8.6 GB zip of gzipped JSON lines, so this script reads only the first hour of the
first day through HTTP range requests, never the whole archive.

Excerpts (sensor 6 of 6, 200 Hz, acceleration in g):
  baseline: first 9 minutes of 2025-01-27 (from 00:00:00 UTC)
  later:    9 minutes starting one hour after that
Each is low-pass filtered and decimated by 4 to 50 Hz (scipy FIR, zero phase) to keep the files
small, and written in the civic-monitor CSV format: the single axis in x, zeros in y and z.

    uv run python scripts/docs/fetch_real_data.py
"""

from __future__ import annotations

import io
import json
import urllib.request
import zipfile
import zlib
from pathlib import Path

import numpy as np
from scipy.signal import decimate

URL = "https://zenodo.org/api/records/17358241/files/data_20250127-20250202.zip/content"
MEMBER = "data_20250127-20250202/2025-01-27.jsonl.gz"
OUT = Path(__file__).resolve().parents[2] / "docs" / "tutorials" / "data"
RATE = 200
SENSOR = 6
N_SEG = 9 * 60 * RATE
START_LATER = 60 * 60 * RATE


class _RangeFile(io.RawIOBase):
    """A read-only seekable view of a remote file using HTTP range requests."""

    def __init__(self, url: str) -> None:
        self.url, self.pos = url, 0
        request = urllib.request.Request(url, headers={"Range": "bytes=0-0"})
        with urllib.request.urlopen(request) as response:  # noqa: S310 - fixed https URL
            self.size = int(response.headers["Content-Range"].split("/")[1])
            response.read()

    def seekable(self) -> bool:
        return True

    def readable(self) -> bool:
        return True

    def tell(self) -> int:
        return self.pos

    def seek(self, offset: int, whence: int = 0) -> int:
        self.pos = {0: offset, 1: self.pos + offset, 2: self.size + offset}[whence]
        return self.pos

    def readinto(self, buffer) -> int:  # type: ignore[no-untyped-def]
        n = min(len(buffer), self.size - self.pos)
        if n <= 0:
            return 0
        request = urllib.request.Request(
            self.url, headers={"Range": f"bytes={self.pos}-{self.pos + n - 1}"}
        )
        with urllib.request.urlopen(request) as response:  # noqa: S310
            data = response.read()
        buffer[: len(data)] = data
        self.pos += len(data)
        return len(data)


def _read_samples() -> tuple[np.ndarray, np.ndarray]:
    times: list[float] = []
    values: list[float] = []
    archive = zipfile.ZipFile(io.BufferedReader(_RangeFile(URL), buffer_size=1 << 22))
    decoder = zlib.decompressobj(31)
    tail = b""
    index = 0
    stop = START_LATER + N_SEG
    with archive.open(MEMBER) as handle:
        while index < stop:
            raw = handle.read(1 << 20)
            if not raw:
                break
            parts = (tail + decoder.decompress(raw)).split(b"\n")
            tail = parts.pop()
            for line in parts:
                if index < N_SEG or START_LATER <= index < stop:
                    row = json.loads(line)
                    times.append(row["timestamp"])
                    values.append(
                        next(
                            s["acceleration"]
                            for s in row["sensor_data"]
                            if int(s["sensor_id"]) == SENSOR
                        )
                    )
                index += 1
                if index >= stop:
                    break
    return np.asarray(times), np.asarray(values)


def _write(path: Path, x: np.ndarray) -> None:
    lines = ["time,x,y,z,sensor_id,sample_rate"]
    lines += [f"{i / (RATE / 4):.2f},{v:.6e},0,0,{SENSOR},{RATE // 4}" for i, v in enumerate(x)]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    """Download the excerpts and write the two CSV files."""
    t, v = _read_samples()
    assert t.size == 2 * N_SEG and np.max(np.diff(t[:N_SEG])) < 0.0051
    OUT.mkdir(parents=True, exist_ok=True)
    for name, sl in (
        ("granada_baseline.csv", slice(0, N_SEG)),
        ("granada_later.csv", slice(N_SEG, None)),
    ):
        _write(OUT / name, decimate(v[sl], 4, ftype="fir", zero_phase=True))
        print(name, "starts at unix time", t[sl][0])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
