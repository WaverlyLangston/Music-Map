"""Wix sites: events from the page's `wix-warmup-data` JSON — tier 2 helper (side work, vet-venue-map-work;
rough draft, not vetted).

A Wix page renders its app data into <script id="wix-warmup-data" type="application/json"> before any script runs,
so one plain page fetch carries the list the visitor sees. Two shapes are read:
  mode: events  Wix Events app. Each event: {id, title, slug, status (3 = cancelled), description,
                scheduling.config {startDate, endDate (UTC ISO), timeZoneId, scheduleTbd}}; the event page is
                <site>/event-details/<slug> (some sites hide it; then the list page is the link).
  mode: cms     a Wix CMS collection shown by a repeater (The Iridium). config: date_field (a {"$date": UTC ISO}
                field), title_field, ticket_field (optional), link_field (optional; a site path such as
                "/Events/<title>/<date>"). Multi-night runs usually carry only their first night's date.
Times are converted from UTC to the event's own time zone (default America/New_York). Only what the page shows is
read: a long list that the site pages ("Load more") is cut at the first page.
"""
from __future__ import annotations

import json
import re
from datetime import datetime
from urllib.parse import urljoin
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup

from ..settings import WINDOW_END, WINDOW_START

VERSION = 1


def _txt(s) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s or "")).strip()


def warmup(body: str):
    s = BeautifulSoup(body, "lxml").find("script", id="wix-warmup-data")
    try:
        return json.loads(s.string) if s is not None and s.string else None
    except json.JSONDecodeError:
        return None


def _walk(o, hit, out):
    if isinstance(o, dict):
        if hit(o):
            out.append(o)
        for v in o.values():
            _walk(v, hit, out)
    elif isinstance(o, list):
        for v in o:
            _walk(v, hit, out)


def _local(iso: str | None, tz: str | None) -> datetime | None:
    if not iso:
        return None
    try:
        d = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    except ValueError:
        return None
    return d.astimezone(ZoneInfo(tz or "America/New_York")).replace(tzinfo=None)


def _item(title, st, en, sid, event_url, ticket_url, desc, status, source_url, fetched_at, extras):
    return {
        "title": title, "title_raw": title,
        "start": st.strftime("%Y-%m-%dT%H:%M:00"), "date": st.date().isoformat(), "time_text": st.strftime("%H:%M"),
        "doors": None, "end": en.strftime("%Y-%m-%dT%H:%M:00") if en and en > st else None,
        "source_event_id": sid, "event_url": event_url, "ticket_url": ticket_url, "ticket_platform": None,
        "performers": [], "performers_text": None, "billing_rule": False, "age_text": None,
        "status_text": status, "description": desc or None, "room": None,
        "source_url": source_url, "fetched_at": fetched_at, "extras": {k: v for k, v in extras.items() if v}}


def items_events(j, page_url: str, fetched_at: str | None) -> list[dict]:
    evs: list[dict] = []
    _walk(j, lambda o: "scheduling" in o and "title" in o and "id" in o, evs)
    out, seen = [], set()
    for e in evs:
        if e["id"] in seen:
            continue
        seen.add(e["id"])
        c = (e.get("scheduling") or {}).get("config") or {}
        if c.get("scheduleTbd"):
            continue
        st = _local(c.get("startDate"), c.get("timeZoneId"))
        if st is None or not (WINDOW_START <= st.date() <= WINDOW_END):
            continue
        en = _local(c.get("endDate"), c.get("timeZoneId"))
        hidden = (e.get("eventDisplaySettings") or {}).get("hideEventDetailsPage")
        url = None if hidden or not e.get("slug") else urljoin(page_url, f"/event-details/{e['slug']}")
        out.append(_item(_txt(e.get("title")), st, en, e["id"], url or page_url, None,
                         _txt(e.get("description"))[:600], "cancelled" if e.get("status") == 3 else None,
                         page_url, fetched_at, {"wix_event_slug": e.get("slug")}))
    return out


def items_cms(j, cfg: dict, page_url: str, fetched_at: str | None) -> list[dict]:
    df, tf = cfg.get("date_field", "eventStartDate"), cfg.get("title_field", "title")
    recs: list[dict] = []
    _walk(j, lambda o: isinstance(o.get(df), dict) and "$date" in o[df] and isinstance(o.get(tf), str), recs)
    out, seen = [], set()
    for r in recs:
        st = _local(r[df]["$date"], cfg.get("tz"))
        if st is None or not (WINDOW_START <= st.date() <= WINDOW_END):
            continue
        key = r.get("_id") or (r[tf], st)
        if key in seen:
            continue
        seen.add(key)
        link = r.get(cfg["link_field"]) if cfg.get("link_field") else None
        tk = r.get(cfg["ticket_field"]) if cfg.get("ticket_field") else None
        out.append(_item(_txt(r[tf]), st, None, r.get("_id") or f"{r[tf]}|{st:%Y-%m-%dT%H:%M}",
                         urljoin(page_url, link) if isinstance(link, str) and link else page_url,
                         tk if isinstance(tk, str) and tk.startswith("http") else None, None, None,
                         page_url, fetched_at,
                         {k: r.get(k) for k in (cfg.get("extra_fields") or []) if isinstance(r.get(k), str)}))
    return out


def collect(ctx, cfg: dict) -> list[dict]:
    items = []
    for url in cfg.get("urls") or []:
        p = ctx.get(url)
        if not p.ok:
            continue
        j = warmup(p.body)
        if j is None:
            ctx.stats["errors"].append(f"wix_warmup: no warmup data on {url}")
            continue
        got = items_cms(j, cfg, p.url, p.fetched_at) if cfg.get("mode") == "cms" else items_events(j, p.url,
                                                                                                    p.fetched_at)
        items += [g for g in got if g["source_event_id"] not in {i["source_event_id"] for i in items}]
    return items
