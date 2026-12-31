"""Elsewhere (elsewhere.club/events) — tier 4. The calendar's page data (`__NEXT_DATA__`) lists 36 events a page
(`?page=N`, `hasNextPage`): name, artists, rooms, start_date (UTC), age, sold_out, Eventbrite link, address.
* The event page labels the time "Doors", so it is kept as doors; no start time is claimed.
* "Elsewhere presents" shows at other rooms (99 Scott, Knockdown Center) have another address and are left out.
* The price comes from the event page's ticket tiers (`total`, fees included). Club nights show none there; the list's
  `representative_ticket_price` mixes face value and totals, so it stays in extras only.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from ..settings import WINDOW_END

URL = "https://www.elsewhere.club/events"
HOME = re.compile(r"\b599\s+johnson\b", re.I)
NY = ZoneInfo("America/New_York")
MAX_PAGES = 12


def page_events(html: str) -> tuple[list[dict], bool]:
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html or "", re.S)
    d = (((json.loads(m.group(1)).get("props") or {}).get("pageProps") or {}).get("initialEventData") or {}) if m else {}
    return d.get("events") or [], bool(d.get("hasNextPage"))


def _names(v) -> list[str]:
    return [n for n in ((x.get("name") or x.get("title")) if isinstance(x, dict) else x for x in v or []) if n]


def items_from(events: list[dict], page_url: str, fetched_at: str | None = None) -> list[dict]:
    out = []
    for e in events:
        rooms = _names(e.get("venues"))
        if not HOME.search(e.get("address") or "") or not e.get("start_date") or e.get("status") not in (None, "visible"):
            continue
        t = datetime.fromisoformat(e["start_date"].replace("Z", "+00:00")).astimezone(NY)
        night = (t - timedelta(hours=6)).date().isoformat()          # a start before 6 am is the previous night's
        arts = _names(e.get("artists"))
        cents = e.get("representative_ticket_price")
        out.append({
            "title": (e.get("name") or "").strip(), "date": night, "doors": t.strftime("%Y-%m-%dT%H:%M:%S"),
            "source_event_id": str(e.get("id")), "event_url": f"{URL}/{e.get('slug') or e.get('id')}",
            "ticket_url": e.get("ticket_url"), "ticket_platform": e.get("provider"),
            "performers": [{"name": a, "act_list": True} for a in arts], "age_text": e.get("age_restriction"),
            "status_text": "sold out" if e.get("sold_out") else None, "room": " / ".join(rooms) or None,
            "source_url": page_url, "fetched_at": fetched_at,
            "extras": {k: v for k, v in {"type": e.get("type"), "representative_ticket_price": cents,
                                         "presented_by": e.get("presented_by")}.items() if v}})
    return out


def price_of(tiers: list) -> str | None:
    """What a buyer pays: the tiers' totals, fees included, as the event page shows ('$20.87 total')."""
    t = sorted({x["total"] / 100 for x in tiers if isinstance(x, dict) and isinstance(x.get("total"), (int, float))})
    f = lambda v: f"${v:.2f}".replace(".00", "")  # noqa: E731
    return None if not t else f(t[0]) if len(t) == 1 else f"{f(t[0])}-{f(t[-1])}"


def find_key(d, key):
    """First non-empty list under `key` anywhere in the page data."""
    if isinstance(d, dict):
        if isinstance(d.get(key), list) and d[key]:
            return d[key]
        d = list(d.values())
    if isinstance(d, list):
        for x in d:
            got = find_key(x, key)
            if got:
                return got
    return None


def collect(ctx, cfg: dict) -> list[dict]:
    items = []
    for page in range(1, MAX_PAGES + 1):
        p = ctx.get(URL if page == 1 else f"{URL}?page={page}")
        if not p.ok:
            ctx.stats["errors"].append(f"elsewhere: page {page} -> {p.status}")
            break
        evs, more = page_events(p.body)
        items += items_from(evs, p.url, p.fetched_at)
        if not evs or not more or min(e.get("start_date") or "" for e in evs)[:10] > WINDOW_END.isoformat():
            break
    for it in items:                       # event pages: ticket tiers with their prices
        if it["date"] > WINDOW_END.isoformat():
            continue
        p = ctx.get(it["event_url"])
        m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', p.body or "", re.S) if p.ok else None
        tk = find_key(json.loads(m.group(1)), "tickets") if m else None
        if tk:
            it["price_text"] = price_of(tk)
    return items
