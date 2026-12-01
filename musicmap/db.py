"""DuckDB is a rebuilt artifact; the committed parquet files are the source of truth."""
from __future__ import annotations

import duckdb

from . import config

TABLES = {  # table -> (parquet file, select list mapping parquet -> schema columns)
    "venues": ("venues.parquet", "venue_id,name,aliases,address,zcta,bin,bbl,lat,lon,website,phone,email,"
                                  "CAST(socials AS JSON),is_active,created_at,updated_at"),
    "rooms": ("rooms.parquet", "room_id,venue_id,name,is_default,source_note"),
    "venue_source_ids": ("venue_source_ids.parquet", "source,source_id,venue_id,room_id,match_method,confidence,matched_at"),
    "artists": ("artists.parquet", "artist_id,name,name_norm,mbid,website,CAST(socials AS JSON),mb_score"),
    "events": ("events.parquet", "event_id,venue_id,room_id,event_day,title,doors_at,starts_at,ends_at,status,"
                                  "price_min,price_max,price_advance,price_door,is_free,ticket_url,age_restriction,"
                                  "description_excerpt,source_url,CAST(field_sources AS JSON),is_recurring,updated_at"),
    "event_artists": ("event_artists.parquet", "event_id,artist_id,billing_order"),
    "event_source_records": ("event_source_records.parquet", "record_id,event_id,source,source_tier,parser,source_url,"
                                                              "fetched_at,CAST(payload AS JSON)"),
    "venue_health": ("venue_health.parquet", "venue_id,checked_at,upcoming_events,parser_ok,flag,detail"),
    "walk_times": ("walk_times.parquet", "h3,venue_id,minutes"),
}


def rebuild() -> dict:
    if config.DB_PATH.exists():
        config.DB_PATH.unlink()
    con = duckdb.connect(str(config.DB_PATH))
    con.execute((config.ROOT / "musicmap" / "schema.sql").read_text())
    counts = {}
    for t, (f, sel) in TABLES.items():
        p = config.DATA / f
        if p.exists():
            con.execute(f"INSERT INTO {t} SELECT {sel} FROM read_parquet('{p}')")
            counts[t] = con.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
    con.close()
    return counts
