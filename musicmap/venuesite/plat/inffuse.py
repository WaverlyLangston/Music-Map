"""Inffuse "Events Calendar" (Wix app, plugin.eventscalendar.co) — tier 2 platform module.

The Wix widget is a mirror: its data calls name the feeds it shows. The broker serves each feed as JSON:
  https://broker.eventscalendar.co/api/<google|eventbrite>/next?count=800&from=<ms>&user=<user>&project=<proj>
      &calendar=<feed id>&options=undefined
(the ids are in the widget's own requests; no Wix token is needed). Events: title, description, start_time /
end_time (ISO with offset), event_link / tickets_link, allday. A plain Eventbrite organizer is better read with
`eventbrite_org` (prices, sold out); this module is for feeds only the widget exposes (e.g. a Google Calendar whose
public iCal is closed).
config: user, project, feeds: [{type: google|eventbrite, calendar: <id>}], price_from_description (bool)
"""
from __future__ import annotations

import re
from datetime import datetime, time, timezone

from ..settings import WINDOW_END, WINDOW_START

VERSION = 3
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
    return [it for it in items if it["start"] and WINDOW_START.isoformat() <= it["start"][:10] <= WINDOW_END.isoformat()]
