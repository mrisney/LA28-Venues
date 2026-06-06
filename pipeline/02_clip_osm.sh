#!/usr/bin/env bash
# Clip the California OSM extract down to a bounding box that covers every
# SoCal LA28 venue (incl. Anaheim, Pomona, Trestles, the Valley). Keeps the R5
# network build fast and memory-light.
#
# bbox: west,south,east,north
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
IN="$ROOT/data/osm/california-latest.osm.pbf"
OUT="$ROOT/data/osm/socal.osm.pbf"
BBOX="-118.85,33.30,-117.45,34.55"

if [[ ! -f "$IN" ]]; then
  echo "Missing $IN — download it first (see README)."; exit 1
fi

echo "Clipping $IN to bbox $BBOX ..."
osmium extract -b "$BBOX" "$IN" -o "$OUT" --overwrite --set-bounds
echo "Wrote $OUT ($(du -h "$OUT" | cut -f1))"
