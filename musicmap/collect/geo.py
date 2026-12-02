"""Geocoding for observations: NYC GeoSearch (PAD) -> BIN/BBL/lat/lon, cached by normalized address.

The cache lives in data/collect/geocache/*.parquet (one file per shard so parallel jobs
never write the same file). `apply_cache` fills geo_* columns on any observation frame.
"""
from __future__ import annotations

import hashlib
import re
import time
from datetime import datetime, timezone

import pandas as pd

from .. import config

GEOCACHE = config.DATA / "collect" / "geocache"
GEOCACHE.mkdir(parents=True, exist_ok=True)
GEOSEARCH = "https://geosearch.planninglabs.nyc/v2/search"
GEO_COLS = ["geo_label", "bin", "bbl", "geo_lat", "geo_lon", "geo_match_type"]

ABBR = {"street": "st", "avenue": "ave", "av": "ave", "boulevard": "blvd", "place": "pl", "road": "rd",
        "drive": "dr", "lane": "ln", "square": "sq", "parkway": "pkwy", "east": "e", "west": "w",
        "north": "n", "south": "s", "first": "1", "second": "2", "third": "3", "fourth": "4", "fifth": "5"}
HN_RX = re.compile(r"^\s*(\d+[a-z]?(?:-\d+[a-z]?)?)\b", re.I)


def _s(x):
    try:
        return x if isinstance(x, str) and not pd.isna(x) else None
    except (TypeError, ValueError):
        return None


def _addr_text(street, address_raw):
    street, address_raw = _s(street), _s(address_raw)
    for a in (street, address_raw):
        if isinstance(a, str) and HN_RX.match(a) and re.search(r"[a-z]{2}", a, re.I):
            return a
    if isinstance(address_raw, str):  # "Venue name, 123 Main St" style
        m = re.search(r"\b(\d+[a-z]?(?:-\d+)?\s+[^,]{3,60})", address_raw, re.I)
        if m and re.search(r"[a-z]{2}", m.group(1), re.I):
            return m.group(1)
    return None


def addr_key(street, address_raw, zip_, borough) -> str | None:
    zip_, borough = _s(zip_), _s(borough)
    a = _addr_text(street, address_raw)
    if not a:
        return None
    a = a.split(",")[0].lower()
    a = re.sub(r"\b(apt|suite|ste|unit|fl|floor|rm|room|#)\b.*$", "", a)
    a = re.sub(r"[^a-z0-9\- ]+", " ", a)
    a = " ".join(ABBR.get(t, t) for t in a.split())
    a = re.sub(r"\b(\d+)(st|nd|rd|th)\b", r"\1", a)
    where = (zip_ if isinstance(zip_, str) and zip_ else (borough or "")).lower()
    if not where:
        return None
    return f"{a.strip()}|{where}"


def query_text(street, address_raw, zip_, borough) -> str | None:
    zip_, borough = _s(zip_), _s(borough)
    a = _addr_text(street, address_raw)
    if not a:
        return None
    a = re.sub(r"\s*[\n\r]+\s*", ", ", a).split(",")[0].strip()
    tail = ", ".join(x for x in (borough, "NY", zip_) if isinstance(x, str) and x)
    return f"{a}, {tail}"


def load_cache() -> pd.DataFrame:
    fs = sorted(GEOCACHE.glob("*.parquet"))
    if not fs:
        return pd.DataFrame(columns=["key"] + GEO_COLS)
    c = pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True)
    return c.drop_duplicates("key", keep="last")


_CACHE = None


def apply_cache(df: pd.DataFrame, cache: pd.DataFrame | None = None) -> pd.DataFrame:
    global _CACHE
    if cache is None:
        if _CACHE is None:
            _CACHE = load_cache()
        cache = _CACHE
    df = df.copy()
    # sources that ship BIN/BBL + coords: mark as source-geocoded
    src = df["bin"].notna() & df["geo_match_type"].isna()
    df.loc[src, "geo_match_type"] = "source"
    df.loc[src & df["geo_lat"].isna(), "geo_lat"] = df.loc[src & df["geo_lat"].isna(), "lat"]
    df.loc[src & df["geo_lon"].isna(), "geo_lon"] = df.loc[src & df["geo_lon"].isna(), "lon"]
    if cache.empty:
        return df
    keys = [addr_key(s, a, z, b) for s, a, z, b in zip(df["street"], df["address_raw"], df["zip"], df["borough"])]
    look = cache.set_index("key")
    need = df["geo_match_type"].isna()
    for i, (k, n) in enumerate(zip(keys, need)):
        if n and k and k in look.index:
            row = look.loc[k]
            for c in GEO_COLS:
                v = row[c]
                df.iat[i, df.columns.get_loc(c)] = None if pd.isna(v) else (str(v) if c in ("bin", "bbl", "geo_label", "geo_match_type") else float(v))
    return df


def _hn(s):
    m = HN_RX.match(str(s or ""))
    return m.group(1).lower() if m else ""


