# LA28 Venues — an interactive map of the 2028 Olympic Games

An interactive Mapbox map of every venue for the **Los Angeles 2028 Olympic &
Paralympic Games** (July 14–30, 2028) — with multimodal travel-time isochrones,
door-to-door trip planning, draw-your-own routing, and georeferenced venue floor
plans. Built as a data-engineering + geospatial-frontend demo.

## 🔗 Live demos

| | URL |
|---|---|
| **Main map** | **https://dev.itis-app.com/la28/web/index.html** |
| **Indoor capability test (LAX)** | **https://dev.itis-app.com/la28/web/indoor-test.html** |

> The venue plan reflects the **official LA28 Olympic Games Map (as of May 13,
> 2026)**, which itself notes "all names and venues subject to change."

---

## What to try

**On the main map:**

- **Zones tab** — click any zone (DTLA, Long Beach, Carson…) to fly in, dim the
  rest, and pop **leader-line cards** showing each venue's events.
- **Events tab** — browse all sports with ◀ ▶, or wildcard-filter (`*ball`,
  `cycling`); jumps the map to each venue.
- **Search** — type a sport *or* venue. It even resolves sponsor names
  (`SoFi` → "2028 Stadium", `crypto` → "DTLA Arena").
- **Trip planner** — click a venue, type a **From address** (with live
  type-ahead), and compare **Transit · Walk · Bike · Drive · Rideshare** with
  real ETAs and the drawn route. Try `476 W California Blvd, Pasadena` → Rose Bowl.
- **Isochrones** — with no address, the bar shows **how far you can get from a
  venue** in 15/30/45/60 min, per mode.
- **Draw a route** (top center) — click waypoints; the path **snaps to streets**
  and reports distance + time; drag pins to adjust.
- **Floor plans** — click **LA Convention Center** or a **Long Beach** venue,
  then **▸ Floor plan**, to overlay the building's official plan with the
  Olympic sports mapped to it.

**On the indoor test page:** a head-to-head of Mapbox's native `IndoorControl`.
It starts at **LAX** (the only LA-area building Mapbox has indoor-mapped — floors
1–6, terminals, gates) and lets you switch to venues, which return *no* indoor
data. (More on why, below.)

---

## The venues, in brief

**43 venues** total: **35** across Greater LA + Orange County (shown on the main
map) and **8** national (Oklahoma City softball/canoe-slalom + six soccer-prelim
cities), shown in the inset. No new permanent venues are being built — LA28
reuses existing stadiums, arenas, and convention centers, with temporary builds
on beaches and in parks.

---

## Data: sources & attribution

Everything here is built from **public, official, or open data**. Full credit:

