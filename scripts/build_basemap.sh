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

# Minimum zoom per class via feature filters (per-feature "tippecanoe":{"minzoom"} members make tippecanoe 2.49 drop
# almost every feature). street: motorway/trunk/primary z10, secondary z11, tertiary z12, minor z13, service/path z14;
# park: big kinds z10, small kinds z12; station z11.
FILTER='{
 "street": ["any", ["in", "class", "motorway", "trunk", "primary"],
   ["all", [">=", "$zoom", 11], ["==", "class", "secondary"]],
   ["all", [">=", "$zoom", 12], ["==", "class", "tertiary"]],
   ["all", [">=", "$zoom", 13], ["==", "class", "minor"]],
   [">=", "$zoom", 14]],
 "park": ["any", ["in", "kind", "park", "cemetery", "golf_course", "nature_reserve", "forest", "wood"],
   [">=", "$zoom", 12]],
 "station": [">=", "$zoom", 11]
}'
IFS=, read -r W S E N <<< "$BBOX"
tippecanoe -q -o "$OUT/tiles/nyc.pmtiles" --force \
  -n "Music Map NYC basemap" -A "© OpenStreetMap contributors" \
  -Z10 -z15 -r1 --no-feature-limit --drop-densest-as-needed --simplification=2 \
  --clip-bounding-box="$W,$S,$E,$N" -j "$FILTER" \
  -L water:"$LAYERS/water.geojsonl" -L park:"$LAYERS/park.geojsonl" -L street:"$LAYERS/street.geojsonl" \
  -L subway:"$LAYERS/subway.geojsonl" -L station:"$LAYERS/station.geojsonl"
ls -la "$OUT/tiles"
