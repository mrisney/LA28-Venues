"""
Load the seed venue CSV into DuckDB, build point geometries with the spatial
extension, and export a GeoJSON FeatureCollection for the map / tiling steps.

Usage:
    python pipeline/01_load_venues.py

Outputs:
    data/processed/venues.geojson   (one Point feature per venue)
    la28.duckdb                     (persistent DB with a `venues` table)
"""

from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
RAW_CSV = ROOT / "data" / "raw" / "venues.csv"
OUT_DIR = ROOT / "data" / "processed"
OUT_GEOJSON = OUT_DIR / "venues.geojson"
DB_PATH = ROOT / "la28.duckdb"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    con = duckdb.connect(str(DB_PATH))
    con.install_extension("spatial")
    con.load_extension("spatial")

    # Reload cleanly each run so the seed CSV stays the source of truth.
    con.execute("DROP TABLE IF EXISTS venues;")
    con.execute(
        f"""
        CREATE TABLE venues AS
        SELECT
            row_number() OVER () AS id,
            official_name,
            common_name,
            sports,
            zone,
            city,
            region,
            venue_type,
            games,
            competition,
            lat,
            lng,
            ST_Point(lng, lat) AS geom
        FROM read_csv_auto('{RAW_CSV.as_posix()}', header = true);
        """
    )

    n = con.execute("SELECT count(*) FROM venues;").fetchone()[0]
    print(f"Loaded {n} venues into {DB_PATH.name}")

    by_region = con.execute(
        "SELECT region, count(*) AS n FROM venues GROUP BY region ORDER BY n DESC;"
    ).fetchall()
    print("By region:", ", ".join(f"{r}={c}" for r, c in by_region))

    # Export GeoJSON. GDAL (via the spatial extension) writes properties from
    # every non-geometry column it sees, so drop the raw lat/lng duplicates.
    con.execute(
        f"""
        COPY (
            SELECT official_name, common_name, sports, zone, city,
                   region, venue_type, games, competition, geom
            FROM venues
        )
        TO '{OUT_GEOJSON.as_posix()}'
        WITH (FORMAT GDAL, DRIVER 'GeoJSON', SRS 'EPSG:4326');
        """
    )
    print(f"Wrote {OUT_GEOJSON.relative_to(ROOT)}")

    con.close()


if __name__ == "__main__":
    main()
