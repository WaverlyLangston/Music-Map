"""Inffuse "Events Calendar" (Wix app, plugin.eventscalendar.co) — tier 2 platform module.

The Wix widget is a mirror: its data calls name the feeds it shows. The broker serves each feed as JSON:
  https://broker.eventscalendar.co/api/<google|eventbrite>/next?count=800&from=<ms>&user=<user>&project=<proj>
      &calendar=<feed id>&options=undefined
(the ids are in the widget's own requests; no Wix token is needed). Events: title, description, start_time /
end_time (ISO with offset), event_link / tickets_link, allday. A plain Eventbrite organizer is better read with
`eventbrite_org` (prices, sold out); this module is for feeds only the widget exposes (e.g. a Google Calendar whose
public iCal is closed).
config: user, project, feeds: [{type: google|eventbrite, calendar: <id>}], price_from_description (bool),
eventbrite_series (bool, v4)

v4 (2026-12-22, vet-venue-map-work, opt-in `eventbrite_series: true`): a weekly night whose ticket link is an
Eventbrite series page (the page says "isSeries":true, "seriesId") shares one link across every date, so the link
check reads it as "another date". Each such night takes instead the link of the series date that falls on its own
day, from the public series list /api/v3/series/<id>/events/ (one row per date, its own event page). A short
organizer link (https://<name>.eventbrite.com) that opens a series page is read the same way. A night with no
series date on its own day drops the link (the series page is for other dates, e.g. a series that ended
before that night); a night with more than one series date that day keeps its link.
"""
from __future__ import annotations

import re
from datetime import datetime, time, timezone

from ..settings import WINDOW_END, WINDOW_START

VERSION = 4
BROKER = "https://broker.eventscalendar.co/api/{type}/next"


def items_from(evs: list[dict], src: str, fetched_at: str | None, price_from_description: bool = False) -> list[dict]:
    from .squarespace_events import html_lines, price_line
    out = []
    for e in evs:
        if e.get("allday"):
            continue
        desc = e.get("description") or ""
        it = {"title": (e.get("title") or "").strip(), "start": e.get("start_time"), "end": e.get("end_time"),
              "description": desc, "source_event_id": e.get("id"), "source_url": src, "fetched_at": fetched_at,
              "event_url": e.get("event_link") or None, "ticket_url": e.get("tickets_link") or None,
              "room": None}
        if price_from_description:
            # v3 (2026-12-21): a title that ends '- FREE' / '| Free!' also states the price
            free_rx = r"\bno cover\b|\(free!?\)|[-|]\s*free!?\s*$"
            pl = price_line([ln for ln in [it["title"]] if re.search(r"no cover|\$\d|" + free_rx, ln, re.I)]
                            + html_lines(desc))
            if pl:
                it["price_text"] = pl
                if re.search(free_rx + r"|\bfree (?:show|to the public)\b", pl, re.I) and not re.search(r"\$\s?\d", pl):
                    it["free"] = True
        # v2 (round 2): an Eventbrite link given in the description ("Tix ... : https://X.eventbrite.com") is the
        # event's ticket link
        if not it["ticket_url"]:
            m = re.search(r"https?://[\w.-]*eventbrite\.com[^\s\"'<>]*", desc)
            if m:
                # v3: a Google Calendar redirect ('google.com/url?q=<link>&sa=D&...') wraps the link; cut its tail
                u = re.split(r"&(?:amp;)?(?:sa|source|usd|usg|ust)=", m.group(0))[0]
                it["ticket_url"] = u.rstrip(".,)")
                it["ticket_platform"] = "eventbrite"
        out.append(it)
    return out


SERIES_API = "https://www.eventbrite.com/api/v3/series/{sid}/events/"
_EB_LINK = re.compile(r"^https?://(?:[\w-]+\.)?eventbrite\.com(?:[/?]|$)", re.I)


def _series_dates(ctx, sid: str) -> dict[str, list[str]]:
    """date (YYYY-MM-DD, local) -> event urls of that series' dates."""
    out, cont = {}, None
    for _ in range(10):
        params = {"time_filter": "current_future", "page_size": 50}
        if cont:
            params["continuation"] = cont
        j, _p = ctx.get_json(SERIES_API.format(sid=sid), params=params)
        if not isinstance(j, dict):
            break
        for e in j.get("events") or []:
            st = ((e.get("start") or {}).get("local") or "")[:10]
            if st and e.get("url") and (e.get("status") or "") not in ("canceled", "cancelled"):
                out.setdefault(st, []).append(e["url"])
        pg = j.get("pagination") or {}
        cont = pg.get("continuation")
        if not (pg.get("has_more_items") and cont):
            break
    return out


def series_links(ctx, items: list[dict]) -> list[dict]:
    page_sid, sid_dates = {}, {}
    stats = ctx.stats.setdefault("series_links", {"resolved": 0, "kept": 0})
    for it in items:
        u = it.get("ticket_url")
        if not u or not _EB_LINK.match(u) or not it.get("start"):
            continue
        if u not in page_sid:
            q = ctx.get(u, max_age_h=24)
            body = q.body if q is not None and q.ok else ""
            m = re.search(r'"seriesId":"(\d+)"', body) if re.search(r'"isSeries":true', body) else None
            page_sid[u] = m.group(1) if m else None
        sid = page_sid[u]
        if not sid:
            continue
        if sid not in sid_dates:
            sid_dates[sid] = _series_dates(ctx, sid)
        hits = sid_dates[sid].get(it["start"][:10]) or []
        if len(hits) == 1:
            it["ticket_url"] = hits[0]
            it["ticket_platform"] = "eventbrite"
            it.setdefault("extras", {})["series_id"] = sid
            stats["resolved"] += 1
        elif not hits:
            it["ticket_url"] = None
            it.pop("ticket_platform", None)
            stats["dropped"] = stats.get("dropped", 0) + 1
        else:
            stats["kept"] += 1
    return items


def collect(ctx, cfg: dict) -> list[dict]:
    frm = int(datetime.combine(WINDOW_START, time(0), tzinfo=timezone.utc).timestamp() * 1000)
    items = []
    for f in cfg.get("feeds") or []:
        j, p = ctx.get_json(BROKER.format(type=f["type"]), params={
            "count": 800, "from": frm, "user": cfg["user"], "project": cfg["project"], "calendar": f["calendar"],
            "options": "undefined"})
        if not isinstance(j, dict):
            continue
        items += items_from(j.get("events") or [], p.url, p.fetched_at, bool(cfg.get("price_from_description")))
    items = [it for it in items if it["start"] and WINDOW_START.isoformat() <= it["start"][:10] <= WINDOW_END.isoformat()]
    if cfg.get("eventbrite_series"):
        items = series_links(ctx, items)
    return items
