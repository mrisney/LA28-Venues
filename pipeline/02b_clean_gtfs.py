"""
Sanitize GTFS feeds for R5: drop any *.txt table that is empty (header-only),
which R5 rejects with EmptyTableError. Rewrites the zips in place.

Usage:
    python pipeline/02b_clean_gtfs.py
"""

import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FEEDS = [ROOT / "data" / "gtfs" / "gtfs_bus.zip", ROOT / "data" / "gtfs" / "gtfs_rail.zip"]


def nonblank_lines(data: bytes) -> int:
    return sum(1 for ln in data.splitlines() if ln.strip())


def clean(zip_path: Path) -> None:
    with zipfile.ZipFile(zip_path) as z:
        members = {name: z.read(name) for name in z.namelist()}

    dropped = []
    kept = {}
    for name, data in members.items():
        if name.endswith(".txt") and nonblank_lines(data) <= 1:
            dropped.append(name)
        else:
            kept[name] = data

    tmp = zip_path.with_suffix(".clean.zip")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in kept.items():
            z.writestr(name, data)
    tmp.replace(zip_path)
    print(f"{zip_path.name}: dropped empty tables {dropped or '(none)'}")


if __name__ == "__main__":
    for f in FEEDS:
        clean(f)
