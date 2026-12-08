"""Eventbrite organizer page — tier 2 platform adapter (third-party listing linked from the venue site).

The organizer page https://www.eventbrite.com/o/<slug>-<id> loads its upcoming list from
`/api/organizer-profile/organizers/<id>/events/?page=N&pageSize=50` (public JSON; robots allows it for '*').
Shown per card: name, weekday/date + time, venue, "From $X" (minimum ticket price), sold-out / sales labels.
No lineup field: performers stay empty. Only events whose primary venue matches `venue_match` are kept.
config: organizer_id, organizer_url, venue_match (regex on primary_venue.name)
"""
from __future__ import annotations

import re

VERSION = 1
API = "https://www.eventbrite.com/api/organizer-profile/organizers/{oid}/events/"


def _num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def items_from(evs: list[dict], cfg: dict, source_url: str, fetched_at: str | None = None) -> list[dict]:
    out = []
    vm = re.compile(cfg["venue_match"], re.I) if cfg.get("venue_match") else None
    for e in evs:
        if e.get("is_online_event"):
            continue
        pv = e.get("primary_venue") or {}
        if vm and not vm.search(pv.get("name") or ""):
            continue
        ta = e.get("ticket_availability") or {}
        lo = _num((ta.get("minimum_ticket_price") or {}).get("major_value"))
        hi = _num((ta.get("maximum_ticket_price") or {}).get("major_value"))
        st = "cancelled" if e.get("is_cancelled") else ("sold out" if ta.get("is_sold_out") else None)
        url = (e.get("url") or "").split("?")[0]
        out.append({"title": (e.get("name") or "").strip(),
                    "start": f"{e['start_date']}T{e['start_time']}" if e.get("start_date") and e.get("start_time") else None,
                    "date": e.get("start_date"),
                    "time_text": "00:00" if (e.get("start_time") or "").startswith("00:00") else None,
                    "end": f"{e['end_date']}T{e['end_time']}" if e.get("end_date") and e.get("end_time")
                    and (e["end_date"], e["end_time"]) != (e.get("start_date"), e.get("start_time")) else None,
                    "source_event_id": e.get("id"), "event_url": url, "ticket_url": url,
                    "ticket_platform": "eventbrite",
                    "price_min": lo, "price_max": hi if hi is not None else lo,
                    "price_text": f"From ${lo:.2f}" if lo is not None else None,
                    "free": True if ta.get("is_free") else None, "currency": "USD" if lo is not None else None,
                    "status_text": st, "description": e.get("summary") or None,
                    "source_url": source_url, "fetched_at": fetched_at,
                    "extras": {k: v for k, v in {"sales_status": (e.get("event_sales_status") or {}).get("sales_status"),
                                                 "venue": pv.get("name")}.items() if v}})
    return out


def collect(ctx, cfg: dict) -> list[dict]:
    items, page = [], 1
    while page <= 20:
        j, p = ctx.get_json(API.format(oid=cfg["organizer_id"]), params={"page": page, "pageSize": 50})
        if not j:
            ctx.stats["errors"].append(f"eventbrite_org: no JSON page {page}")
            break
        items += items_from(j.get("events") or [], cfg, cfg.get("organizer_url") or p.url, p.fetched_at)
        if not j.get("hasMore"):
            break
        page += 1
    return items
