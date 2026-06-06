"""
Compute multimodal travel-time isochrones for each LA28 venue with r5py (R5).

One R5 network (SoCal OSM + LA Metro GTFS) drives every mode, so the same
pipeline produces transit / walk / bike / car isochrones — toggleable on the map.

Usage:
    # smoke test: 1 venue, transit only
    JAVA_HOME=/opt/homebrew/opt/openjdk@21 python pipeline/03_isochrones.py --limit 1 --modes transit
    # full run, all modes
    JAVA_HOME=/opt/homebrew/opt/openjdk@21 python pipeline/03_isochrones.py

Output:
    data/processed/isochrones.geojson  (one polygon per venue × mode × cutoff)
"""

import argparse
import csv
import datetime
import io
import os
import zipfile
from pathlib import Path

# R5 needs JDK 21 — honor an existing JAVA_HOME; else use the Homebrew path on Mac.
_BREW_JDK = "/opt/homebrew/opt/openjdk@21"
if "JAVA_HOME" not in os.environ and os.path.isdir(_BREW_JDK):
    os.environ["JAVA_HOME"] = _BREW_JDK

import geopandas as gpd
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OSM = ROOT / "data" / "osm" / "socal.osm.pbf"
GTFS = [ROOT / "data" / "gtfs" / "gtfs_bus.zip", ROOT / "data" / "gtfs" / "gtfs_rail.zip"]
VENUES_CSV = ROOT / "data" / "raw" / "venues.csv"
OUT = ROOT / "data" / "processed" / "isochrones.geojson"

CUTOFFS = [datetime.timedelta(minutes=m) for m in (15, 30, 45, 60)]


def mode_set():
    from r5py import TransportMode
    return {
        "transit": [TransportMode.TRANSIT, TransportMode.WALK],
        "walk": [TransportMode.WALK],
        "bike": [TransportMode.BICYCLE],
        "car": [TransportMode.CAR],
    }


def pick_departure() -> datetime.datetime:
    """Pick a weekday 09:00 that's inside the bus feed's service window."""
    try:
        with zipfile.ZipFile(GTFS[0]) as z, z.open("calendar.txt") as f:
            rows = list(csv.DictReader(io.TextIOWrapper(f, "utf-8")))
        weekday_rows = [r for r in rows if r.get("wednesday") == "1"]
        row = weekday_rows[0] if weekday_rows else rows[0]
        start = datetime.datetime.strptime(row["start_date"], "%Y%m%d").date()
        # first Wednesday on/after start
        d = start + datetime.timedelta(days=(2 - start.weekday()) % 7)
        return datetime.datetime(d.year, d.month, d.day, 9, 0)
    except Exception as e:
        print(f"  (calendar parse failed: {e}; defaulting departure)")
        return datetime.datetime(2026, 7, 19, 9, 0)


def load_origins(limit=None):
    df = pd.read_csv(VENUES_CSV)
    df = df[df.region.isin(["Greater LA", "Orange County"])].reset_index(drop=True)
    if limit:
        df = df.iloc[:limit]
    gdf = gpd.GeoDataFrame(
        {"id": df.official_name},
        geometry=gpd.points_from_xy(df.lng, df.lat),
        crs="EPSG:4326",
    )
    return gdf


def fill(line_geom):
    """Polygonize a single cutoff's contour line(s) into a filled area."""
    from shapely.ops import polygonize, unary_union
    parts = list(line_geom.geoms) if line_geom.geom_type == "MultiLineString" else [line_geom]
    return unary_union(list(polygonize(parts)))


def venue_isochrones(net, Isochrones, origin, modes, MODES, departure):
    """One venue → filled polygons for each mode × cutoff. r5py unions multiple
    origins, so we must call it per venue to keep results attributed."""
    import geopandas as gpd
    o = gpd.GeoDataFrame({"id": [origin.id]}, geometry=[origin.geometry], crs="EPSG:4326")
    rows = []
    for m in modes:
        iso = Isochrones(net, origins=o, isochrones=CUTOFFS, departure=departure,
                         transport_modes=MODES[m], point_grid_resolution=150)
        for _, r in iso.iterrows():
            poly = fill(r.geometry)
            if poly.is_empty:
                continue
            rows.append({"venue": origin.id, "mode": m,
                         "minutes": int(pd.Timedelta(r.travel_time).total_seconds() // 60),
                         "geometry": poly})
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=None, help="only first N venues (smoke test)")
    ap.add_argument("--modes", nargs="+", default=None, help="subset of: transit walk bike car")
    args = ap.parse_args()

    for p in (OSM, *GTFS):
        if not Path(p).exists():
            raise SystemExit(f"Missing input: {p} (run download/clip steps first)")

    from r5py import TransportNetwork, Isochrones

    MODES = mode_set()
    modes = args.modes or list(MODES)
    departure = pick_departure()
    print(f"Departure: {departure}  | modes: {modes}")

    origins = load_origins(args.limit)
    print(f"Origins: {len(origins)} venues")

    print("Building R5 network (OSM + GTFS)…")
    net = TransportNetwork(str(OSM), [str(g) for g in GTFS])

    rows = []
    for i, origin in enumerate(origins.itertuples(index=False), 1):
        rows += venue_isochrones(net, Isochrones, origin, modes, MODES, departure)
        print(f"  [{i}/{len(origins)}] {origin.id}: {len(rows)} polygons so far")

    out = gpd.GeoDataFrame(rows, crs="EPSG:4326")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    if OUT.exists():
        OUT.unlink()
    out.to_file(OUT, driver="GeoJSON")
    print(f"Wrote {OUT.relative_to(ROOT)} — {len(out)} features "
          f"({out['mode'].nunique()} modes, {out['venue'].nunique()} venues)")


if __name__ == "__main__":
    main()
