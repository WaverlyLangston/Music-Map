#!/usr/bin/env bash
# All heavy map assets for the web app, from an OpenStreetMap extract. Run by .github/workflows/app-assets.yml;
# runs anywhere with osmium-tool, tippecanoe, gdal-bin, python3 + pyosmium.
#   bash scripts/build_app_assets.sh <new-york-latest.osm.pbf> <water-polygons-split-4326.zip | -> <out dir>
# Output (the layout of the `app-assets` branch):
#   tiles/nyc.pmtiles   graph/walk.bin graph/walk.json   transit/subway.json   MANIFEST.json   README.md
# See docs/app/data-pipeline.md.
set -euo pipefail
SRC="$1"; WATERZIP="$2"; OUT="$3"
BBOX="${BBOX:--74.27,40.48,-73.68,40.93}"   # the five boroughs (W,S,E,N)
export BBOX
HERE="$(cd "$(dirname "$0")" && pwd)"
WORK="${WORK:-$(mktemp -d)}"
mkdir -p "$OUT/tiles" "$OUT/graph" "$OUT/transit" "$WORK/layers"

echo "== clip to the five boroughs"
osmium extract -b "$BBOX" -s smart --overwrite -o "$WORK/nyc.osm.pbf" "$SRC"
osmium fileinfo "$WORK/nyc.osm.pbf" | head -20

echo "== subway"
osmium tags-filter --overwrite -o "$WORK/subway.osm.pbf" "$WORK/nyc.osm.pbf" \
  r/route=subway n/railway=station n/public_transport=station n/railway=subway_entrance
python3 "$HERE/build_subway.py" "$WORK/subway.osm.pbf" "$OUT/transit" --layers "$WORK/layers"

echo "== walk graph"
osmium tags-filter --overwrite -o "$WORK/highways.osm.pbf" "$WORK/nyc.osm.pbf" w/highway
python3 "$HERE/build_walk_graph.py" "$WORK/highways.osm.pbf" "$OUT/graph" --bbox="$BBOX"

echo "== tiles"
bash "$HERE/build_basemap.sh" "$WORK/nyc.osm.pbf" "$WATERZIP" "$WORK/layers" "$OUT"

echo "== manifest"
python3 "$HERE/app_assets/manifest.py" "$SRC" "$OUT"
cp "$HERE/app_assets/README.md" "$OUT/README.md"
du -ah "$OUT"
