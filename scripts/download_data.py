"""Download and extract the UCI Online Retail II dataset."""

from __future__ import annotations

import zipfile
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
ZIP_PATH = ROOT / "data" / "online_retail_II.zip"
URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    if (RAW_DIR / "online_retail_II.xlsx").exists():
        print(f"Already exists: {RAW_DIR / 'online_retail_II.xlsx'}")
        return

    print(f"Downloading {URL} ...")
    with requests.get(URL, stream=True, timeout=120) as response:
        response.raise_for_status()
        with ZIP_PATH.open("wb") as handle:
            for chunk in response.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    handle.write(chunk)
    print(f"Saved {ZIP_PATH} ({ZIP_PATH.stat().st_size / 1024 / 1024:.1f} MB)")

    print(f"Extracting to {RAW_DIR} ...")
    with zipfile.ZipFile(ZIP_PATH) as archive:
        archive.extractall(RAW_DIR)

    xlsx = RAW_DIR / "online_retail_II.xlsx"
    if not xlsx.exists():
        raise SystemExit(f"Extraction finished, but {xlsx} is missing")
    print(f"Ready: {xlsx}")


if __name__ == "__main__":
    main()
