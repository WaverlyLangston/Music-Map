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
v7 (genre round, opt-in `series: true`): a listing whose page says "isSeries":true stands for every date of the
series; the dates come from the public series list /api/v3/series/<id>/events/ (one row per date, its own event
url and price). Off for every other organizer until each is re-checked.
v8 (opt-in `charge_days: true`): a page charge stated for named weekdays applies only on those days (holiday Sundays: price left blank).
v9 (opt-in `price_for_sale: true`): the price range comes from the ticket classes on sale now
(/api/v3/events/<id>/ticket_classes/for_sale/, public): the list minimum still counts a cheaper tier that has sold out,
while the event page shows buyers only what they can buy. All-in total per class; no class on sale leaves the list price.
"""
from __future__ import annotations

import re

from ..tagging import set_aside

VERSION = 9
API = "https://www.eventbrite.com/api/organizer-profile/organizers/{oid}/events/"
SERIES_API = "https://www.eventbrite.com/api/v3/series/{sid}/events/"
TC_API = "https://www.eventbrite.com/api/v3/events/{eid}/ticket_classes/for_sale/"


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
        m = xm.search(e.get("name") or "") if xm else None
        if m:
            set_aside(out[-1], "exclude_title", m.group(0))
    return out


def _total(tc: dict) -> float | None:
    for v in tc.get("variants") or []:
        t = _num((v.get("total_cost") or {}).get("major_value"))
        if t is not None:
            return t
    parts = [_num((tc.get(k) or {}).get("major_value")) for k in ("cost", "fee", "tax")]
    return round(sum(x for x in parts if x is not None), 2) if parts[0] is not None else None


def for_sale_range(j: dict) -> tuple[float, float] | None:
    """v9: (min, max) all-in price over the ticket classes on sale now; None when none is on sale."""
    tot = [_total(tc) for tc in (j or {}).get("ticket_classes") or []
           if (tc.get("on_sale_status") or "AVAILABLE") == "AVAILABLE" and not tc.get("donation")]
    tot = [t for t in tot if t is not None]
    return (min(tot), max(tot)) if tot else None


CHARGE_RX = re.compile(r"\$\s?\d+(?:\.\d\d)?\s*(?:music charge|cover(?: charge)?|admission)[^.<\n\"\\{}]{0,140}", re.I)


FREE_RX = re.compile(r"\bfree (?:with|w/) rsvp\b|\bfree admission\b|\bfree entry\b|\bno cover(?: charge)?\b|"
                     r"\ba free (?:club night|show|party|event|concert|night)\b|\bfree to attend\b", re.I)
DOORS_RX = re.compile(r"\b(\d{1,2}(?::\d\d)?\s*[ap]m)\s*doors\b|\bdoors(?:\s+open)?(?:\s+at)?\s*:?\s*(\d{1,2}(?::\d\d)?\s*[ap]m)",
                      re.I)


DAYS = ["mondays", "tuesdays", "wednesdays", "thursdays", "fridays", "saturdays", "sundays"]
HOLIDAY_EVE = {"2027-01-17", "2027-02-14", "2027-05-30", "2027-07-04", "2027-09-05", "2027-10-10", "2027-11-07"}  # Sundays before a Monday holiday


def charge_applies(charge: str, date: str | None) -> bool | None:
    """v8 (genre round): a charge stated for named days ("$10 music charge Fridays, Saturdays, and holiday Sundays")
    applies only on those days. -> True / False, or None when it can't be told (a holiday Sunday)."""
    low = (charge or "").lower()
    named = [d for d in DAYS if re.search(rf"\b{d}\b", low)]
    if not named or not date:
        return True
    from datetime import date as _d
    wd = DAYS[_d.fromisoformat(date[:10]).weekday()]
    if re.search(rf"\bholiday {wd}\b", low) and not re.search(rf"(?<!holiday )\b{wd}\b", low):
        return None if date[:10] in HOLIDAY_EVE else False
    return wd in named


def page_charge(html: str) -> str | None:
    m = CHARGE_RX.search(re.sub(r"<[^>]+>", " ", html or ""))
    return re.sub(r"\s+", " ", m.group(0)).strip() if m else None


