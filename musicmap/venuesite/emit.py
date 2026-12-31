"""Stage 4 — emit accepted venues' observations into the event pipeline as source `venue_site`.

Reads data/venuesites/observations/*.parquet (latest run per collector that passed acceptance, or every collector with
`--all`), keeps in-window observations, and writes the event pipeline's three observation tables:
  data/events/observations/{events,performers,venues}/venue_site.parquet
through musicmap.events.schema.build (same normalisation, scope tags and ids as every other source).
The venue side carries the registry's venue id (`source_venue_id`, key `vs:<venue_id>` in linking) plus the venue's
display name, address and pin, so linking can use it as a strong signal. Sub-source (the collector) and the
observation's provenance (tier, adapter, url_role, obs_id) go in `extras`.

  python -m musicmap.venuesite emit [--all]
"""
from __future__ import annotations

import json
import sys

import pandas as pd
import yaml

from ..events import schema
from .settings import CONFIG, DATA, ROOT, WINDOW_END, WINDOW_START

SOURCE = "venue_site"


def accepted_venues() -> set[str]:
    """Venue ids whose latest acceptance row says accepted (a collector may cover rooms that failed)."""
    fn = DATA / "acceptance.csv"
    if not fn.exists():
        return set()
    A = pd.read_csv(fn, dtype=str)
    return set(A.venue_id[A.verdict == "accepted"])


def accepted_collectors(include_all: bool = False) -> list[str]:
    ok = accepted_venues()
    out = []
    for f in sorted(CONFIG.glob("v_*.yaml")):
        cfg = yaml.safe_load(f.read_text())
        ids = {cfg["venue_id"], *(cfg.get("rooms") or {}).values()}
        if include_all or cfg.get("status") == "accepted" or ids & ok:
            out.append(cfg["venue_id"])
    return out


def latest_run(O: pd.DataFrame) -> pd.DataFrame:
    """Observations of the most recent run of the collector, plus past nights from earlier runs (VS9)."""
    if O.empty:
        return O
    O = O.sort_values("fetched_at")
    last = O.run_id.iloc[-1]
    L = O[O.run_id == last]
    # VS9 (2026-12-15): sites drop nights once they pass, so a later run no longer lists them. Nights before the
    # latest run's date keep their most recent earlier observation (same collector), unless the latest run has them.
    cut = str(pd.to_datetime(L.fetched_at.iloc[0]).date()) if L.fetched_at.notna().any() else None
    if cut is None:
        return L
    key = ["date", "start_local", "title"]
    P = O[(O.run_id != last) & (O.date.astype(str) < cut)]
    if "config_version" in O.columns:    # only runs under the same config (same filters and patterns)
        P = P[P.config_version.astype(str) == str(L.config_version.iloc[0])]
    P = P.drop_duplicates(key, keep="last")
    have = set(map(tuple, L[key].astype(str).values))
    P = P[[tuple(x) not in have for x in P[key].astype(str).values]]
    if "obs_id" in P.columns and len(P):
        P = P[~P.obs_id.isin(set(L.obs_id))].drop_duplicates("obs_id", keep="last")
    return pd.concat([L, P], ignore_index=True)


