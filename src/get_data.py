"""Download the Online Retail II dataset from UCI (no account needed).

The file is ~45 MB, so it is NOT committed to the repo. Run this once:
    python -m src.get_data
It downloads and extracts `data/online_retail_II.xlsx`, which the rest of the
pipeline reads.
"""
from __future__ import annotations

import io
import sys
import urllib.request
import zipfile
from pathlib import Path

URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"
DATA_DIR = Path(__file__).resolve().parents[1] / "data"
TARGET = DATA_DIR / "online_retail_II.xlsx"


def main() -> Path:
    DATA_DIR.mkdir(exist_ok=True)
    if TARGET.exists():
        print(f"Already present: {TARGET} ({TARGET.stat().st_size/1e6:.1f} MB)")
        return TARGET
    print(f"Downloading {URL} ...")
    with urllib.request.urlopen(URL) as resp:  # noqa: S310 (trusted UCI host)
        blob = resp.read()
    print(f"  got {len(blob)/1e6:.1f} MB, extracting ...")
    with zipfile.ZipFile(io.BytesIO(blob)) as zf:
        name = next(n for n in zf.namelist() if n.endswith(".xlsx"))
        with zf.open(name) as src, open(TARGET, "wb") as dst:
            dst.write(src.read())
    print(f"Saved {TARGET}")
    return TARGET


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # pragma: no cover
        print(f"Download failed: {exc}", file=sys.stderr)
        print("You can also download it manually from the Data section of the README.",
              file=sys.stderr)
        sys.exit(1)