def _series_child(e: dict, parent: dict) -> dict:
    """A v3 series child event in the organizer-list shape that items_from reads."""
    st, en = (e.get("start") or {}).get("local") or "", (e.get("end") or {}).get("local") or ""
    return {"id": e.get("id"), "name": (e.get("name") or {}).get("text") or parent.get("title"),
            "start_date": st[:10] or None, "start_time": st[11:16] or None,
            "end_date": en[:10] or None, "end_time": en[11:16] or None, "url": e.get("url"),
            "is_cancelled": (e.get("status") or "") in ("canceled", "cancelled"),
            "is_online_event": bool(e.get("online_event")),
            "primary_venue": {"name": (parent.get("extras") or {}).get("venue")},
            "ticket_availability": e.get("ticket_availability") or {}}


def expand_series(ctx, cfg: dict, items: list[dict]) -> list[dict]:
    out, seen = [], set()
    for it in items:
        q = ctx.get(it["event_url"], max_age_h=24) if it.get("event_url") else None
        body = q.body if q is not None and q.ok else ""
        sid = re.search(r'"seriesId":"(\d+)"', body) if re.search(r'"isSeries":true', body) else None
        if not sid:
            out.append(it)
            continue
        sid = sid.group(1)
        if sid in seen:              # another listing of a series already expanded
            continue
        seen.add(sid)
        kids, cont = [], None
        for _ in range(10):
            params = {"time_filter": "current_future", "expand": "ticket_availability", "page_size": 50}
            if cont:
                params["continuation"] = cont
            j, _p = ctx.get_json(SERIES_API.format(sid=sid), params=params)
            if not j:
                break
            kids += j.get("events") or []
            pg = j.get("pagination") or {}
            cont = pg.get("continuation")
            if not (pg.get("has_more_items") and cont):
                break
        new = items_from([_series_child(e, it) for e in kids], {**cfg, "venue_match": None}, it.get("source_url"),
                         it.get("fetched_at"))
        if not new:
            out.append(it)
            continue
        for n in new:
            n["extras"] = {**(n.get("extras") or {}), "series_id": sid, "venue": (it.get("extras") or {}).get("venue")}
        ctx.stats.setdefault("series_expanded", {})[sid] = len(new)
        out += new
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
    if cfg.get("series"):
        items = expand_series(ctx, cfg, items)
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
            ok = charge_applies(ch, it.get("date")) if ch and cfg.get("charge_days") else True
            if ch and ok is False:
                ch = None                           # v8: the charge is for other days of the week
            if ch and ok is None:
                it["_price_unsure"] = True          # a holiday Sunday: leave the price blank
                ch = None
            if ch and not it.get("price_text"):
                it["price_text"] = ch
            txt = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", q.body or ""))
            it["minimum_text"] = purchase_minimum_of(ch, txt)[0]
            if not it.get("price_text"):
                fm = FREE_RX.search(txt)
                if fm:
                    it["price_text"], it["free"] = fm.group(0), True
            if not it.get("price_text") and it.get("_listed_free") and not it.get("_price_unsure"):
                # v6: listed 'Free' and the page states no charge: free
                it["price_text"], it["free"] = "Free", True
            dm = DOORS_RX.search(txt)
            if dm:
                it["doors_text"] = dm.group(1) or dm.group(2)
    if cfg.get("price_for_sale"):
        from ..adapters import in_window_guess
        for it in items:
            if not it.get("source_event_id") or it.get("price_min") is None or not in_window_guess(it):
                continue
            j, _p = ctx.get_json(TC_API.format(eid=it["source_event_id"]))
            r = for_sale_range(j) if isinstance(j, dict) else None
            if r and r != (it.get("price_min"), it.get("price_max")):
                it["extras"] = {**(it.get("extras") or {}), "list_price_min": it.get("price_min")}
                it["price_min"], it["price_max"] = r
                it["price_text"] = f"${r[0]:.2f}" if r[0] == r[1] else f"From ${r[0]:.2f}"
    for it in items:
        it.pop("_listed_free", None)
        it.pop("_price_unsure", None)
    return items
