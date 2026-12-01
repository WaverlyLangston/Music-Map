"""Static JSON for the PWA (no backend). The page filters to 'next 24 hours' client-side,
so we ship ~3 days of events: the map still works if one daily refresh is missed."""
from __future__ import annotations

import json
from datetime import datetime, timedelta

import pandas as pd

from . import config

SHIP_DAYS = 3


def _iso(x):
    return None if x is None or pd.isna(x) else pd.Timestamp(x).tz_convert(config.TZ).isoformat()


def run() -> dict:
    out = config.WEB_DATA
    V = pd.read_parquet(config.DATA / "venues.parquet")
    RM = pd.read_parquet(config.DATA / "rooms.parquet")
    E = pd.read_parquet(config.DATA / "events.parquet")
    A = pd.read_parquet(config.DATA / "artists.parquet")
    EA = pd.read_parquet(config.DATA / "event_artists.parquet")
    W = pd.read_parquet(config.DATA / "walk_times.parquet")
    meta = pd.read_parquet(config.DATA / "event_meta.parquet") if (config.DATA / "event_meta.parquet").exists() else None
    now = datetime.now(config.TZ)
    E = E[(E["event_day"] >= (now - timedelta(hours=8)).date()) & (E["event_day"] <= (now + timedelta(days=SHIP_DAYS)).date())]
    if meta is not None:
        E = E.merge(meta[["event_id", "time_known"]], on="event_id", how="left")
    room_name = dict(zip(RM["room_id"], RM["name"]))
    art = EA.merge(A[["artist_id", "name", "website", "mbid"]], on="artist_id").sort_values("billing_order")
    art_by_ev = {k: g[["name", "website"]].to_dict("records") for k, g in art.groupby("event_id")}
    vidx = {v: i for i, v in enumerate(V["venue_id"])}
    venues = [{"id": v.venue_id, "name": v.name, "addr": (v.address or "").replace(", Manhattan, New York, NY, USA", ""),
               "lat": round(v.lat, 6), "lon": round(v.lon, 6), "web": v.website,
               "rooms": RM[RM["venue_id"] == v.venue_id]["name"].tolist() or None} for v in V.itertuples()]
    events = []
    for e in E.itertuples():
        if e.venue_id not in vidx:
            continue
        events.append({"v": vidx[e.venue_id], "day": str(e.event_day), "t": e.title,
                       "start": _iso(e.starts_at), "doors": _iso(e.doors_at), "end": _iso(e.ends_at),
                       "tk": bool(getattr(e, "time_known", True)) if not pd.isna(getattr(e, "time_known", True)) else False,
                       "status": e.status, "room": room_name.get(e.room_id),
                       "pmin": None if pd.isna(e.price_min) else e.price_min,
                       "pmax": None if pd.isna(e.price_max) else e.price_max,
                       "free": bool(e.is_free) if isinstance(e.is_free, (bool,)) else None,
                       "age": e.age_restriction, "tix": e.ticket_url, "src": e.source_url,
                       "artists": art_by_ev.get(e.event_id, [])})
    walk = {}
    for h, g in W.groupby("h3"):
        walk[h] = [[vidx[v], int(m)] for v, m in zip(g["venue_id"], g["minutes"]) if v in vidx]
    zctas = json.loads((config.REF / "pilot_zctas.geojson").read_text())
    for f in zctas["features"]:
        f["properties"] = {"zcta": f["properties"].get("modzcta")}
    (out / "venues.json").write_text(json.dumps(venues, separators=(",", ":")))
    (out / "events.json").write_text(json.dumps(events, separators=(",", ":"), default=str))
    (out / "walk.json").write_text(json.dumps(walk, separators=(",", ":")))
    (out / "pilot.geojson").write_text(json.dumps(zctas, separators=(",", ":")))
    m = {"generated_at": now.isoformat(), "venues": len(venues), "events": len(events), "cells": len(walk),
         "h3_res": config.H3_RES, "max_walk_min": config.MAX_WALK_MIN, "pilot_zctas": list(config.PILOT_ZCTAS)}
    (out / "meta.json").write_text(json.dumps(m))
    return m
