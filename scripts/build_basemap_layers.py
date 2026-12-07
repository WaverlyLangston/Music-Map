#!/usr/bin/env python3
"""Basemap layers for the app's vector tiles, from an OpenStreetMap extract (pyosmium).

    python scripts/build_basemap_layers.py nyc.osm.pbf OUT_DIR

Writes newline-delimited GeoJSON for tippecanoe (scripts/build_basemap.sh):
  OUT_DIR/water.geojsonl   inland water polygons (natural=water, waterway=riverbank, reservoirs, basins);
                           the sea/harbour/tidal rivers come from the OSM coastline water polygons, added by the shell
  OUT_DIR/park.geojsonl    parks, gardens, playgrounds, cemeteries, woods, grass  (kind)
  OUT_DIR/street.geojsonl  streets and paths (name, sign = NYC street-sign abbreviation, class); sidewalks and
                           crossings left out. Each feature has a tippecanoe minzoom by class.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "app_assets"))
from nycsign import sign  # noqa: E402

STREET_CLASS = {
    "motorway": "motorway", "motorway_link": "motorway", "trunk": "trunk", "trunk_link": "trunk",
    "primary": "primary", "primary_link": "primary", "secondary": "secondary", "secondary_link": "secondary",
    "tertiary": "tertiary", "tertiary_link": "tertiary", "residential": "minor", "unclassified": "minor",
    "living_street": "minor", "road": "minor", "service": "service", "pedestrian": "path", "footway": "path",
    "path": "path", "steps": "path", "cycleway": "path", "track": "path",
}
MINZOOM = {"motorway": 10, "trunk": 10, "primary": 10, "secondary": 11, "tertiary": 12, "minor": 13, "service": 14,
           "path": 14}
PARK = {("leisure", "park"), ("leisure", "garden"), ("leisure", "nature_reserve"), ("leisure", "golf_course"),
        ("leisure", "recreation_ground"), ("leisure", "playground"), ("leisure", "dog_park"),
        ("landuse", "cemetery"), ("landuse", "forest"), ("landuse", "grass"), ("landuse", "meadow"),
        ("landuse", "recreation_ground"), ("landuse", "village_green"), ("natural", "wood"),
        ("amenity", "grave_yard")}
WATER = {("natural", "water"), ("waterway", "riverbank"), ("landuse", "reservoir"), ("landuse", "basin")}


def street_props(t) -> dict | None:
    hw = t.get("highway")
    cls = STREET_CLASS.get(hw or "")
    if not cls:
        return None
    if t.get("footway") in ("sidewalk", "crossing") or t.get("area") == "yes":
        return None
    if hw == "service" and t.get("service") in ("driveway", "parking_aisle", "drive-through"):
        return None
    if t.get("indoor") == "yes":
        return None
    p = {"class": cls}
    nm = t.get("name")
    if nm:
        p["name"] = nm
        p["sign"] = sign(nm)
    return p


def main(pbf: str, out: str):
    import osmium

    od = Path(out)
    od.mkdir(parents=True, exist_ok=True)
    fw = open(od / "water.geojsonl", "w", encoding="utf-8")
    fp = open(od / "park.geojsonl", "w", encoding="utf-8")
    fs = open(od / "street.geojsonl", "w", encoding="utf-8")
    gj = osmium.geom.GeoJSONFactory()
    counts = {"water": 0, "park": 0, "street": 0}

    def feat(geom: str, props: dict, minzoom: int | None = None) -> str:
        f = {"type": "Feature", "properties": props, "geometry": json.loads(geom)}
        if minzoom is not None:
            f["tippecanoe"] = {"minzoom": minzoom}
        return json.dumps(f, separators=(",", ":"), ensure_ascii=False) + "\n"

    class H(osmium.SimpleHandler):
        def way(self, w):
            p = street_props(w.tags)
            if not p:
                return
            try:
                g = gj.create_linestring(w)
            except Exception:  # noqa: BLE001 - invalid/missing locations
                return
            fs.write(feat(g, p, MINZOOM[p["class"]]))
            counts["street"] += 1

        def area(self, a):
            t = a.tags
            kind = None
            for k, v in PARK:
                if t.get(k) == v:
                    kind = v
                    break
            is_water = any(t.get(k) == v for k, v in WATER)
            if not kind and not is_water:
                return
            try:
                g = gj.create_multipolygon(a)
            except Exception:  # noqa: BLE001
                return
            if is_water:
                fw.write(feat(g, {}))
                counts["water"] += 1
            else:
                fp.write(feat(g, {"kind": kind}, 10 if kind in ("park", "cemetery", "golf_course", "nature_reserve",
                                                                "forest", "wood") else 12))
                counts["park"] += 1

    H().apply_file(pbf, locations=True, idx="flex_mem")
    for f in (fw, fp, fs):
        f.close()
    print("basemap layers:", counts)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
