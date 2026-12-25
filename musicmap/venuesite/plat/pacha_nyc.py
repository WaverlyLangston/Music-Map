"""Pacha New York (pacha-nyc.com) — tier 1 venue reader (venue-specific round 2026-12-25; Waverly approved building it
despite the site's terms line on automated ticket access, 2026-12-25).

Discovery (duet, docs/venuesites/feed-discovery-2026-12-25.md): /events is a Next.js App Router page whose flight data
(`self.__next_f.push([1,"..."])` strings) holds every event object: event_id, name, slug (name-DD-MM-YYYY),
description, start_date (ISO, New York), date ("Fri, 26 Feb 2027 | 22:00 - 04:00"), artists/lineup, age, iframe
(Fourvenues ticket widget), status, iswaitlist, ticket and VIP option prices.
The reader decodes the flight strings and reads each object whose keys include event_id and start_date.
"""
from __future__ import annotations

import json
import re

VERSION = 3
PUSH_RX = re.compile(r'self\.__next_f\.push\(\[1,"((?:[^"\\]|\\.)*)"\]\)')


def event_objects(html: str) -> list[dict]:
    text = "".join(json.loads('"' + s + '"') for s in PUSH_RX.findall(html or ""))
    dec, out, seen = json.JSONDecoder(), [], set()
    for m in re.finditer(r'\{"event_id":', text):
        try:
            obj, _ = dec.raw_decode(text, m.start())
        except ValueError:
            continue
        if isinstance(obj, dict) and obj.get("start_date") and obj.get("event_id") not in seen:
            seen.add(obj["event_id"])
            out.append(obj)
    return out


def _names(v) -> list[str]:
    out = []
    for a in v or []:
        n = a.get("name") if isinstance(a, dict) else a if isinstance(a, str) else None
        if n and n.strip():
            out.append(n.strip())
    return out


def item_of(o: dict, page_url: str) -> dict:
    st = str(o.get("start_date"))
    m = re.match(r"(\d{4}-\d\d-\d\d)T(\d\d:\d\d)", st)
    acts = _names(o.get("lineup")) or _names(o.get("artists"))
    pr = o.get("prices") if isinstance(o.get("prices"), dict) else {}
    # v2: the site's own "BUY TICKETS FROM" (general access) and "BOOK BACKSTAGE FROM" (VIP) prices, no hidden fees;
    # a kind that is sold out is left out of the range
    prices = [pr.get(k) for k in ("general_access", "vip_experiences")
              if isinstance(pr.get(k), (int, float)) and pr.get(k) > 0 and not pr.get(k + "_sold_out")]
    all_out = bool(pr) and all(pr.get(k + "_sold_out") for k in ("general_access", "vip_experiences") if k in pr)
    status = str(o.get("status") or "").lower()
    return {"title": re.sub(r"\s+", " ", o.get("name") or "").strip(),
            "date": m.group(1) if m else None, "time_text": m.group(2) if m else None,
            "performers": acts or None,
            "price_min": min(prices) if prices else None, "price_max": max(prices) if prices else None,
            "currency": "USD" if prices else None, "price_text": (f"from ${min(prices):g}" if prices else None),
            "status_text": "sold out" if (o.get("iswaitlist") or "sold" in status or all_out) else ("cancelled" if "cancel" in status else None),
            "age_text": f"{o['age']}+" if isinstance(o.get("age"), int) else None,
            "event_url": f"https://pacha-nyc.com/event/{o['slug']}" if o.get("slug") else page_url,
            # v3: the event page's own BUY NOW (site checkout) is the buyer's route; the Fourvenues widget stays in extras
            "ticket_url": f"https://pacha-nyc.com/event/{o['slug']}" if o.get("slug") else None, "ticket_platform": "pacha",
            "source_event_id": o.get("event_id"),
            "extras": {"date_text": o.get("date"), "fourvenues": o.get("iframe"), "genres": o.get("music_genres")}}


def collect(ctx, cfg: dict) -> list[dict]:
    u = cfg.get("url", "https://pacha-nyc.com/events")
    p = ctx.get(u)
    if not p.ok:
        ctx.stats["errors"].append(f"pacha_nyc: {p.status} {u}")
        return []
    items = []
    for o in event_objects(p.body):
        it = item_of(o, p.url)
        if it["title"] and it["date"]:
            it.update(source_url=p.url, fetched_at=p.fetched_at)
            items.append(it)
    if not items:
        ctx.stats["errors"].append("pacha_nyc: no event objects in the page data")
    return items
