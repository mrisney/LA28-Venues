"""
Local transit-routing microservice over the R5 network (LA Metro GTFS + SoCal
OSM). Mapbox Directions can't route transit; this fills that gap for the
trip-comparison UI, returning real bus/rail itineraries with time + geometry.

Run (loads the R5 network once at startup; needs JDK 21):

    JAVA_HOME=/opt/homebrew/opt/openjdk@21 \
      .venv/bin/uvicorn service.transit_router:app --port 8001

Then:  GET /route?from_lng=&from_lat=&to_lng=&to_lat=
  -> { minutes, distance_km, transfers, legs:[{mode,route,minutes}], geometry }

Interactive docs at http://localhost:8001/docs
"""

import csv
import datetime
import io
import os
import zipfile
from contextlib import asynccontextmanager
from pathlib import Path

# R5 needs JDK 21. Honor an existing JAVA_HOME (set it on Windows/Linux);
# fall back to the Homebrew path only on a Mac where it exists.
_BREW_JDK = "/opt/homebrew/opt/openjdk@21"
if "JAVA_HOME" not in os.environ and os.path.isdir(_BREW_JDK):
    os.environ["JAVA_HOME"] = _BREW_JDK

import geopandas as gpd
import pandas as pd
import shapely.geometry as sg
from shapely.ops import unary_union
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

ROOT = Path(__file__).resolve().parents[1]
OSM = ROOT / "data" / "osm" / "socal.osm.pbf"
GTFS = [ROOT / "data" / "gtfs" / "gtfs_bus.zip", ROOT / "data" / "gtfs" / "gtfs_rail.zip"]
TRANSIT = {"BUS", "RAIL", "TRAM", "SUBWAY", "FERRY", "CABLE_CAR", "GONDOLA", "FUNICULAR"}

STATE = {}


def pick_departure() -> datetime.datetime:
    """A weekday 09:00 inside the bus feed's service window."""
    with zipfile.ZipFile(GTFS[0]) as z, z.open("calendar.txt") as f:
        rows = list(csv.DictReader(io.TextIOWrapper(f, "utf-8")))
    r = next((x for x in rows if x.get("wednesday") == "1"), rows[0])
    start = datetime.datetime.strptime(r["start_date"], "%Y%m%d").date()
    d = start + datetime.timedelta(days=(2 - start.weekday()) % 7)
    return datetime.datetime(d.year, d.month, d.day, 9, 0)


@asynccontextmanager
async def lifespan(app: FastAPI):
    from r5py import TransportNetwork
    print("Loading R5 network (OSM + GTFS)…")
    STATE["net"] = TransportNetwork(str(OSM), [str(g) for g in GTFS])
    STATE["departure"] = pick_departure()
    print(f"Ready. Departure pinned to {STATE['departure']}")
    yield
    STATE.clear()


app = FastAPI(title="LA28 Transit Router", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


def mode_name(m) -> str:
    return str(m).rsplit(".", 1)[-1]


@app.get("/health")
def health():
    return {"ready": "net" in STATE, "departure": str(STATE.get("departure"))}


@app.get("/route")
def route(from_lng: float, from_lat: float, to_lng: float, to_lat: float):
    from r5py import DetailedItineraries, TransportMode

    o = gpd.GeoDataFrame({"id": ["O"]}, geometry=gpd.points_from_xy([from_lng], [from_lat]), crs="EPSG:4326")
    d = gpd.GeoDataFrame({"id": ["D"]}, geometry=gpd.points_from_xy([to_lng], [to_lat]), crs="EPSG:4326")

    di = DetailedItineraries(
        STATE["net"], origins=o, destinations=d,
        transport_modes=[TransportMode.TRANSIT, TransportMode.WALK],
        departure=STATE["departure"], snap_to_network=True,
    ).reset_index()
    if di.empty:
        return {"error": "no route found"}
    di = di.to_crs(4326)

    # Score each option; prefer ones using transit, then lowest total time.
    options = []
    for opt, grp in di.groupby("option"):
        total = (grp["travel_time"].sum() + grp["wait_time"].sum()).total_seconds()
        modes = [mode_name(m) for m in grp["transport_mode"]]
        options.append((any(m in TRANSIT for m in modes), -total, opt, grp))
    options.sort(reverse=True)  # transit-first, then shortest
    _, neg_total, _, grp = options[0]

    legs = []
    for _, r in grp.iterrows():
        m = mode_name(r["transport_mode"])
        legs.append({
            "mode": m,
            "route": str(r["route_id"]).split("-")[0] if pd.notna(r.get("route_id")) else None,
            "minutes": round(pd.Timedelta(r["travel_time"]).total_seconds() / 60, 1),
        })
    n_transit = sum(1 for l in legs if l["mode"] in TRANSIT)
    geom = unary_union([g for g in grp.geometry if g is not None and not g.is_empty])

    return {
        "minutes": round(-neg_total / 60),
        "distance_km": round(grp["distance"].sum() / 1000, 1),
        "transfers": max(0, n_transit - 1),
        "legs": legs,
        "geometry": sg.mapping(geom),
    }
