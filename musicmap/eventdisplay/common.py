"""Paths, DuckDB views over the (read-only) event dedupe output and raw observations, and small helpers."""
from __future__ import annotations

import math
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
DED = ROOT / "data/eventdedupe"
OBS = ROOT / "data/events/observations"
OUT = ROOT / "data/eventdisplay"
WORK = OUT / "work"          # gitignored scratch
REVIEW = OUT / "review"      # in-session judgements (committed)
DOCS = ROOT / "docs/events/3-display"

# Source trust for display values (event data). Selling platforms > curated music listings > aggregators.
SELLERS = {"dice", "eventbrite", "eventbrite_api", "humanitix", "humanitix_events", "partiful", "resident_advisor", "ticketweb_events"}
CURATED = {"donyc", "ohmyrockness", "nycjazzrecord", "nycnoise", "songkick", "jambase", "salsavida",
           "classicalvoice", "clubfreetime"}
AGGREGATORS = {"allevents", "amny_events", "brooklynpaper_events"}
MUSIC_ONLY = {"nycjazzrecord", "nycnoise", "ohmyrockness", "songkick", "jambase", "resident_advisor",
              "salsavida", "classicalvoice"}
TRUST = {**{s: 1.0 for s in SELLERS}, "resident_advisor": 0.95,
         "donyc": 0.85, "ohmyrockness": 0.85, "nycjazzrecord": 0.85, "nycnoise": 0.85, "songkick": 0.75,
         "jambase": 0.75, "salsavida": 0.7, "classicalvoice": 0.8, "clubfreetime": 0.7,
         "allevents": 0.5, "amny_events": 0.6, "brooklynpaper_events": 0.6}


# Venue sites (musicmap/venuesite, source `venue_site`): the venue's own calendar, collectors accepted against the live
# site. Rank below Waverly's curated facts and above every other source (rules G2, VS1-VS3). The weight is large so a
# venue site outweighs any sum of other sources in the support-weighted choices (titles, names, order, age).
VENUE_SITE = {"venue_site"}
TRUST["venue_site"] = 3.0


def trust(src: str) -> float:
    return TRUST.get(src, 0.5)


def con(mem: bool = True) -> duckdb.DuckDBPyConnection:
    c = duckdb.connect()
    c.execute(f"create view ev as select * from '{DED}/events.parquet'")
    for f in ("core", "venue", "performers", "links"):
        c.execute(f"create view v_{f} as select * from '{DED}/event_values_{f}.parquet'")
    c.execute(f"create view lk as select * from '{DED}/links.parquet'")
    c.execute(f"create view pk as select * from '{DED}/performer_keys.parquet'")
    c.execute(f"create view rel as select * from '{DED}/relations.parquet'")
    c.execute(f"create view dc as select * from '{DED}/date_conflicts.parquet'")
    c.execute(f"create view o as select * from read_parquet('{OBS}/events/*.parquet', union_by_name=true)")
    if "filter_tags" not in {r[0] for r in c.execute("describe o").fetchall()}:      # listings collected before rule FT1
        c.execute(f"create or replace view o as select *, null::varchar filter_tags from read_parquet('{OBS}/events/*.parquet', union_by_name=true)")
    c.execute(f"create view op as select * from read_parquet('{OBS}/performers/*.parquet', union_by_name=true)")
    c.execute(f"create view ov as select * from read_parquet('{OBS}/venues/*.parquet', union_by_name=true)")
    return c


def wilson(k: int, n: int, z: float = 1.96):
    if n == 0:
        return (float("nan"), float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (p, max(0.0, c - h), min(1.0, c + h))
