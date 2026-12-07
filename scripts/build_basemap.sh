#!/usr/bin/env bash
# Vector tiles for the web app: tiles/nyc.pmtiles with layers water, park, street, subway, station.
#   bash scripts/build_basemap.sh <nyc.osm.pbf> <water-polygons-split-4326.zip | -> <layers dir> <out dir>
# Needs: python3 + pyosmium, tippecanoe (>= 2.17, for .pmtiles), gdal-bin (ogr2ogr) for the coastline water.
# The layers dir must already hold subway.geojsonl + station.geojsonl (scripts/build_subway.py --layers).
# See docs/app/data-pipeline.md.
set -euo pipefail
PBF="$1"; WATERZIP="$2"; LAYERS="$3"; OUT="$4"
BBOX="${BBOX:--74.27,40.48,-73.68,40.93}"
HERE="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$LAYERS" "$OUT/tiles"

python3 "$HERE/build_basemap_layers.py" "$PBF" "$LAYERS"

# sea, harbour and tidal rivers: OSM coastline water polygons (osmdata.openstreetmap.de), clipped to the bbox
if [ "$WATERZIP" != "-" ]; then
  IFS=, read -r W S E N <<< "$BBOX"
  SHP="$(unzip -Z1 "$WATERZIP" | grep -m1 '\.shp$')"
  rm -f "$LAYERS/sea.geojsonl"
  ogr2ogr -f GeoJSONSeq "$LAYERS/sea.geojsonl" "/vsizip/$WATERZIP/$SHP" \
    -spat "$W" "$S" "$E" "$N" -clipsrc spat_extent -select "" -lco RS=NO
  cat "$LAYERS/sea.geojsonl" >> "$LAYERS/water.geojsonl"
fi
wc -l "$LAYERS"/*.geojsonl

tippecanoe -q -o "$OUT/tiles/nyc.pmtiles" --force \
  -n "Music Map NYC basemap" -A "© OpenStreetMap contributors" \
  -Z10 -z15 -r1 --no-feature-limit --drop-densest-as-needed --simplification=2 \
  -L water:"$LAYERS/water.geojsonl" -L park:"$LAYERS/park.geojsonl" -L street:"$LAYERS/street.geojsonl" \
  -L subway:"$LAYERS/subway.geojsonl" -L station:"$LAYERS/station.geojsonl"
ls -la "$OUT/tiles"
