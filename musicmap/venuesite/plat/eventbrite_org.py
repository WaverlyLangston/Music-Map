"""Eventbrite organizer page — tier 2 platform adapter (third-party listing linked from the venue site).

The organizer page https://www.eventbrite.com/o/<slug>-<id> loads its upcoming list from
`/api/organizer-profile/organizers/<id>/events/?page=N&pageSize=50` (public JSON; robots allows it for '*').
Shown per card: name, weekday/date + time, venue, "From $X" (minimum ticket price), sold-out / sales labels.
No lineup field: performers stay empty. Only events whose primary venue matches `venue_match` are kept.
config: organizer_id, organizer_url, venue_match (regex on primary_venue.name), exclude_title (regex: listings the
title places elsewhere, e.g. "AT GROOVE"), charge_from_page (true: a $0 minimum is a reservation; read the event
page for the stated charge, e.g. "$15 Music Charge + 2 Item Minimum").
v2: a $0 minimum never means free by itself; sold out also from event_sales_status.
v4: with charge_from_page every in-window event page is read for the purchase minimum too.
"""
from __future__ import annotations

import re

VERSION = 6
API = "https://www.eventbrite.com/api/organizer-profile/organizers/{oid}/events/"


def _num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def items_from(evs: list[dict], cfg: dict, source_url: str, fetched_at: str | None = None) -> list[dict]:
    out = []
    vm = re.compile(cfg["venue_match"], re.I) if cfg.get("venue_match") else None
    xm = re.compile(cfg["exclude_title"], re.I) if cfg.get("exclude_title") else None
    for e in evs:
        if e.get("is_online_event"):
            continue
        pv = e.get("primary_venue") or {}
        if vm and not vm.search(pv.get("name") or ""):
            continue
        if xm and xm.search(e.get("name") or ""):
            continue
        ta = e.get("ticket_availability") or {}
        lo = _num((ta.get("minimum_ticket_price") or {}).get("major_value"))
        hi = _num((ta.get("maximum_ticket_price") or {}).get("major_value"))
        sales = (e.get("event_sales_status") or {}).get("sales_status") or ""
        st = "cancelled" if e.get("is_cancelled") else (
            "sold out" if ta.get("is_sold_out") or sales == "sold_out" else None)
        zero = lo == 0 and not (hi or 0) > 0
        ptxt = None if zero else (f"From ${lo:.2f}" if lo is not None else None)
        url = (e.get("url") or "").split("?")[0]
        out.append({"title": (e.get("name") or "").strip(),
                    "start": f"{e['start_date']}T{e['start_time']}" if e.get("start_date") and e.get("start_time") else None,
                    "date": e.get("start_date"),
                    "time_text": "00:00" if (e.get("start_time") or "").startswith("00:00") else None,
                    "end": f"{e['end_date']}T{e['end_time']}" if e.get("end_date") and e.get("end_time")
                    and (e["end_date"], e["end_time"]) != (e.get("start_date"), e.get("start_time")) else None,
                    "source_event_id": e.get("id"), "event_url": url, "ticket_url": url,
                    "ticket_platform": "eventbrite",
                    "price_min": None if zero else lo, "price_max": None if zero else (hi if hi is not None else lo),
                    "price_text": ptxt,
                    "free": True if (ta.get("is_free") and not cfg.get("charge_from_page")) else None,
                    "currency": "USD" if (lo is not None and not zero) else None,
                    "status_text": st, "description": e.get("summary") or None,
                    "_listed_free": bool(ta.get("is_free")),
                    "source_url": source_url, "fetched_at": fetched_at,
                    "extras": {k: v for k, v in {"sales_status": (e.get("event_sales_status") or {}).get("sales_status"),
                                                 "venue": pv.get("name")}.items() if v}})
    return out


CHARGE_RX = re.compile(r"\$\s?\d+(?:\.\d\d)?\s*(?:music charge|cover(?: charge)?|admission)[^.<\n\"\\{}]{0,140}", re.I)


FREE_RX = re.compile(r"\bfree (?:with|w/) rsvp\b|\bfree admission\b|\bfree entry\b|\bno cover(?: charge)?\b|"
                     r"\ba free (?:club night|show|party|event|concert|night)\b|\bfree to attend\b", re.I)
DOORS_RX = re.compile(r"\b(\d{1,2}(?::\d\d)?\s*[ap]m)\s*doors\b|\bdoors(?:\s+open)?(?:\s+at)?\s*:?\s*(\d{1,2}(?::\d\d)?\s*[ap]m)",
                      re.I)


def page_charge(html: str) -> str | None:
    m = CHARGE_RX.search(re.sub(r"<[^>]+>", " ", html or ""))
    return re.sub(r"\s+", " ", m.group(0)).strip() if m else None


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
    if cfg.get("charge_from_page"):
        # v4: every in-window event page is read once (24 h cache): the stated charge when the list has no price,
        # and the purchase minimum the page states ("Please Note: Two item minimum per attendee")
        from ..adapters import in_window_guess
        from ..extract import purchase_minimum_of
        for it in items:
            if not it.get("event_url") or not in_window_guess(it):
                continue
            q = ctx.get(it["event_url"], max_age_h=24)
            if not q.ok:
                continue
            ch = page_charge(q.body)
            if ch and not it.get("price_text"):
                it["price_text"] = ch
            txt = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", q.body or ""))
            it["minimum_text"] = purchase_minimum_of(ch, txt)[0]
            if not it.get("price_text"):
                fm = FREE_RX.search(txt)
                if fm:
                    it["price_text"], it["free"] = fm.group(0), True
            if not it.get("price_text") and it.get("_listed_free"):
                # v6: listed 'Free' and the page states no charge: free
                it["price_text"], it["free"] = "Free", True
            dm = DOORS_RX.search(txt)
            if dm:
                it["doors_text"] = dm.group(1) or dm.group(2)
    for it in items:
        it.pop("_listed_free", None)
    return items