def emit(include_all: bool | None = None) -> pd.DataFrame:
    include_all = include_all if include_all is not None else ("--all" in sys.argv)
    D = pd.read_parquet(ROOT / "data/display/venue_display.parquet",
                        columns=["venue_id", "name", "address", "borough", "lat", "lon", "website"]).set_index("venue_id")
    evs, perfs, vens = [], [], []
    stats = {}
    for cid in accepted_collectors(include_all):
        fn = DATA / "observations" / f"{cid}.parquet"
        if not fn.exists():
            continue
        O = pd.read_parquet(fn)
        # in_window = inside the window set when the row was collected; the date test = inside the window set now. Both,
        # before picking the latest run, so each window is emitted from its own runs (December stays reproducible)
        O = O[(O.in_window == True) & O.date.astype(str).str[:10].between(WINDOW_START.isoformat(), WINDOW_END.isoformat())]  # noqa: E712
        O = latest_run(O)
        O = O[~O.extras.fillna("").str.contains('"check_only": true')]     # second sources are checks, not emitted
        if not include_all:
            O = O[O.venue_id.isin(accepted_venues())]       # VS0: only rooms that passed acceptance
        kept = 0
        O = O.astype(object).where(O.notna(), None)        # NaN -> None, so no 'nan' strings reach the event tables
        for o in O.itertuples(index=False):
            v = D.loc[o.venue_id] if o.venue_id in D.index else None
            start = f"{o.date}T{o.start_local}:00" if isinstance(o.start_local, str) else None
            if start and int(o.start_local[:2]) < 6:      # after-midnight set: the calendar day is the next one
                start = (pd.Timestamp(o.date) + pd.Timedelta(days=1)).strftime("%Y-%m-%d") + f"T{o.start_local}:00"
            # like every other source, `date` is the calendar day of the start; the dedupe files a set before 5 am under
            # the night before (it used to get the night here and moved it back a second day, 2026-12-16)
            evdate = start[:10] if start and start[11:13] < "05" else o.date
            ev = {"source_event_id": o.obs_id, "source_url": o.event_url or o.source_url, "fetch_method": f"venue_site:{o.adapter}",
                  "title": (getattr(o, "event_name", None) or o.title), "date": evdate, "start": start,
                  "doors": f"{o.date}T{o.doors_local}:00" if isinstance(o.doors_local, str) else None,
                  "end": None, "status": (None if o.status == "scheduled" and "eventrescheduled" in str(o.status_raw).lower() else
                             o.status_raw or (o.status if o.status not in (None, "scheduled") else None)),
                  "description": o.description_excerpt, "age": o.age_restriction or o.age_raw,
                  "ticket_url": o.ticket_url, "ticket_platform": o.ticket_platform,
                  "price_min": o.price_min, "price_max": o.price_max, "currency": o.currency,
                  "price_text": o.price_raw, "free": o.free, "fetched_at": o.fetched_at,
                  "extras": {"sub_source": f"{SOURCE}:{cid}", "venue_site_obs_id": o.obs_id, "tier": int(o.tier),
                             "adapter": o.adapter, "adapter_version": int(o.adapter_version),
                             "config_version": int(o.config_version), "url_role": o.url_role,
                             "end_local": o.end_local, "price_advance": o.price_advance, "price_door": o.price_door,
                             "page_url": o.source_url,
                             **{k: getattr(o, k, None) for k in ("title_raw", "event_type", "purchase_minimum")
                                if getattr(o, k, None)},
                             **({"purchase_minimum_parsed": json.loads(o.purchase_minimum_parsed)}
                                if getattr(o, "purchase_minimum_parsed", None) else {}),
                             **({"robots_disallowed": True} if isinstance(o.extras, str)
                                and '"robots_disallowed": true' in o.extras else {}),
                             **({"filter_tags": json.loads(o.extras)["filter_tags"]} if isinstance(o.extras, str)
                                and '"filter_tags"' in o.extras else {})}}
            plist, band = [], []
            for p in json.loads(o.performers) if isinstance(o.performers, str) else []:
                if p.get("role") == "band":       # sidemen of the leader's group: kept as line-up, not as acts
                    band.append({"name": p["name"], "instrument": p.get("instrument")})
                    continue
                links = p.get("links") or {}
                plist.append({"name": p["name"], "role_stated": None if p.get("role") in (None, "unknown") else p["role"],
                              "is_headline": p.get("role") == "headliner",
                              "website": links.get("website"), "socials": [u for k, u in links.items() if k != "website"],
                              "name_basis": "venue_site_lineup",
                              "external_ids": {"instrument": p["instrument"]} if p.get("instrument") else None})
            if band:
                ev["extras"]["band"] = band
            venue = {"id": o.venue_id, "url": None, "room": o.room,
                     "name": (v["name"] if v is not None and isinstance(v["name"], str) else None),
                     "address_raw": (v["address"] if v is not None else None),
                     "borough": (v["borough"] if v is not None else None),
                     "lat": (v["lat"] if v is not None else None), "lon": (v["lon"] if v is not None else None),
                     "website": (v["website"] if v is not None else None)}
            res, why = schema.build(SOURCE, "venue", ev, plist, venue, source_is_music=True)
            if res is None:
                stats.setdefault(cid, {}).setdefault("dropped_" + why.split(":")[0], 0)
                stats[cid]["dropped_" + why.split(":")[0]] += 1
                continue
            e, ps, vr, _priv = res
            evs.append(e)
            perfs += ps
            vens.append(vr)
            kept += 1
        stats.setdefault(cid, {})["kept"] = kept
    out = schema.OBS
    for name, rows, cols in (("events", evs, schema.EVENT_COLS), ("performers", perfs, schema.PERF_COLS),
                             ("venues", vens, schema.VENUE_COLS)):
        df = pd.DataFrame(rows, columns=cols)
        df.to_parquet(out / name / f"{SOURCE}.parquet", index=False)
    print("venue_site emit:", json.dumps(stats))
    (DATA / "emit_stats.json").write_text(json.dumps(stats, indent=1))
    return pd.DataFrame(evs)
