"""Verify all installed Python packages use permissive licenses."""

from __future__ import annotations

import importlib.metadata as meta
import sys

ALLOWED_KEYWORDS = (
    "mit",
    "bsd",
    "apache",
    "isc",
    "psf",
    "python software foundation",
    "mpl-2.0",
    "mpl 2.0",
    "mozilla public license 2.0",
    "unlicense",
    "cc0",
    "0bsd",
    "zlib",
)
FORBIDDEN_KEYWORDS = ("gpl", "agpl", "lgpl")
LOCAL_PACKAGES = {"school-screen", "field-kit", "open-ledger", "civic-monitor"}


def _extract_license_text(dist: meta.Distribution) -> str:
    m = dist.metadata
    parts: list[str] = []
    for key in ("License-Expression", "License"):
        val = m.get(key)
        if val and val.strip() and val.strip().upper() != "UNKNOWN":
            parts.append(val.strip())
    for clf in m.get_all("Classifier") or []:
        if clf.startswith("License ::"):
            parts.append(clf)
    return " | ".join(parts)


def check_licenses() -> list[str]:
    """Return list of error strings for any disallowed or unknown package license."""
    errors: list[str] = []
    for dist in sorted(meta.distributions(), key=lambda d: (d.metadata.get("Name") or "").lower()):
        name = dist.metadata.get("Name") or "<unknown>"
        if name.startswith("koinon-") or name in LOCAL_PACKAGES:
            continue
        lic = _extract_license_text(dist)
        low = lic.lower()
        if any(bad in low for bad in FORBIDDEN_KEYWORDS):
            if not any(ok in low for ok in ("mit", "apache", "bsd", "isc", "mpl-2.0", "psf")):
                errors.append(f"{name}: forbidden license '{lic}'")
                continue
        if not lic:
            errors.append(f"{name}: missing license metadata")
            continue
        if not any(ok in low for ok in ALLOWED_KEYWORDS):
            errors.append(f"{name}: unapproved license '{lic}'")
    return errors


def main() -> int:
    errors = check_licenses()
    if errors:
        print("LICENSE GATE FAILED:")
        for err in errors:
            print(f"  - {err}")
        return 1
    print("License gate passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
