"""See Tickets white-label venue pages (wl.seetickets.us/<Key>) — genre round 2026-12-23 (Baby's All Right, TV Eye,
Crown Hill Theatre and others that sell through See Tickets).

List: div.search-event cards ('Buy tickets for <name> on January 02 2027' gives the date with its year, the link
/event/<slug>/<id>); further pages are the pagination's wafform.aspx links (_lfv=12, 24, ...), followed until the
cards pass the window. Event page: its JSON-LD Event (startDate = show time, offers.lowPrice / highPrice with
fees, performer[] in billing order), the hero's 'Doors:' time, the age from the page's description or ticket
type ('21+', 'All Ages'), 'sold out' in the hero.
v2: JSON-LD of any *Event type (TV Eye pages say MusicEvent); a sold-out page ('Tickets are not available' with a
waitlist) has no JSON-LD: its hero gives the time and the row is marked sold out; a page in See Tickets' newer app
layout gives a list-only row (card date and title, no time) unless it runs over several days (a festival pass).
Config: `wl_key` (e.g. BabysAllRightBrooklyn); optional `max_pages` (default 12).
"""
from __future__ import annotations

import html as _html
import json
import re
from datetime import datetime

from bs4 import BeautifulSoup

from ..extract import WINDOW_END, WINDOW_START

VERSION = 2
BASE = "https://wl.seetickets.us"


def cards(body: str) -> list[dict]:
    soup = BeautifulSoup(body, "lxml")
    out = []
    for c in soup.select("div.search-event"):
        a = c.select_one("a[aria-label][href*='/event/']")
        if not a:
            continue
        m = re.search(r" on ([A-Z][a-z]+ \d{1,2} \d{4})\s*$", a["aria-label"])
        if not m:
            continue
        d = datetime.strptime(m.group(1), "%B %d %Y").date()
        nm = c.select_one(".event-name")
        out.append({"date": d.isoformat(), "url": BASE + a["href"] if a["href"].startswith("/") else a["href"],
                    "title": nm.get_text(" ", strip=True) if nm else None,
                    "id": (re.search(r"/event/[^/]+/(\d+)", a["href"]) or [None, None])[1]})
    return out


def _money(v):
    m = re.search(r"\d[\d,]*(?:\.\d+)?", str(v or ""))
    return float(m.group(0).replace(",", "")) if m else None


