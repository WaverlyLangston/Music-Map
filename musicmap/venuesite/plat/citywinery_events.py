"""City Winery events API (vivenu ticketing) — tier 1 venue reader (genre round 2026-12-23; City Winery NYC).

citywinery.com/<city>/events renders its list from `https://awsapi.citywinery.com/events?location=<City Name>`
(public JSON: data.event_data, 16 per call, data.total_events; `skip=N` pages). Per event: name, start/end (UTC),
locationName (the room: "Main Stage, City Winery NYC", "The Loft at City Winery NYC"; other venues of the same city,
e.g. City Vineyard, come in the same list), seoSettings.tags and attributes (primary_genre, stage), startingPrice,
saleStatus (onSale / soldOut), showStartTime, url (vivenu slug: tickets.citywinery.com/event/<url>).
config: location (e.g. "New York City"); rooms (regex on locationName: rows that don't match are another venue);
        exclude_genres (regex on primary_genre / secondary_genre; on tags only without a primary genre); max_pages (default 25).
"""
from __future__ import annotations

import re
from datetime import datetime
from zoneinfo import ZoneInfo

from ..tagging import set_aside

VERSION = 2
API = "https://awsapi.citywinery.com/events"
TICKETS = "https://tickets.citywinery.com/event/"
NY = ZoneInfo("America/New_York")


def _local(iso: str | None) -> str | None:
    if not iso:
        return None
    try:
        t = datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(NY)
    except ValueError:
        return None
    return t.strftime("%Y-%m-%dT%H:%M%z")[:-2] + ":" + t.strftime("%z")[-2:]


def items_from(evs: list[dict], cfg: dict, source_url: str, fetched_at: str | None = None) -> list[dict]:
    rm = re.compile(cfg["rooms"], re.I) if cfg.get("rooms") else None
    xg = re.compile(cfg["exclude_genres"], re.I) if cfg.get("exclude_genres") else None
    out = []
    for e in evs:
        room = e.get("locationName") or ""
        if rm and not rm.search(room):
            continue
        at = e.get("attributes") or {}
        tags = [t for t in ((e.get("seoSettings") or {}).get("tags") or []) if isinstance(t, str)]
        genres = [g for g in [at.get("primary_genre")] + [v for k, v in at.items() if k.startswith("genre_")] if g]
        # v2 (checker): the site's genre fields decide (a Comedy tag sat on an R&B singer's shows); tags only when
        # the event has no primary genre
        gf = [at.get("primary_genre"), at.get("secondary_genre")]
        hit = next((g for g in gf + ([] if at.get("primary_genre") else tags) if xg and xg.search(g or "")), None)
        st = _local(e.get("start"))
        if not st or not e.get("name"):
            continue
        timed = e.get("showStartTime", True) is not False
        p = e.get("startingPrice")
        p = float(p) if isinstance(p, (int, float)) else None
        url = TICKETS + e["url"] if e.get("url") else None
        out.append({"title": re.sub(r"\s+", " ", e["name"]).strip(),
                    "start": st if timed else None, "date": st[:10],
                    "end": _local(e.get("end")) if e.get("showEndTime") else None,
                    "room": re.sub(r"\s*(?:,|at)\s*City Winery.*$", "", room, flags=re.I).strip() or None,
                    "price_min": p if p else None, "price_text": f"From ${p:.2f}" if p else None,
                    "free": None, "currency": "USD" if p else None,
                    "status_text": "sold out" if e.get("saleStatus") == "soldOut" else (
                        "cancelled" if e.get("saleStatus") in ("cancelled", "canceled") else None),
                    "source_event_id": e.get("_id"), "event_url": url, "ticket_url": url, "ticket_platform": "vivenu",
                    "source_url": source_url, "fetched_at": fetched_at,
                    "extras": {k: v for k, v in {"genres": genres or None, "tags": tags or None,
                                                 "sale_status": e.get("saleStatus")}.items() if v}})
        if hit:
            set_aside(out[-1], "exclude_genres", hit)
    return out


def collect(ctx, cfg: dict) -> list[dict]:
    items, skip, total = [], 0, None
    for _ in range(int(cfg.get("max_pages", 25))):
        j, p = ctx.get_json(API, params={"location": cfg["location"], "skip": skip})
        d = (j or {}).get("data") if isinstance(j, dict) else None
        evs = (d or {}).get("event_data") or []
        if not evs:
            if j is None:
                ctx.stats["errors"].append(f"citywinery_events: no JSON at skip={skip}")
            break
        total = (d or {}).get("total_events") or total
        items += items_from(evs, cfg, p.url, p.fetched_at)
        skip += len(evs)
        if total and skip >= total:
            break
    return items
