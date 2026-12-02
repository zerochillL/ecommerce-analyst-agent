"""Ensure data/retail.duckdb exists (used by cloud demos)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "retail.duckdb"


def ensure_database() -> None:
    if DB.exists():
        return
    subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "download_data.py")],
        cwd=ROOT,
        check=True,
    )
    subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "build_db.py")],
        cwd=ROOT,
        check=True,
    )


if __name__ == "__main__":
    ensure_database()
    print(f"ready: {DB}")
