"""(Le) Poisson Rouge (lpr.com) — genre round 2026-12-23, rock / world / classical.

The WordPress feed wp-json/wp/v2/lpr_events (paged, 100 a page) lists every event page (lpr.com/lpr_events/<slug>/)
with its title but no show date. Each event page has div.date_time_info ('Fri January 29th, 2027' + '7:30PM'; one
pair per date when an event has several), the room (div.event_space: 'Main Space' / 'Gallery'), div.event_extra_info
('Minimum Age: 18+', 'Doors Open: 6:30PM', 'Show Time: 7:30PM', 'Event Ticket: $25-$50', 'Day of Show: $30-$50'), the
genre links (h5.catTitle) and the ticket link (KYD Labs: kyd.to / kydlabs.com).
v2: status only from the event's own title or a sold-out/cancelled element (every page carries FAQ text about
sold-out shows); `rooms` keeps LPR's own rooms (LPR also presents at The Town Hall, Littlefield and elsewhere).
v3 (checker 2026-12-23): the ticket link is the event's own 'purchase tickets' button (div.footer_buy_link; the
menu's 'LPR Presents' KYD link is not it); the feed is read in full for events modified in the 400 days before the
window opens (orderby=modified), since an event published long ago (Odezenne, 2025) sits past the first pages.
Config: optional `max_pages` (feed pages, default 5), `rooms` (keep only these rooms, regex).
"""
from __future__ import annotations

import html as _html
import json
import re
from datetime import datetime, timedelta

from bs4 import BeautifulSoup

from ..extract import WINDOW_END, WINDOW_START

VERSION = 3
FEED = "https://lpr.com/wp-json/wp/v2/lpr_events"
DATE_RX = re.compile(r"([A-Z][a-z]+)\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})")


def page_rows(body: str, title: str, url: str, fetched_at: str | None) -> list[dict]:
    soup = BeautifulSoup(body, "lxml")
    info = {}
    for p in soup.select(".event_extra_info p"):
        k, _, v = p.get_text(" ", strip=True).partition(":")
        info[k.strip().lower()] = v.strip()
    room = soup.select_one(".event_space p")
    genres = [h.get_text(" ", strip=True) for h in soup.select("h5.catTitle")]
    buy = soup.select_one(".footer_buy_link a[href]")
    tix = buy["href"].strip() if buy else next((a["href"] for a in soup.select("a[href]")
                                                if re.search(r"purchase\s+tickets", a.get_text(" ", strip=True), re.I)), None)
    flag = " ".join([title] + [e.get_text(" ", strip=True) for e in soup.select("[class*=sold], [class*=cancel], .event_title, h1")])
    rows = []
    for box in soup.select(".date_time_info") or []:
        spans = [s.get_text(" ", strip=True) for s in box.select("span")]
        cur = None
        for s in spans:
            m = DATE_RX.search(s)
            if m:
                try:
                    cur = datetime.strptime(f"{m.group(1)} {m.group(2)} {m.group(3)}", "%B %d %Y").date()
                except ValueError:
                    cur = None
                continue
            t = re.search(r"\d{1,2}(?::\d\d)?\s*[AP]M", s, re.I)
            if cur and t:
                rows.append((cur, t.group(0)))
                cur = None
        if cur:
            rows.append((cur, None))
    out = []
    for d, t in dict.fromkeys(rows):
        lo = re.findall(r"\$\s?(\d[\d,]*(?:\.\d\d)?)", info.get("event ticket", ""))
        out.append({"title": title, "date": d.isoformat(), "time_text": t or info.get("show time"),
                    "doors_text": info.get("doors open"), "age_text": info.get("minimum age"),
                    "price_text": info.get("event ticket") or None,
                    "price_min": float(lo[0].replace(",", "")) if lo else None,
                    "price_max": float(lo[-1].replace(",", "")) if lo else None,
                    "room": room.get_text(" ", strip=True) if room else None,
                    "genre_text": ", ".join(genres) or None,
                    "status_text": "sold out" if re.search(r"\bsold\s*out\b", flag, re.I) else
                                   ("cancelled" if re.search(r"\bcancel+ed\b", flag, re.I) else
                                    ("postponed" if re.search(r"\bpostponed\b", flag, re.I) else None)),
                    "event_url": url, "ticket_url": tix, "ticket_platform": ("kyd" if re.search(r"kyd(?:labs)?\.(?:to|com)", tix) else None) if tix else None,
                    "source_url": url, "fetched_at": fetched_at, "performers": [],
                    "extras": {"lpr_day_of_show": info.get("day of show")}})
    return out


def collect(ctx, cfg: dict) -> list[dict]:
    links = []
    since = (WINDOW_START - timedelta(days=int(cfg.get("modified_days", 400)))).isoformat()
    for page in range(1, int(cfg.get("max_pages", 40)) + 1):
        r = ctx.get(f"{FEED}?per_page=100&page={page}&orderby=modified&order=desc&modified_after={since}T00:00:00")
        if not r.ok:
            break
        try:
            batch = json.loads(r.body)
        except ValueError:
            ctx.stats["errors"].append(f"lpr_events: feed page {page} not JSON")
            break
        if not isinstance(batch, list) or not batch:
            break
        for e in batch:
            if isinstance(e, dict) and e.get("link"):
                links.append((e["link"], _html.unescape(((e.get("title") or {}).get("rendered")) or "")))
        if len(batch) < 100:
            break
    items = []
    for url, title in dict.fromkeys(links):
        q = ctx.get(url, max_age_h=24)
        if not q.ok:
            ctx.stats["errors"].append(f"lpr_events: {q.status} {url[:80]}")
            continue
        for it in page_rows(q.body, title, url, q.fetched_at):
            if WINDOW_START.isoformat() <= it["date"] <= WINDOW_END.isoformat():
                if cfg.get("rooms") and it.get("room") and not re.search(cfg["rooms"], it["room"], re.I):
                    continue
                items.append(it)
    return items