def event(body: str, card: dict, url: str, fetched_at: str | None) -> dict | None:
    soup = BeautifulSoup(body, "lxml")
    ev = None
    for s in soup.find_all("script", type="application/ld+json"):
        try:
            j = json.loads(s.string or "")
        except Exception:   # noqa: BLE001
            continue
        if isinstance(j, dict) and str(j.get("@type") or "").endswith("Event"):
            ev = j
            break
    hero = soup.select_one("section.event-hero")
    htxt = hero.get_text(" ", strip=True) if hero else ""
    title = (soup.select_one(".event-hero__title") or {}).get_text(" ", strip=True) if soup.select_one(".event-hero__title") else None
    start = (ev or {}).get("startDate")
    if not start:
        t = soup.select_one("time[datetime]")
        start = t["datetime"] if t else None
    soldout = bool(re.search(r"tickets are not available", body, re.I) and re.search(r"join waitlist", body, re.I))
    if not start:
        m = re.search(r'"startDate"\s*:\s*"(\d{4}-\d\d-\d\dT\d\d:\d\d)', body)
        start = m.group(1) if m else None
    if not start:
        if re.search(r"\d{4}\s*-\s*[A-Z][a-z]{2},\s*[A-Z][a-z]{2}\s+\d{1,2},\s*\d{4}", soup.get_text(" ", strip=True)):
            return {"skip": "runs over several days"}
        return {"title": card.get("title") or "", "date": card["date"], "start": None, "event_url": url.split("?")[0],
                "ticket_url": url.split("?")[0], "ticket_platform": "seetickets", "source_event_id": card.get("id"),
                "status_text": "sold out" if soldout else None, "source_url": url, "fetched_at": fetched_at,
                "performers": [], "extras": {"seetickets_list_only": True}}
    off = (ev or {}).get("offers") or {}
    lo, hi = _money(off.get("lowPrice")), _money(off.get("highPrice"))
    dm = re.search(r"Doors:\s*(\d{1,2}(?::\d\d)?\s*[AP]M)", htxt, re.I)
    meta = soup.find("meta", attrs={"name": "description"})
    mtxt = _html.unescape(meta.get("content") or "") if meta else ""
    ttxt = " ".join(x.get_text(" ", strip=True) for x in soup.select(".ticket-type"))
    am = re.search(r"\ball ages\b|\b(1[68]|21)\s*\+", mtxt + " " + ttxt, re.I)
    age = None if not am else ("all ages" if am.group(0).lower().startswith("all") else am.group(1) + "+")
    perfs = [p.get("name") for p in ((ev or {}).get("performer") or []) if isinstance(p, dict) and p.get("name")]
    return {"title": _html.unescape(title or (ev or {}).get("name") or card.get("title") or ""), "start": start,
            "date": start[:10], "doors_text": dm.group(1) if dm else None,
            "price_min": lo, "price_max": hi if hi is not None else lo,
            "price_text": (f"${lo:.2f}" + (f" - ${hi:.2f}" if hi and hi != lo else "") + " (See Tickets, fees included)") if lo else None,
            "currency": off.get("priceCurrency") or "USD",
            "age_text": age, "status_text": "sold out" if (soldout or re.search(r"\bsold\s*out\b", htxt, re.I)) else None,
            "performers": [{"name": _html.unescape(n), "name_basis": "platform_lineup", "role": "headliner" if i == 0 else "support"}
                           for i, n in enumerate(perfs)],
            "event_url": url.split("?")[0], "ticket_url": url.split("?")[0], "ticket_platform": "seetickets",
            "source_event_id": card.get("id"), "source_url": url, "fetched_at": fetched_at,
            "description": mtxt or None}


def collect(ctx, cfg: dict) -> list[dict]:
    key = cfg["wl_key"]
    p = ctx.get(f"{BASE}/{key}")
    if not p.ok:
        ctx.stats["errors"].append(f"seetickets_wl: {p.status} {key}")
        return []
    allc = cards(p.body)
    links = sorted({int(m.group(2)): _html.unescape(m.group(1)) for m in
                    re.finditer(r'href="(/wafform\.aspx\?[^"]*?_lfv=(\d+)[^"]*)"', p.body)}.items())
    done = {0}
    for lfv, href in links[: int(cfg.get("max_pages", 12))]:
        if lfv in done or (allc and max(c["date"] for c in allc) > WINDOW_END.isoformat()):
            continue
        done.add(lfv)
        q = ctx.get(BASE + href)
        if q.ok:
            allc += cards(q.body)
            for m in re.finditer(r'href="(/wafform\.aspx\?[^"]*?_lfv=(\d+)[^"]*)"', q.body):  # later page links
                n = int(m.group(2))
                if n not in done and all(n != x for x, _ in links):
                    links.append((n, _html.unescape(m.group(1))))
    seen, items = set(), []
    for c in allc:
        if c["id"] in seen or not (WINDOW_START.isoformat() <= c["date"] <= WINDOW_END.isoformat()):
            continue
        seen.add(c["id"])
        q = ctx.get(c["url"])
        it = event(q.body, c, c["url"], q.fetched_at) if q.ok else None
        if it is None:
            ctx.stats["errors"].append(f"seetickets_wl: event page not read {c['url'][:90]}")
            continue
        if it.get("skip"):
            ctx.stats.setdefault("notes", []).append(f"seetickets_wl: skipped ({it['skip']}) {c['url'][:90]}")
            continue
        items.append(it)
    return items
