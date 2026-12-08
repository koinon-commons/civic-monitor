"""Acceptance gate runner for civic-monitor."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _run(cmd: list[str]) -> tuple[bool, str]:
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    out = (proc.stdout + "\n" + proc.stderr).strip()
    return proc.returncode == 0, out


def main() -> int:
    gates = json.loads((ROOT / "gates.json").read_text(encoding="utf-8"))
    results: list[tuple[str, str, bool, str]] = []

    checks: list[tuple[str, list[str]]] = [
        ("ruff-check", [sys.executable, "-m", "ruff", "check", "."]),
        ("ruff-format", [sys.executable, "-m", "ruff", "format", "--check", "."]),
        ("pyright", [sys.executable, "-m", "pyright"]),
        ("pytest", [sys.executable, "-m", "pytest", "-q"]),
        ("license-gate", [sys.executable, "scripts/license_gate.py"]),
    ]
    for name, cmd in checks:
        ok, out = _run(cmd)
        results.append((name, "check", ok, out))

    for crit in gates["criteria"]:
        cid = crit["id"]
        ok, out = _run([sys.executable, "-m", "pytest", "-q", "-k", f"criterion_{cid}"])
        results.append((cid, crit["description"], ok, out))

    print(f"{'ID':<14} | {'STATUS':<6} | DESCRIPTION")
    print("-" * 78)
    all_ok = True
    for cid, desc, ok, out in results:
        status = "PASS" if ok else "FAIL"
        print(f"{cid:<14} | {status:<6} | {desc}")
        if not ok:
            all_ok = False
            print(f"  [detail] {out[:600]}")

    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
