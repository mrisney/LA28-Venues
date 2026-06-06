# LA28 Zone Palette (official)

Exact hex values extracted from the zone-label colors in
[`LA28OlympicGamesMap.pdf`](../LA28OlympicGamesMap.pdf) (official LA28 Olympic
Games Map, May 13 2026) via PyMuPDF text-span colors. These are the source of
truth for venue zone colors in the map and for any future Mapbox Studio style.

## Zones

| Zone | Hex |
|------|-----|
| DTLA | `#FF008F` |
| Exposition Park | `#009FD7` |
| Inglewood | `#00DA00` |
| Pasadena | `#EF031C` |
| Universal City | `#ED66C1` |
| Valley | `#FF2A00` |
| Arcadia | `#71004C` |
| Pomona | `#892FB8` |
| Riviera | `#FF9C88` |
| Whittier Narrows | `#33A120` |
| City of Industry | `#226C16` |
| Venice | `#004D67` |
| Carson | `#00DFBF` |
| Long Beach | `#FAC800` |
| Port of Los Angeles | `#803736` |
| Anaheim | `#1D6F5F` |
| Trestles Beach | `#401B59` |
| OKC | `#751511` |
| Soccer prelim cities (NY, Columbus, St. Louis, Nashville, San José, San Diego) | `#FF6B00` |

## Map chrome

| Element | Hex |
|---------|-----|
| County labels (LOS ANGELES COUNTY / ORANGE COUNTY) | `#CECECE` |
| Airport markers | `#00A791` |
| Title text | `#000000` |

## Re-extract

```bash
.venv/bin/python - <<'PY'
import fitz
doc = fitz.open("LA28OlympicGamesMap.pdf")
for b in doc[0].get_text("dict")["blocks"]:
    for l in b.get("lines", []):
        for s in l.get("spans", []):
            if s["text"].strip():
                print("#{:06X}".format(s["color"] & 0xFFFFFF), s["text"].strip())
PY
```
