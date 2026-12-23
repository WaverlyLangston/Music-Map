"""Arena event sites with 'events/detail/<slug>' pages and an 'events_ajax/<offset>' load-more call (Barclays Center
and other venue sites built on the same platform) — genre round 2026-12-23.

List: `list_url` (e.g. .../events/category/concerts) gives the detail links; when its load-more button carries
data-category, more come from events_ajax/<offset>?category=<id>&per_page=<increment> (JSON-wrapped HTML) until a
page brings no new link or `max_pages` (default 8). Detail page: h1 title, h2 subtitle (tour name), one row per
showing (li.entry in .showings: month, day, time), the year from the page's date block, the 'On Sale' ticket link,
the doors text (v2: "60 minutes prior to the scheduled
start time" / "1 hour prior" becomes that showing's doors time). A page with no showings list is read from its date block. No performers are invented from titles.
"""
from __future__ import annotations

import json
import re
from datetime import date
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup

from ..extract import WINDOW_END, WINDOW_START

VERSION = 2
MONTHS = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august",
                                      "september", "october", "november", "december"], 1)}


def detail_links(body: str, base: str) -> list[str]:
    host = urlsplit(base).netloc
    out = []
    body = body.replace("\\/", "/").replace('\\"', '"')     # load-more answers are JSON-escaped HTML
    for m in re.finditer(r'href="([^"]*?/events/detail/[a-z0-9-]+)\s*"', body):
        u = urljoin(base, m.group(1).strip())
        if urlsplit(u).netloc == host and u not in out:
            out.append(u)
    return out


def doors_for(doors_text: str | None, time_text: str | None) -> str | None:
    """A clock time stays as it is; 'N minutes/hours prior' is worked out from the showing's time."""
    if not doors_text:
        return None
    t = re.search(r"\d{1,2}(?::\d\d)?\s*[AP]M", doors_text, re.I)
    if t:
        return t.group(0)
    m = re.search(r"(\d+(?:\.\d+)?)\s*(minute|min|hour|hr)s?\s*(?:prior|before)", doors_text, re.I)
    st = re.match(r"(\d{1,2})(?::(\d\d))?\s*([AP])M", time_text or "", re.I)
    if not (m and st):
        return None
    mins = float(m.group(1)) * (60 if m.group(2).lower().startswith("h") else 1)
    h = int(st.group(1)) % 12 + (12 if st.group(3).upper() == "P" else 0)
    tot = h * 60 + int(st.group(2) or 0) - int(mins)
    if tot < 0:
        return None
    hh, mm = divmod(tot, 60)
    return f"{(hh % 12) or 12}:{mm:02d}{'PM' if hh >= 12 else 'AM'}"


def detail(body: str, url: str, fetched_at: str | None) -> list[dict]:
    soup = BeautifulSoup(body, "lxml")
    h1 = soup.select_one(".event_header h1") or soup.select_one("h1")
    h2 = soup.select_one(".event_header h2")
    title = h1.get_text(" ", strip=True) if h1 else None
    yr = soup.select_one(".m-date__year")
    year = int(re.sub(r"\D", "", yr.get_text())) if yr and re.sub(r"\D", "", yr.get_text()) else None
    tix = soup.select_one("li.sale a.tickets[href]") or soup.select_one("a.tickets[href*='ticketmaster']")
    doors = soup.select_one(".doors-open")
    rows = []
    shows = soup.select(".showings li.entry") or soup.select("li.date")
    for s in shows:
        mo = s.select_one(".m-date__month")
        dy = s.select_one(".m-date__day")
        tm = s.select_one(".time")
        if not (mo and dy):
            continue
        m = MONTHS.get(mo.get_text(strip=True).lower())
        d = re.sub(r"\D", "", dy.get_text())
        if not (m and d):
            continue
        y = year or WINDOW_START.year
        if year is None and m < WINDOW_START.month:
            y += 1
        t = re.search(r"\d{1,2}(?::\d\d)?\s*[AP]M", tm.get_text(" ", strip=True), re.I) if tm else None
        own = s.select_one("a.tickets[href]")
        rows.append({"title": title, "subtitle": h2.get_text(" ", strip=True) if h2 else None,
                     "date": date(y, m, int(d)).isoformat(), "time_text": t.group(0) if t else None,
                     "doors_text": doors_for(doors.get_text(" ", strip=True) if doors else None, t.group(0) if t else None),
                     "ticket_url": (own or tix)["href"] if (own or tix) else None,
                     "ticket_platform": "ticketmaster" if (own or tix) and "ticketmaster" in (own or tix)["href"] else None,
                     "event_url": url, "source_url": url, "fetched_at": fetched_at, "performers": []})
    seen, out = set(), []
    for r in rows:
        k = (r["date"], r["time_text"])
        if k not in seen:
            seen.add(k)
            out.append(r)
    return out


def collect(ctx, cfg: dict) -> list[dict]:
    lu = cfg["list_url"]
    p = ctx.get(lu)
    if not p.ok:
        ctx.stats["errors"].append(f"arena_events: {p.status} {lu}")
        return []
    links = detail_links(p.body, lu)
    b = re.search(r'id="loadMoreEvents"[^>]*data-offset="(\d+)"[^>]*data-increment="(\d+)"[^>]*data-category="(\d+)"', p.body)
    if b:
        off, inc, cat = int(b.group(1)), int(b.group(2)), b.group(3)
        root = lu.split("/events")[0]
        for _ in range(int(cfg.get("max_pages", 8))):
            q = ctx.get(f"{root}/events/events_ajax/{off}?category={cat}&venue=0&team=0&exclude=&per_page={inc}&came_from_page=event-list-page")
            new = [u for u in detail_links(q.body or "", lu) if u not in links] if q.ok else []
            if not new:
                break
            links += new
            off += inc
    items = []
    for u in links:
        q = ctx.get(u)
        if not q.ok:
            ctx.stats["errors"].append(f"arena_events: {q.status} {u[:90]}")
            continue
        got = detail(q.body, u, q.fetched_at)
        if not got:
            ctx.stats["errors"].append(f"arena_events: no showings read {u[:90]}")
        items += [r for r in got if WINDOW_START.isoformat() <= r["date"] <= WINDOW_END.isoformat()]
    return items
