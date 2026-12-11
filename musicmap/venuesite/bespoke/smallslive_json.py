"""SmallsLIVE calendar JSON — second source for the SmallsLIVE collector (check only, not emitted).

`/search/upcoming-ajax/?page=N` returns {"template": HTML, "page_range": [...], "first_date": ...}: 15 days per page,
per day `.title1[data-date="Dec. 11, 2026"]`, per room `.venue-group` ('Smalls (183 W. 10th St)'), per set
`.day-event a[href=/events/<id>-<slug>/]` with '2:00 PM - 6:00 PM' and the title. /search/ is disallowed by
robots.txt: fetched since 2026-12-10 with every request flagged `robots_disallowed`. The sitemap walk
(`bespoke/smallslive.py`) stays the emitted source; `python -m musicmap.venuesite.accept agree v_1e5d1aaec4a2`
compares the two (slots and titles), which is the ongoing accuracy check of both.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta

from bs4 import BeautifulSoup

from ..extract import times_in
from ..settings import WINDOW_END, WINDOW_START

BASE = "https://www.smallslive.com"
URL = BASE + "/search/upcoming-ajax/"


def _txt(el):
    return re.sub(r"\s+", " ", el.get_text(" ", strip=True)).strip() if el else ""


def parse_template(html: str, src: str, fetched_at: str | None = None) -> list[dict]:
    soup = BeautifulSoup(html, "lxml")
    items = []
    for day in soup.select(".day-list"):
        t = day.select_one(".title1[data-date]")
        if t is None:
            continue
        try:
            d = datetime.strptime(t["data-date"].replace(".", "").replace("Sept", "Sep"), "%b %d, %Y").date()
        except ValueError:
            try:
                d = datetime.strptime(t["data-date"].replace(".", ""), "%B %d, %Y").date()
            except ValueError:
                continue
        for g in day.select(".venue-group"):
            room = re.sub(r"\s*\(.*$", "", _txt(g.select_one("div"))).strip()
            for ev in g.select(".day-event a[href]"):
                tt = _txt(ev.select_one(".text-grey"))
                ts = times_in(tt)
                title = _txt(ev.select_one(".day_event_title"))
                href = BASE + ev["href"] if ev["href"].startswith("/") else ev["href"]
                eid = re.search(r"/events/(\d+)", href)
                # the day header is the night: a set after midnight ('12:30 AM') is on the next calendar day
                sd = d + timedelta(days=1) if ts and int(ts[0][:2]) < 6 else d
                ed = d + timedelta(days=1) if len(ts) > 1 and int(ts[1][:2]) < 6 else d
                items.append({"room": room, "date": d.isoformat(), "title": title, "time_text": tt,
                              "start": f"{sd.isoformat()}T{ts[0]}:00" if ts else None,
                              "end": f"{ed.isoformat()}T{ts[1]}:00" if len(ts) > 1 else None,
                              "event_url": href, "source_event_id": eid.group(1) if eid else href,
                              "source_url": src, "fetched_at": fetched_at, "robots_disallowed": True,
                              "extras": {"check_only": True, "second_source": "smallslive_json"}})
    return items


def collect(ctx, cfg: dict) -> list[dict]:
    items, page, last = [], 1, None
    while page <= int(cfg.get("max_pages", 8)):
        j, p = ctx.get_json(cfg.get("url", URL), params={"page": page} if page > 1 else None)
        if not isinstance(j, dict) or not j.get("template"):
            break
        got = parse_template(j["template"], p.url, p.fetched_at)
        items += got
        last = max((g["date"] for g in got), default=None)
        if not got or (last and last > WINDOW_END.isoformat()) or page >= max(j.get("page_range") or [page]):
            break
        page += 1
    return [it for it in items if WINDOW_START.isoformat() <= it["date"] <= WINDOW_END.isoformat()]