| Layer | Source | Attribution / License |
|-------|--------|-----------------------|
| **Venues** (names, zones, sports) | Official **LA28 Olympic Games Map** PDF (May 13 2026), cross-checked against [Wikipedia](https://en.wikipedia.org/wiki/Venues_of_the_2028_Summer_Olympics_and_Paralympics) and [la28.org](https://la28.org/en/games-plan/venues.html) | © **LA28** — names/venues subject to change |
| **Zone color palette** | Extracted from the official PDF's own label colors | Derived from © LA28 |
| **Transit network** | **LA Metro (LACMTA)** GTFS — [bus](https://gitlab.com/LACMTA/gtfs_bus) + [rail](https://gitlab.com/LACMTA/gtfs_rail) feeds | © **LA Metro / LACMTA** |
| **Street network** | **OpenStreetMap** via [Geofabrik](https://download.geofabrik.de/north-america/us/california.html) California extract | © **OpenStreetMap contributors**, [ODbL](https://opendatacommons.org/licenses/odbl/) |
| **Basemap, routing, geocoding, indoor** | **Mapbox** (GL JS, Standard/Light styles, Directions, Geocoding v6, `indoor-v3` tileset) | © **Mapbox** © **OpenStreetMap** |
| **Building footprints / extents** | OSM via **Overpass** & **Nominatim** | © **OpenStreetMap contributors** |
| **Floor plans** | Published exhibitor plans — [LA Convention Center](https://www.laconventioncenter.com/plan/spaces/interactive-floor-plans) · [Long Beach Convention & Entertainment Center](https://www.longbeachcc.com/facilities/floor-plans-seating-charts/) | © respective venues — used for demonstration |
| **LAX indoor** | Mapbox `mapbox.indoor-v3` (Apple/Mapbox indoor) | © Mapbox / © Apple |

---

## How the data was prepared

The interesting part — turning messy public sources into a clean, queryable map.

### 1. Venues → a structured dataset (DuckDB)
The official map PDF was transcribed into a CSV keyed to LA28's **de-sponsored
official names** (e.g. *2028 Stadium*, *DTLA Arena*) with a parallel
`common_name`, the **official zone taxonomy**, and `games`/`competition` flags.
**DuckDB** (spatial extension) ingests it, builds point geometries, and exports
`venues.geojson`.

### 2. Exact brand colors from the PDF (PyMuPDF)
Rather than eyeball the zone colors, each zone's label text in the PDF was read
with **PyMuPDF** and its color sampled — yielding the precise LA28 hex values
(DTLA `#FF008F`, Long Beach `#FAC800`, …). Saved to `docs/la28-brand-palette.md`.

### 3. Multimodal isochrones (r5py + Conveyal R5)
One **R5 routing network** is built from the **SoCal OSM extract + LA Metro
GTFS** (bus + rail). With that single network, **r5py** computes travel-time
isochrones for **transit / walk / bike / car** — so all modes come from one
engine. Pipeline highlights:
- Clip California OSM to a venue bounding box with **osmium** (1.3 GB → 384 MB).
- **Sanitize the GTFS** (R5 rejects empty tables — the rail feed shipped an empty
  `calendar_dates.txt`).
- For each venue × mode × cutoff (15/30/45/60 min), **r5py** produces contour
  lines, which **Shapely** polygonizes into filled reachability bands.
- Result: **558 polygons** (35 venues × 4 modes × 4 cutoffs), ~2.8 MB GeoJSON.

### 4. Live transit routing (FastAPI + r5py)
Mapbox can't route transit, so a small **FastAPI** service wraps r5py's
`DetailedItineraries` over the same R5 network, returning real **bus/rail
itineraries** (legs, transfers, geometry). The map calls it for the *Transit*
trip mode; Walk/Bike/Drive use **Mapbox Directions** (Drive with live traffic),
and **Rideshare** is transparently estimated from the drive route.

### 5. Georeferenced floor plans (in-browser aligner)
The convention centers publish PDF floor plans (the one venue type with
obtainable interiors). Each is rendered to PNG with PyMuPDF and overlaid as a
**Mapbox image source**; because published plans aren't geo-referenced, the app
includes a small **alignment tool** (opacity / nudge / rotate / scale) to fit the
plan to the building live — pragmatic georeferencing without a GIS round-trip.

### 6. "Can we use native indoor?" — answered with evidence
Instead of guessing, the Mapbox Standard style was inspected to find its indoor
source (`mapbox.indoor-v3`), then probed with the **Tilequery API** and raw
**vector-tile** fetches. Finding: **every Olympic venue returns no indoor data**;
the only indoor coverage in the area is **LAX airport** (decoded to confirm:
terminals, 6 floors, 333 floorplan features). Hence the raster-overlay approach —
and the `indoor-test.html` page documents the native capability honestly.

---

## Architecture

```
Browser ──┬─ /la28/web/...     → Apache (static app)
          ├─ /la28/data/...    → Apache (venues + isochrones GeoJSON, floor-plan PNGs)
          ├─ /la28-api/route   → Apache → uvicorn:8201 (R5 transit itineraries)
          └─ api.mapbox.com    → Mapbox directly (basemap, directions, geocoding, tiles)
```

The map is **vanilla Mapbox GL JS** (no framework). The static app + pre-built
data need **no server-side runtime** — only the optional live-transit endpoint
runs Python. Served behind **Apache 2.4** on a Windows EC2 host.

## Tech stack

- **Data prep:** Python · DuckDB (spatial) · GeoPandas · Shapely · PyMuPDF ·
  r5py (Conveyal R5 / Java 21) · osmium
- **Service:** FastAPI · uvicorn
- **Frontend:** Mapbox GL JS · HTML/CSS/JS (zero framework)
- **Serving:** Apache 2.4 (Windows EC2), static + reverse proxy

## Repository layout

```
data/raw/venues.csv         # transcribed from the official LA28 map
pipeline/                   # 01 venues→GeoJSON · 02 OSM clip · 02b GTFS clean · 03 isochrones
service/transit_router.py   # FastAPI + r5py live transit routing
web/                        # the app (index.html), indoor-test.html, assets/ (floor plans)
deploy/                     # Apache snippet, Windows service launcher, DEPLOY.md
docs/la28-brand-palette.md  # exact LA28 zone hex values
```

## Run it

```bash
# local (macOS): static server + transit service together
./run.sh        # → http://localhost:8000/web/index.html

# data pipeline (one-time; needs JDK 21 for isochrones)
python pipeline/01_load_venues.py
# … OSM/GTFS download + clip + clean, then:
python pipeline/03_isochrones.py
```

**Deployment** (Apache 2.4, incl. the live Windows EC2 setup): see
**[deploy/DEPLOY.md](deploy/DEPLOY.md)**.

---

## Disclaimer

This is an independent demonstration project, not affiliated with or endorsed by
LA28, the IOC, LA Metro, Mapbox, or the venues. Venue data reflects the official
plan as of **May 2026 and is subject to change**. All trademarks and data belong
to their respective owners; floor plans are reproduced for non-commercial
demonstration. Map data © Mapbox © OpenStreetMap contributors.
