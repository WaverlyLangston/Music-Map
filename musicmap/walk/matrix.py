"""Walking-time matrix: H3 res-9 cells (pilot ZCTAs + 2.5 km buffer) -> venues, <= 30 min.

Primary: r5py on an OSM extract (Geofabrik New York, clipped with osmium).
Fallback (only if r5py fails): crow-fly x 1.3 detour at 80 m/min, flagged as approximate.
"""
from __future__ import annotations

import json
import math
import shutil
import subprocess
from datetime import datetime, timedelta

import h3
import pandas as pd
from shapely.geometry import mapping, shape
from shapely.ops import transform, unary_union

from .. import config

PBF_URL = "https://download.geofabrik.de/north-america/us/new-york-latest.osm.pbf"
WALK_KMH = 4.8           # ~80 m/min, typical adult pace on Manhattan sidewalks
OSM_DIR = config.DATA / "osm"

# Known walks for sanity checks: (label, from lat, from lon, venue name substring, expected minutes range)
SANITY = [
    ("Astor Pl 6 train -> Webster Hall", 40.7300, -73.9910, "webster", (4, 10)),
    ("Delancey/Essex F -> Bowery Ballroom", 40.7186, -73.9877, "bowery ballroom", (4, 10)),
    ("Tompkins Sq Park center -> Mercury Lounge", 40.7265, -73.9817, "mercury", (5, 11)),  # ~550 m
    ("Union Sq -> Irving Plaza", 40.7359, -73.9906, "irving", (2, 7)),
    ("Grand St (Chrystie) -> Nublu", 40.7183, -73.9938, "nublu", (18, 30)),
]


def _proj():
    import pyproj
    fwd = pyproj.Transformer.from_crs(4326, 32618, always_xy=True).transform
    inv = pyproj.Transformer.from_crs(32618, 4326, always_xy=True).transform
    return fwd, inv


def grid() -> tuple[list[str], object]:
    gj = json.loads((config.REF / "pilot_zctas.geojson").read_text())
    pilot = unary_union([shape(f["geometry"]) for f in gj["features"]])
    fwd, inv = _proj()
    area = transform(inv, transform(fwd, pilot).buffer(config.BUFFER_M))
    cells = h3.geo_to_cells(mapping(area), config.H3_RES)
    return sorted(cells), area


def _pbf(area) -> str:
    OSM_DIR.mkdir(parents=True, exist_ok=True)
    full, clip = OSM_DIR / "ny.osm.pbf", OSM_DIR / "pilot.osm.pbf"
    if not clip.exists():
        if not full.exists():
            subprocess.run(["curl", "-sSL", "-A", config.USER_AGENT, "-o", str(full), PBF_URL], check=True)
        w, s, e, n = area.buffer(0.02).bounds  # extra margin so edge routes aren't truncated
        subprocess.run(["osmium", "extract", "-b", f"{w},{s},{e},{n}", str(full), "-o", str(clip), "--overwrite"], check=True)
    return str(clip)


def r5_matrix(cells, area, V) -> pd.DataFrame:
    import geopandas as gpd
    import r5py
    from shapely.geometry import Point
    net = r5py.TransportNetwork(_pbf(area))
    O = gpd.GeoDataFrame({"id": cells}, geometry=[Point(h3.cell_to_latlng(c)[::-1]) for c in cells], crs=4326)
    D = gpd.GeoDataFrame({"id": V["venue_id"]}, geometry=[Point(xy) for xy in zip(V["lon"], V["lat"])], crs=4326)
    kw = dict(origins=O, destinations=D, transport_modes=[r5py.TransportMode.WALK],
              max_time=timedelta(minutes=config.MAX_WALK_MIN + 5), speed_walking=WALK_KMH,
              departure=datetime(2026, 12, 1, 20, 0))
    try:
        ttm = r5py.TravelTimeMatrix(net, **kw)
    except TypeError:  # older r5py API
        ttm = r5py.TravelTimeMatrixComputer(net, **kw).compute_travel_times()
    df = pd.DataFrame(ttm).rename(columns={"from_id": "h3", "to_id": "venue_id", "travel_time": "minutes"})
    return df


def fallback_matrix(cells, V) -> pd.DataFrame:
    rows = []
    for c in cells:
        lat, lon = h3.cell_to_latlng(c)
        for v in V.itertuples():
            d = 2 * 6371000 * math.asin(math.sqrt(math.sin(math.radians(v.lat - lat) / 2) ** 2 +
                math.cos(math.radians(lat)) * math.cos(math.radians(v.lat)) * math.sin(math.radians(v.lon - lon) / 2) ** 2))
            rows.append({"h3": c, "venue_id": v.venue_id, "minutes": round(d * 1.3 / (WALK_KMH * 1000 / 60))})
    return pd.DataFrame(rows)


def run() -> dict:
    V = pd.read_parquet(config.DATA / "venues.parquet").dropna(subset=["lat", "lon"])
    cells, area = grid()
    method = "r5py"
    try:
        if not shutil.which("osmium"):
            subprocess.run(["sudo", "apt-get", "install", "-y", "-qq", "osmium-tool"], check=True)
        W = r5_matrix(cells, area, V)
    except Exception as e:
        print("r5py failed, using approximate fallback:", repr(e))
        W, method = fallback_matrix(cells, V), "crowfly_x1.3_fallback"
    W = W.dropna(subset=["minutes"])
    W["minutes"] = W["minutes"].round().astype("int16")
    W = W[W["minutes"] <= config.MAX_WALK_MIN].sort_values(["h3", "minutes"])
    W.to_parquet(config.DATA / "walk_times.parquet", index=False)
    # sanity checks against known walks
    checks = []
    for label, lat, lon, vname, (lo, hi) in SANITY:
        c = h3.latlng_to_cell(lat, lon, config.H3_RES)
        vv = V[V["name"].str.lower().str.contains(vname)]
        if vv.empty:
            checks.append({"route": label, "result": "venue not in db"}); continue
        m = W[(W["h3"] == c) & (W["venue_id"] == vv["venue_id"].iloc[0])]["minutes"]
        got = int(m.iloc[0]) if len(m) else None
        checks.append({"route": label, "minutes": got, "expected": f"{lo}-{hi}",
                       "ok": got is not None and lo <= got <= hi})
    # detour ratio distribution (network / crow-fly); flags snapping or barrier problems
    F = fallback_matrix(cells, V).rename(columns={"minutes": "crow13"})
    J = W.merge(F, on=["h3", "venue_id"])
    J["ratio"] = J["minutes"] / (J["crow13"] / 1.3).clip(lower=1)
    stats = {"method": method, "cells": len(cells), "cells_with_any_venue": int(W["h3"].nunique()),
             "pairs_le_30": int(len(W)), "venues": int(len(V)),
             "detour_ratio_p50_p95": [round(float(J["ratio"].quantile(.5)), 2), round(float(J["ratio"].quantile(.95)), 2)] if len(J) else None,
             "sanity_checks": checks, "walk_kmh": WALK_KMH}
    (config.DATA / "walk_stats.json").write_text(json.dumps(stats, indent=1))
    return stats
