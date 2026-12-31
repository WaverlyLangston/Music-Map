"""Apollo Theater (apollotheater.org/ticket-and-events) — genre round 2026-12-23, hip hop / soul / jazz.

The list is a Webflow collection paged with ?618dbbff_page=N ('Next Page' link). Each card (listitem holding a
'View Event' link /event/<slug>) has fs-cmsfilter dateFilter 'from' / 'to' dates (YYYY-MM-DD) and its categories.
Each event page has a details box (.event-details_list-details label/value pairs in the visible container): 'Doors
Open', 'Show Starts', 'Ages', 'Where' (the Apollo presents shows elsewhere too: only rows whose Where names the Apollo
or is empty are kept), 'Price' ('Starting at $100'), and a buy-ticket link (data-analytics="buy-ticket").
A card whose from and to dates differ (a festival or run) is kept only for its dates the page lists as showings;
with no list of showings it is left out and noted.
Config: `list_url`, `page_param` (default 618dbbff_page), `exclude_categories` (regex), `max_pages` (default 12).
"""
from __future__ import annotations

import re
from datetime import date
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from ..tagging import set_aside
from ..extract import WINDOW_END, WINDOW_START

VERSION = 1


def cards(body: str, base: str) -> list[dict]:
    soup = BeautifulSoup(body, "lxml")
    out = []
    for a in soup.select("a.event-calendar_button[href*='/event/']"):
        card = a.find_parent(attrs={"role": "listitem"}) or a.parent
        fr = card.select_one("[fs-cmsfilter-field=dateFilter][fs-cmsfilter-range=from]")
        to = [x.get_text(strip=True) for x in card.select("[fs-cmsfilter-field=dateFilter][fs-cmsfilter-range=to]") if x.get_text(strip=True)]
        cats = [x.get_text(" ", strip=True) for x in card.select("[fs-cmsfilter-field=categories]")]
        h = card.find(re.compile("^h[1-6]$"))
        if not fr or not re.fullmatch(r"\d{4}-\d\d-\d\d", fr.get_text(strip=True)):
            continue
        out.append({"url": urljoin(base, a["href"]), "from": fr.get_text(strip=True), "to": to[0] if to else fr.get_text(strip=True),
                    "categories": cats, "title": h.get_text(" ", strip=True) if h else None})
    return out


def details(body: str) -> dict:
    soup = BeautifulSoup(body, "lxml")
    info = {}
    for box in soup.select(".event-details_container"):
        if "w-condition-invisible" in (box.get("class") or []):
            continue
        for row in box.select(".event-details_list-details"):
            if "w-condition-invisible" in (row.get("class") or []):
                continue
            parts = [d.get_text(" ", strip=True) for d in row.find_all("div", recursive=False)]
            if len(parts) >= 2 and parts[0]:
                info[parts[0].lower()] = parts[1]
    h1 = soup.find("h1")
    buy = soup.select_one("a[data-analytics=buy-ticket][href]")
    info["_title"] = h1.get_text(" ", strip=True) if h1 else None
    info["_ticket"] = buy["href"] if buy and buy["href"].startswith("http") else None
    return info


def collect(ctx, cfg: dict) -> list[dict]:
    lu = cfg.get("list_url") or "https://www.apollotheater.org/ticket-and-events"
    pp = cfg.get("page_param") or "618dbbff_page"
    allc = []
    for n in range(1, int(cfg.get("max_pages", 12)) + 1):
        p = ctx.get(lu if n == 1 else f"{lu}?{pp}={n}")
        if not p.ok:
            ctx.stats["errors"].append(f"apollo_events: {p.status} page {n}")
            break
        got = cards(p.body, lu)
        allc += got
        if not got or f"{pp}={n + 1}" not in p.body:
            break
    rx = cfg.get("exclude_categories")
    items, seen = [], set()
    for c in allc:
        if c["url"] in seen or c["to"] < WINDOW_START.isoformat() or c["from"] > WINDOW_END.isoformat():
            continue
        seen.add(c["url"])
        hit = next((x for x in c["categories"] if rx and re.search(rx, x, re.I)), None)
        if c["from"] != c["to"]:
            ctx.stats.setdefault("notes", []).append(f"apollo_events: run {c['from']}..{c['to']} left out {c['url'][-60:]}")
            continue
        q = ctx.get(c["url"])
        if not q.ok:
            ctx.stats["errors"].append(f"apollo_events: {q.status} {c['url'][-60:]}")
            continue
        info = details(q.body)
        where = info.get("where") or ""
        if where and not re.search(r"\bapollo\b", where, re.I):
            ctx.stats.setdefault("notes", []).append(f"apollo_events: elsewhere ({where[:40]}) {c['url'][-50:]}")
            continue
        price = info.get("price") or ""
        lo = re.findall(r"\$\s?(\d[\d,]*(?:\.\d\d)?)", price)
        items.append({"title": info.get("_title") or c["title"], "date": c["from"],
                      "time_text": info.get("show starts") or info.get("event time"), "doors_text": info.get("doors open"),
                      "age_text": info.get("ages") or None, "price_text": price or None,
                      "price_min": float(lo[0].replace(",", "")) if lo else None,
                      "free": True if re.search(r"\bfree\b", price, re.I) or "Free Events" in c["categories"] else None,
                      "room": where or None, "ticket_url": info.get("_ticket"),
                      "ticket_platform": "ticketmaster" if info.get("_ticket") and "ticketmaster" in info["_ticket"] else None,
                      "event_url": c["url"], "source_url": c["url"], "fetched_at": q.fetched_at, "performers": [],
                      "extras": {"apollo_categories": c["categories"]}})
        if hit:
            set_aside(items[-1], "exclude_categories", hit)
    return items
