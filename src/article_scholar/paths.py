from __future__ import annotations

from pathlib import Path


def repo_root(start: Path | None = None) -> Path:
    """Locate project root (directory containing schemas/)."""

    cur = start or Path(__file__).resolve().parent
    for p in [cur] + list(cur.parents):
        if (p / "schemas" / "report.v1.json").exists():
            return p
    raise FileNotFoundError("schemas/report.v1.json not found; install from repo checkout.")
