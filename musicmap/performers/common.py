"""Shared loaders for the performer stage. Inputs are read-only."""
from __future__ import annotations

import json
from pathlib import Path

import duckdb
import pandas as pd

from .urls import classify

ROOT = Path(__file__).resolve().parents[2]
EVOBS = ROOT / "data/events/observations"
DEDUPE = ROOT / "data/eventdedupe"
DISPLAY = ROOT / "data/eventdisplay"
OUT = ROOT / "data/performers"
WORK = OUT / "work"
DOCS = ROOT / "docs/performers"

# source -> family (see docs/performers/1-identify/source-families.md; measured in families.py)
FAMILY = {
    "donyc": "donyc", "songkick": "songkick", "resident_advisor": "dice_ra", "dice": "dice_ra", "eventbrite": "eventbrite",
    "eventbrite_api": "eventbrite", "nycjazzrecord": "nycjazzrecord", "ohmyrockness": "ohmyrockness",
    "nycnoise": "nycnoise", "jambase": "jambase", "brooklynpaper_events": "brooklynpaper",
    # fetched pages (stage 3) are their own families
    "fetch:dice_artist": "dice_ra", "fetch:songkick_artist": "songkick", "fetch:donyc_artist": "donyc",
    "fetch:musicbrainz": "musicbrainz",
}


def jl(x):
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return []
    if isinstance(x, (list, tuple)):
        return list(x)
    try:
        v = json.loads(x)
    except (TypeError, ValueError):
        return [x] if isinstance(x, str) else []
    if isinstance(v, dict):
        return list(v.values())
    return v if isinstance(v, list) else [v]


def con():
    c = duckdb.connect()
    c.execute(f"create view po as select * from read_parquet('{EVOBS}/performers/*.parquet', union_by_name=true)")
    c.execute(f"create view eo as select * from read_parquet('{EVOBS}/events/*.parquet', union_by_name=true)")
    return c


def perf_obs() -> pd.DataFrame:
    return con().execute("select * from po").df()


def obs_links(r) -> list[dict]:
    """every link a raw performer observation carries, classified."""
    out = []
    urls = []
    for x in jl(r.get("socials")):
        urls.append(("socials", x))
    if isinstance(r.get("website"), str):
        urls.append(("website", r["website"]))
    if isinstance(r.get("performer_url_on_source"), str):
        urls.append(("purl", r["performer_url_on_source"]))
    for x in jl(r.get("external_ids")):
        if isinstance(x, str) and x.startswith("http"):
            urls.append(("external_ids", x))
    for field, u in urls:
        c = classify(u)
        if c:
            out.append(dict(field=field, url=u, link_type=c[0], url_norm=c[1], role=c[2]))
    sid = r.get("source_performer_id")
    if isinstance(sid, str) and sid:
        typ = {"songkick": "songkick", "resident_advisor": "resident_advisor"}.get(r["source"])
        if typ:
            pre = {"songkick": "songkick:artist:", "resident_advisor": "ra:id:"}[r["source"]]
            out.append(dict(field="source_performer_id", url=None, link_type=typ, url_norm=pre + sid,
                            role="supporting"))
    mb = r.get("musicbrainz_id")
    if isinstance(mb, str) and mb:
        out.append(dict(field="musicbrainz_id", url=None, link_type="musicbrainz", url_norm="mbid:" + mb,
                        role="supporting"))
    return out


def displayable_performers() -> pd.DataFrame:
    """(event_id, performer_key, name, position, confidence) for performers shown on displayable events."""
    c = duckdb.connect()
    df = c.execute(f"""
        select f.event_id, f.value, e.date
        from '{DISPLAY}/display_fields.parquet' f join '{DISPLAY}/event_display.parquet' e using(event_id)
        where f.field = 'performers' and f."show" and e.displayable""").df()
    rows = []
    for r in df.itertuples(index=False):
        for i, p in enumerate(json.loads(r.value)):
            rows.append(dict(event_id=r.event_id, date=r.date, performer_key=p.get("performer_key"),
                             name=p.get("name"), position=i, confidence=p.get("confidence")))
    return pd.DataFrame(rows)