def geosearch(fetcher, q: str) -> dict:
    p = fetcher.get(GEOSEARCH, params={"text": q, "size": 1})
    if not p.ok:
        return {"geo_match_type": f"error_{p.status}"}
    fs = (p.json().get("features") or [])
    if not fs:
        return {"geo_match_type": "no_match"}
    f0 = fs[0]
    pr = f0["properties"]
    pad = (pr.get("addendum") or {}).get("pad", {})
    lon, lat = f0["geometry"]["coordinates"]
    out = {"geo_label": pr.get("label"), "bin": pad.get("bin"), "bbl": pad.get("bbl"),
           "geo_lat": lat, "geo_lon": lon, "geo_match_type": pr.get("match_type") or pr.get("layer")}
    if pr.get("housenumber") and _hn(pr["housenumber"]) != _hn(q):
        out["geo_match_type"] = "housenumber_mismatch"
        out["bin"] = out["bbl"] = None
    return out


PRIORITY = {"listing": 0, "directory": 0, "venue_site": 1, "reference": 1, "gov": 2, "open_data": 3}


def run(shard: int = 0, nshards: int = 1, deadline: float | None = None, interval: float = 0.5) -> dict:
    from ..fetch import Fetcher
    from .schema import read_all
    df = read_all()
    cache = load_cache()
    done = set(cache["key"])
    todo = {}
    df = df.assign(_p=df["source_type"].map(PRIORITY).fillna(4)).sort_values("_p")
    for r in df[df["bin"].isna() & df["geo_match_type"].isna()].itertuples():
        k = addr_key(r.street, r.address_raw, r.zip, r.borough)
        if not k or k in done or k in todo:
            continue
        if int(hashlib.md5(k.encode()).hexdigest(), 16) % nshards != shard:
            continue
        q = query_text(r.street, r.address_raw, r.zip, r.borough)
        if q:
            todo[k] = q
    f = Fetcher("geosearch_collect", min_interval=interval, persist=False)
    out_path = GEOCACHE / f"cache_{shard}of{nshards}_{datetime.now(timezone.utc):%Y%m%d%H%M%S}.parquet"
    recs, n = [], 0
    t_last = time.time()
    for k, q in todo.items():
        if deadline and time.time() > deadline:
            break
        res = geosearch(f, q)
        if str(res.get("geo_match_type", "")).startswith("error_-1"):
            time.sleep(5)
            res = geosearch(f, q)
        recs.append({"key": k, "query": q, **{c: res.get(c) for c in GEO_COLS},
                     "geocoded_at": datetime.now(timezone.utc).isoformat(timespec="seconds")})
        n += 1
        if time.time() - t_last > 600:  # persist every 10 min
            _save(recs, out_path); t_last = time.time()
    _save(recs, out_path)
    return {"shard": f"{shard}/{nshards}", "todo": len(todo), "geocoded": n,
            "with_bin": sum(1 for r in recs if r.get("bin")), "remaining": len(todo) - n, "fetch": f.stats}


def _save(recs, path):
    if not recs:
        return
    d = pd.DataFrame(recs)
    for c in ("bin", "bbl", "geo_label", "geo_match_type", "key", "query"):
        d[c] = d[c].astype("string")
    for c in ("geo_lat", "geo_lon"):
        d[c] = pd.to_numeric(d[c], errors="coerce")
    d.to_parquet(path, index=False)


def apply_all() -> dict:
    """Refresh geo_* columns on every observation file from the cache (derived columns only)."""
    from .schema import OBS_DIR, frame
    cache = load_cache()
    stats = {}
    for p in sorted(OBS_DIR.glob("*.parquet")):
        df = pd.read_parquet(p)
        before = int(df["geo_lat"].notna().sum())
        df = apply_cache(df, cache)
        frame(df.to_dict("records")).to_parquet(p, index=False, compression="zstd")
        stats[p.name] = {"rows": len(df), "geocoded_before": before, "geocoded_after": int(df["geo_lat"].notna().sum())}
    return stats


# ------------------------------------------------------------------ ZCTA point-in-polygon --
REF = config.DATA / "collect" / "ref"


def _modzcta_geojson():
    REF.mkdir(parents=True, exist_ok=True)
    p = REF / "modzcta.geojson"
    if not p.exists():
        from ..fetch import Fetcher
        f = Fetcher("nycod_collect", min_interval=1, persist=False)
        pg = f.get("https://data.cityofnewyork.us/resource/pri4-ifjk.geojson", params={"$limit": 1000})
        if not pg.ok:
            raise RuntimeError(f"MODZCTA download -> {pg.status}")
        p.write_text(pg.body)
    import json
    return json.loads(p.read_text())


def zcta_lookup():
    """Return f(lat, lon) -> (zip, borough) using NYC MODZCTA polygons ((None, None) outside NYC)."""
    from shapely.geometry import Point, shape
    from shapely.strtree import STRtree
    from .schema import borough_from_zip
    gj = _modzcta_geojson()
    geoms, zips = [], []
    for f in gj["features"]:
        z = (f["properties"].get("modzcta") or f["properties"].get("zcta") or "")[:5]
        if f.get("geometry") and z and z != "99999":
            geoms.append(shape(f["geometry"])); zips.append(z)
    tree = STRtree(geoms)

    def f(lat, lon):
        try:
            pt = Point(float(lon), float(lat))
        except (TypeError, ValueError):
            return None, None
        if pd.isna(pt.x) or pd.isna(pt.y):
            return None, None
        for i in tree.query(pt):
            if geoms[i].contains(pt):
                z = zips[i]
                return z, borough_from_zip(z)
        return None, None
    return f
