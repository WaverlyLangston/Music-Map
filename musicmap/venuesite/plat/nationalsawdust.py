"""National Sawdust (nationalsawdust.org, Webflow) — tier 1 venue reader (venue-specific round 2026-12-25).

Discovery (duet, docs/venuesites/feed-discovery-2026-12-25.md): /performances is server-rendered and links each
/event/<slug>; each event page has a details box:
  <div class="event-details-copy">LIVE AT NATIONAL SAWDUST // DOORS AT 6:30PM</div>
  <div class="event-details-copy">January 11, 2027</div><div class="event-details-copy">7:30 pm</div>
  <a class="... register ..." href="https://ci.ovationtix.com/...">BUY TICKETS</a>
The first line also names the place (some shows are presented elsewhere: `location_rx` keeps the venue's own).
config: list_url (default https://www.nationalsawdust.org/performances); location_rx (default 'national sawdust').
"""
from __future__ import annotations

import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

VERSION = 1
DATE_RX = re.compile(r"^[A-Z][a-z]+ \d{1,2}, \d{4}$")
TIME_RX = re.compile(r"^\d{1,2}(?::\d\d)?\s*[ap]\.?m\.?$", re.I)


def event_from_page(body: str, url: str) -> dict | None:
    soup = BeautifulSoup(body or "", "lxml")
    box = soup.select_one(".details")
    if not box:
        return None
    lines = [d.get_text(" ", strip=True) for d in box.select(".event-details-copy")
             if "w-condition-invisible" not in (d.get("class") or [])]
    date = next((x for x in lines if DATE_RX.match(x)), None)
    tm = next((x for x in lines if TIME_RX.match(x)), None)
    head = next((x for x in lines if "//" in x or re.search(r"\bdoors\b|\blive at\b", x, re.I)), "")
    dm = re.search(r"doors\s+(?:at\s+)?(\d{1,2}(?::\d\d)?\s*[ap]m)", head, re.I)
    h1 = soup.find("h1")
    og = soup.find("meta", property="og:title")
    title = (h1.get_text(" ", strip=True) if h1 else "") or (og.get("content") if og else "")
    if not (date and title):
        return None
    a = box.select_one("a.register") or box.select_one('a[href*="ovationtix"]')
    sold = any(re.search(r"sold out", x, re.I) for x in lines)
    return {"title": re.sub(r"\s+", " ", title).strip(), "date": date, "time_text": tm,
            "doors_text": dm.group(1) if dm else None, "event_url": url,
            "ticket_url": a.get("href") if a else None, "status_text": "sold out" if sold else None,
            "extras": {"place_line": head or None}}


def collect(ctx, cfg: dict) -> list[dict]:
    lu = cfg.get("list_url", "https://www.nationalsawdust.org/performances")
    p = ctx.get(lu)
    if not p.ok:
        ctx.stats["errors"].append(f"nationalsawdust: {p.status} {lu}")
        return []
    links = list(dict.fromkeys(urljoin(p.url, h) for h in re.findall(r'href="(/event/[a-z0-9-]+)"', p.body)))
    loc = re.compile(cfg.get("location_rx", "national sawdust"), re.I)
    items = []
    for u in links:
        q = ctx.get(u, max_age_h=24)
        if not q.ok:
            continue
        it = event_from_page(q.body, u)
        if not it:
            continue
        place = (it.get("extras") or {}).get("place_line") or ""
        if place and not loc.search(place):
            continue
        it.update(source_url=lu, fetched_at=q.fetched_at)
        items.append(it)
    return items
