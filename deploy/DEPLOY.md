# Deploying LA28-Venues — Windows EC2 + Apache 2.4

Your environment: Apache 2.4 on `c:/Apache24`, served from `dev.itis-app.com`
(HTTPS), with FastAPI/Tomcat apps reverse-proxied (e.g. `/heatmap` → 127.0.0.1:7777).
This follows the same pattern.

## The key idea: two tiers

| Tier | Needs | Gives you |
|------|-------|-----------|
| **1. Static** (recommended first) | Apache only — **no Python** | The whole map: venues, **isochrones** (pre-built), zones/events, **drive/walk/bike/rideshare** routing, draw-a-route, floor plans, LAX indoor |
| **2. Transit service** (optional) | Python + r5py + **JDK 21** | The live **Transit** trip mode (door-to-door bus/rail itineraries) |

Everything except live transit is static files + client-side Mapbox calls, so
**Tier 1 alone is a fully working demo.** If the transit service isn't running,
the Transit button just shows "service offline" — nothing else breaks.

---

## Tier 1 — Static (Apache only)

1. **Copy the repo** to `D:/projects/la28-venues` (matches your `/mapbox`,
   `/filter-builder` convention).
   - Make sure **`data/processed/venues.geojson` and `isochrones.geojson` are
     present** (they're gitignored — copy them from the Mac, or commit them).
     The floor-plan PNGs in `web/assets/` come with the repo.

2. **Config:** copy the token template and set the prod transit URL:
   ```
   copy web\config.local.example.js web\config.local.js
   ```
   Edit `web/config.local.js`: set your `pk.*` token and keep
   `window.TRANSIT_API = "/la28-api/route";`

3. **Apache:** paste the blocks from [`deploy/la28.conf`](la28.conf) into
   `httpd.conf` (near your other Alias/ProxyPass entries), then
   `httpd -k restart`.

4. **Open:** `https://dev.itis-app.com/la28/web/index.html`

That's it for a working map. (HTTPS is already covered by your existing cert —
good, since Mapbox GL needs it.)

---

## Tier 2 — Transit routing service (optional)

Runs `uvicorn` (FastAPI + r5py/R5) on `127.0.0.1:8201`; Apache proxies
`/la28-api/` → it.

### ⚠️ Python 3.14 + Windows caveat
r5py pulls in `geopandas`/`shapely`/`jpype`, and **Windows wheels for Python
3.14 may not all exist yet** (3.14 is very new). If `pip install` fails to build:
- Create the venv with **Python 3.12 or 3.13** instead (just for this service), **or**
- Run the transit service on a Linux box / the Mac and point `TRANSIT_API` there, **or**
- Skip Tier 2 — transit degrades gracefully.

The isochrones do **not** need r5py on the server — they're pre-built; only the
*live* transit endpoint does.

### Steps
1. Install **JDK 21** (e.g. Temurin) and note the path, e.g.
   `C:\Program Files\Java\jdk-21`.
2. Create the venv + deps:
   ```
   cd D:\projects\la28-venues
   py -3.13 -m venv .venv          REM or py -3.14 if wheels are available
   .venv\Scripts\pip install -r requirements.txt
   ```
3. Make sure the R5 inputs are present (copy from the Mac — don't rebuild on
   Windows): `data/osm/socal.osm.pbf`, `data/gtfs/gtfs_bus.zip`,
   `data/gtfs/gtfs_rail.zip`.
4. Edit [`deploy/run-transit.bat`](run-transit.bat): set `JAVA_HOME` and the
   repo path. Test it:
   ```
   deploy\run-transit.bat
   curl http://127.0.0.1:8201/health      REM {"ready":true,...} after ~30s
   ```
5. **Run as a Windows service with [NSSM](https://nssm.cc/):**
   ```
   nssm install LA28Transit "D:\projects\la28-venues\deploy\run-transit.bat"
   nssm set LA28Transit AppDirectory "D:\projects\la28-venues"
   nssm start LA28Transit
   ```
   (NSSM keeps it running across reboots, like a systemd service.)

The Apache `ProxyPass /la28-api/` block (already in `deploy/la28.conf`) routes
the app's `/la28-api/route` calls to the service — same origin, no CORS.

---

## Updating later
- **Data/venues changed:** re-run the pipeline on the Mac, copy
  `data/processed/*.geojson` to the server. No Apache restart needed.
- **Transit feeds changed:** rebuild `socal.osm.pbf` / GTFS, copy over,
  `nssm restart LA28Transit`.

*(A Linux systemd unit is also included at `deploy/la28-transit.service` for
reference if you ever move it off Windows.)*
