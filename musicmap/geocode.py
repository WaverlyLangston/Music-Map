"""NYC GeoSearch (Pelias over PAD): address -> BIN, BBL, lat/lon, ZIP.

BIN is the blocking key for matching (a venue == a building + a name). Results are
cached by query string so reruns are free.
"""
from __future__ import annotations

import json
import re

import pandas as pd
from shapely.geometry import Point, shape

from . import config
from .fetch import Fetcher
from .match.normalize import house_number

GEOSEARCH = "https://geosearch.planninglabs.nyc/v2/search"
REVERSE = "https://geosearch.planninglabs.nyc/v2/reverse"


def _feat(p) -> dict | None:
    if not p.ok:
        return None
    fs = p.json().get("features") or []
    if not fs:
        return None
    f0 = fs[0]
    pr = f0["properties"]
    pad = (pr.get("addendum") or {}).get("pad", {})
    lon, lat = f0["geometry"]["coordinates"]
    return {"g_label": pr.get("label"), "g_housenumber": pr.get("housenumber"),
            "g_street": pr.get("street"), "g_zip": pr.get("postalcode"),
            "bin": pad.get("bin"), "bbl": pad.get("bbl"), "g_lat": lat, "g_lon": lon,
            "g_confidence": pr.get("confidence"), "g_match_type": pr.get("match_type"),
            "g_layer": pr.get("layer")}


class Geocoder:
    def __init__(self):
        self.f = Fetcher("geosearch", min_interval=0.15)

    def _q(self, q):
        return _feat(self.f.get(GEOSEARCH, params={"text": q, "size": 1}, check_robots=False))

    def search(self, text: str) -> dict | None:
        if not isinstance(text, str) or not house_number(text):
            return None
        text = re.sub(r"\s*[\n\r]+\s*", ", ", text).strip(", ")
        q = text if any(b in text.lower() for b in ("new york", "manhattan", "brooklyn", "queens", "bronx", "staten")) \
            else f"{text}, New York, NY"
        res = self._q(q)
        hn = house_number(text)
        if res and res.get("g_housenumber") and house_number(res["g_housenumber"]) != hn:
            street_only = re.split(r",", text)[0]
            res2 = self._q(f"{street_only}, Manhattan, NY")
            if res2 and house_number(res2.get("g_housenumber") or "") == hn:
                return res2
            res["g_match_type"] = "housenumber_mismatch"
            res["bin"] = res["bbl"] = None  # don't block on a building we're not sure of
        return res

    def reverse(self, lat: float, lon: float) -> dict | None:
        return _feat(self.f.get(REVERSE, params={"point.lat": round(lat, 6), "point.lon": round(lon, 6), "size": 1},
                                check_robots=False))


def pilot_polygons():
    gj = json.loads((config.REF / "pilot_zctas.geojson").read_text())
    return {f["properties"].get("modzcta") or f["properties"].get("zcta"): shape(f["geometry"])
            for f in gj["features"]}


def zcta_of(lat, lon, polys) -> str | None:
    if lat is None or lon is None or pd.isna(lat):
        return None
    pt = Point(lon, lat)
    return next((z for z, g in polys.items() if g.contains(pt)), None)


def geocode_frame(df: pd.DataFrame, addr_col: str, g: Geocoder, polys, lat_col=None, lon_col=None) -> pd.DataFrame:
    recs = []
    for _, r in df.iterrows():
        res = g.search(r.get(addr_col)) if r.get(addr_col) else None
        if res is None and lat_col and pd.notna(r.get(lat_col)):
            res = g.reverse(r[lat_col], r[lon_col])
            if res:
                res["g_match_type"] = "reverse"
        res = res or {}
        recs.append(res)
    G = pd.DataFrame(recs, index=df.index)
    out = pd.concat([df, G], axis=1)
    out["zcta"] = [zcta_of(a, b, polys) for a, b in zip(out.get("g_lat"), out.get("g_lon"))]
    return out


class Candidates:
    def __init__(self, leads: pd.DataFrame):
        from .match.normalize import domain, norm_name, norm_phone
        L = leads[leads["zcta"].notna()]
        self.names = sorted({norm_name(n) for n in L["name"] if isinstance(n, str) and len(norm_name(n)) >= 3})
        self.phones = {norm_phone(x) for x in L.get("phone", []) if norm_phone(x)}
        self.domains = {domain(x) for x in L.get("website", []) if domain(x)}

    def __call__(self, name, phone=None, website=None) -> bool:
        from rapidfuzz import fuzz, process
        from .match.normalize import domain, norm_name, norm_phone
        if norm_phone(phone) in self.phones or (domain(website) and domain(website) in self.domains):
            return True
        nn = norm_name(name)
        return bool(nn) and process.extractOne(nn, self.names, scorer=fuzz.token_set_ratio, score_cutoff=80) is not None


