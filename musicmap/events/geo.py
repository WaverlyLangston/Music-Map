"""Geocode event-venue observations with NYC GeoSearch (BIN/BBL), reusing the venue collection's cache.

Cache: data/collect/geocache/*.parquet (read-only here) + data/events/geocache/*.parquet (written here), keyed by the
same normalised address key, so addresses already geocoded for the venue dataset cost nothing.
Run in Actions (`geocode` step): looks up new addresses at 0.5 s/request, then rewrites the geo_* columns of every
data/events/observations/venues/*.parquet file from the merged cache.
"""
from __future__ import annotations

import time
from datetime import datetime, timezone

import pandas as pd

from ..collect import geo as cg
from . import schema

GEO_COLS = ["geo_label", "bin", "bbl", "geo_lat", "geo_lon", "geo_match_type"]


def load_cache() -> pd.DataFrame:
    fs = sorted(cg.GEOCACHE.glob("*.parquet")) + sorted(schema.GEOCACHE.glob("*.parquet"))
    if not fs:
        return pd.DataFrame(columns=["key"] + GEO_COLS)
    return pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True).drop_duplicates("key", keep="last")


def _key(r):
    return cg.addr_key(r.street, r.address_raw, r.zip, r.borough)


def apply_all(cache=None) -> dict:
    cache = load_cache() if cache is None else cache
    look = cache.set_index("key")
    st = {"files": 0, "rows": 0, "geocoded": 0, "with_bin": 0}
    for p in sorted((schema.OBS / "venues").glob("*.parquet")):
        df = pd.read_parquet(p)
        for i, r in enumerate(df.itertuples(index=False)):
            k = _key(r)
            if k and k in look.index:
                row = look.loc[k]
                for c in GEO_COLS:
                    v = row[c]
                    df.iat[i, df.columns.get_loc(c)] = None if pd.isna(v) else v
        schema._frame(df.to_dict("records"), schema.VENUE_COLS).to_parquet(p, index=False, compression="zstd")
        st["files"] += 1
        st["rows"] += len(df)
        st["geocoded"] += int(df["geo_lat"].notna().sum())
        st["with_bin"] += int(df["bin"].notna().sum())
    return st


def run(deadline: float | None = None, interval: float = 0.5) -> dict:
    from ..fetch import Fetcher
    v = schema.read_table("venues")
    cache = load_cache()
    done = set(cache["key"])
    todo = {}
    for r in v.itertuples(index=False):
        if r.address_withheld is True:
            continue
        k = _key(r)
        if not k or k in done or k in todo:
            continue
        q = cg.query_text(r.street, r.address_raw, r.zip, r.borough)
        if q:
            todo[k] = q
    f = Fetcher("geosearch_events", min_interval=interval, persist=False)
    out = schema.GEOCACHE / f"cache_{datetime.now(timezone.utc):%Y%m%d%H%M%S}.parquet"
    recs = []
    for k, q in todo.items():
        if deadline and time.time() > deadline:
            break
        res = cg.geosearch(f, q)
        recs.append({"key": k, "query": q, **{c: res.get(c) for c in GEO_COLS},
                     "geocoded_at": datetime.now(timezone.utc).isoformat(timespec="seconds")})
    if recs:
        cg._save(recs, out)
    st = apply_all()
    return {"todo": len(todo), "geocoded_now": len(recs), "with_bin_now": sum(1 for r in recs if r.get("bin")), **st}
