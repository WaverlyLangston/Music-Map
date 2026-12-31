"""Spektrix ticketing — tier 2 platform adapter (side work, vet-venue-map-work; rough draft, not vetted).

Venues on Spektrix (Symphony Space, Irish Repertory Theatre) draw their listings in the browser from Spektrix's public
API, which needs no key or sign-in:
  https://system.spektrix.com/<client>/api/v3/instances?startFrom=YYYY-MM-DD&startTo=YYYY-MM-DD
    -> [ {id, event {id}, start (venue wall clock), cancelled, isOnSale, attribute_* ...}, ... ]
  https://system.spektrix.com/<client>/api/v3/events/<event id>  (or /events for every event the client ever sold)
    -> {id, name, description, duration (minutes), webUrl, attribute_Genre, attribute_IsRentalEvent, ...}
The client name is the `client-name` attribute on the site's spektrix web components. Instance attributes include the
venue's internal sales and budget fields; this reader reads none of them. One show per event and start time (some
events list the same performance twice, e.g. in person and streamed).
config: client; page_url (the venue's own events page, used as source_url); include_genre (regex on
        attribute_Genre / attribute_EventType, e.g. '^music$'); exclude_title_all is applied later by collect.py
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta

from ..tagging import set_aside
from ..settings import WINDOW_END, WINDOW_START

VERSION = 1
API = "https://system.spektrix.com/{client}/api/v3"


def _txt(s) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s or "")).strip()


def items_from(instances: list[dict], events: dict, cfg: dict, source_url: str, fetched_at: str | None) -> list[dict]:
    rx = re.compile(cfg["include_genre"], re.I) if cfg.get("include_genre") else None
    out, seen = [], set()
    for i in instances:
        eid = (i.get("event") or {}).get("id")
        e = events.get(eid) or {}
        try:
            st = datetime.fromisoformat((i.get("start") or "")[:19])
        except ValueError:
            continue
        if not (WINDOW_START <= st.date() <= WINDOW_END):
            continue
        key = (eid, st)
        if key in seen:
            continue
        seen.add(key)
        genre = e.get("attribute_Genre") or e.get("attribute_EventType") or ""
        title = _txt(e.get("attribute_WebsiteTitle") or e.get("name"))
        if not title:
            continue
        try:
            dur = int(e.get("duration") or 0)
        except (TypeError, ValueError):
            dur = 0
        web = e.get("webUrl") or None
        out.append({
            "title": title, "title_raw": _txt(e.get("name")) or title,
            "start": st.strftime("%Y-%m-%dT%H:%M:00"), "date": st.date().isoformat(),
            "time_text": st.strftime("%H:%M"), "doors": None,
            "end": (st + timedelta(minutes=dur)).strftime("%Y-%m-%dT%H:%M:00") if dur else None,
            "source_event_id": i.get("id"), "event_url": web if web and web.startswith("http") else None,
            "ticket_url": None, "ticket_platform": "spektrix",
            "performers": [], "performers_text": None, "billing_rule": False, "age_text": None,
            "status_text": "cancelled" if i.get("cancelled") else None,
            "description": _txt(e.get("description"))[:600] or None, "room": None,
            "source_url": source_url, "fetched_at": fetched_at,
            "extras": {k: v for k, v in {
                "spektrix_client": cfg["client"], "spektrix_event_id": eid, "genre": genre or None,
                "rental_event": str(e.get("attribute_IsRentalEvent")).lower() == "true" or None,
                "presenter": e.get("attribute_Presenter") or None}.items() if v}})
        if rx and not rx.search(genre):
            set_aside(out[-1], "include_genre", genre)
    return out


def collect(ctx, cfg: dict) -> list[dict]:
    base = API.format(client=cfg["client"])
    url = f"{base}/instances?startFrom={WINDOW_START.isoformat()}&startTo={(WINDOW_END + timedelta(days=1)).isoformat()}"
    inst, p = ctx.get_json(url, max_age_h=6)
    if not isinstance(inst, list):
        ctx.stats["errors"].append(f"spektrix: no instances for {cfg['client']} ({p.status})")
        return []
    fetched_at = p.fetched_at
    events: dict = {}
    for eid in dict.fromkeys((i.get("event") or {}).get("id") for i in inst):
        if not eid:
            continue
        e, _ = ctx.get_json(f"{base}/events/{eid}", max_age_h=24)
        if isinstance(e, dict) and e.get("id"):
            events[eid] = e
    missing = {(i.get("event") or {}).get("id") for i in inst} - set(events) - {None}
    if missing:            # one request for the whole event list instead of one per event
        allev, _ = ctx.get_json(f"{base}/events", max_age_h=24)
        for e in allev or []:
            if e.get("id") in missing:
                events[e["id"]] = e
    return items_from(inst, events, cfg, cfg.get("page_url") or url, fetched_at)