def selective(df: pd.DataFrame, addr_col: str, g, polys, cand) -> pd.DataFrame:
    df = df.copy()
    df["zcta"] = [zcta_of(a, b, polys) for a, b in zip(df["lat"], df["lon"])]
    df = df[df["zcta"].notna()].copy()
    is_c = [cand(r.get("name"), r.get("phone"), r.get("website")) for r in df.to_dict("records")]
    C = geocode_frame(df[is_c].drop(columns=["zcta"]), addr_col, g, polys, "lat", "lon")
    C["zcta"] = C["zcta"].fillna(df.loc[C.index, "zcta"])
    out = pd.concat([C, df[[not x for x in is_c]]])
    return out


def run() -> dict:
    g, polys = Geocoder(), pilot_polygons()
    stats = {}
    # 1) leads: only those plausibly in or near the pilot (zip in pilot, coords in bbox, or no zip at all)
    L = pd.read_parquet(config.LEADS / "leads_raw.parquet")
    w, s, e, n = config.PILOT_BBOX
    near = (L["postal_code"].isin(config.PILOT_ZCTAS) |
            (L["lat"].between(s - .01, n + .01) & L["lon"].between(w - .01, e + .01)) |
            (L["postal_code"].isna() & L["address"].notna()))
    # geocode each distinct (address) once
    U = L[near].drop_duplicates(["source", "source_venue_id"]).copy()
    U = geocode_frame(U, "address", g, polys, "lat", "lon")
    U.to_parquet(config.LEADS / "leads_geocoded.parquet", index=False)
    stats["leads_considered"] = len(U)
    stats["leads_geocoded"] = int(U["bin"].notna().sum())
    stats["leads_in_pilot"] = int(U["zcta"].notna().sum())
    # 2) reference sources: build addresses and geocode (cached across runs)
    S = pd.read_parquet(config.REF / "sla_licenses.parquet")
    addr_cols = [c for c in S.columns if "premise" in c and "address" in c] or \
                [c for c in S.columns if "address" in c and "mail" not in c]
    S["address"] = S[addr_cols[0]].astype(str) + ", New York, NY " + S["zip5"]
    S = geocode_frame(S, "address", g, polys)
    S.to_parquet(config.REF / "sla_geocoded.parquet", index=False)
    stats["sla_geocoded"] = f"{int(S['bin'].notna().sum())}/{len(S)}"
    # OSM + Overture are large: point-in-polygon for all; GeoSearch (BIN/BBL) only for candidates
    # whose name / phone / domain resembles a pilot lead.
    cand = Candidates(U)
    O = pd.read_parquet(config.REF / "osm_pois.parquet")
    O["address"] = (O["housenumber"].fillna("") + " " + O["street"].fillna("")).str.strip()
    O.loc[O["housenumber"].isna(), "address"] = None
    O = selective(O, "address", g, polys, cand)
    O.to_parquet(config.REF / "osm_geocoded.parquet", index=False)
    stats["osm_in_pilot"] = int(O["zcta"].notna().sum()); stats["osm_geocoded"] = int(O["bin"].notna().sum())
    V = pd.read_parquet(config.REF / "overture_places.parquet")
    V = selective(V, "street", g, polys, cand)
    V.to_parquet(config.REF / "overture_geocoded.parquet", index=False)
    stats["overture_in_pilot"] = int(V["zcta"].notna().sum()); stats["overture_geocoded"] = int(V["bin"].notna().sum())
    D = pd.read_parquet(config.REF / "dohmh_places.parquet")
    D["lat"] = pd.to_numeric(D["latitude"], errors="coerce").replace(0, None)
    D["lon"] = pd.to_numeric(D["longitude"], errors="coerce").replace(0, None)
    D["zcta"] = [zcta_of(a, b, polys) for a, b in zip(D["lat"], D["lon"])]
    D.to_parquet(config.REF / "dohmh_geocoded.parquet", index=False)  # DOHMH ships BIN/BBL already
    stats["geosearch_fetch"] = g.f.stats
    return stats
