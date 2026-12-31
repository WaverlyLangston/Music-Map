"""Pete's Candy Store (petescandystore.com/calendar) — genre round 2026-12-23, folk / indie / jazz bar, free shows.

One server-rendered page: a styledDate div ('January 2nd (Saturday)', no year: the year is the one in the window whose
weekday matches), then event blocks (styledEvent): h3 styledTitle (the act or night, linked to its site), the first
styledContent paragraph with the time ('3:30pm', '10pm'), then a description, and sometimes an Eventbrite link.
Class names carry a build hash (CalendarStyles-module__tmvpPa__styledDate); matched by their stable part.
Config: `exclude_rx` (title or description; non-music nights: comedy, storytelling, readings, open mics...).
"""
from __future__ import annotations

import re
from datetime import date

from bs4 import BeautifulSoup

from ..tagging import set_aside
from ..extract import WINDOW_END, WINDOW_START

VERSION = 2
MONTHS = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august",
                                      "september", "october", "november", "december"], 1)}
DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]


def day_of(text: str) -> date | None:
    m = re.match(r"\s*([A-Za-z]+)\s+(\d{1,2})(?:st|nd|rd|th)?\s*\(([A-Za-z]+)\)", text or "")
    if not m or m.group(1).lower() not in MONTHS:
        return None
    mo, d, wd = MONTHS[m.group(1).lower()], int(m.group(2)), m.group(3).lower()
    for y in sorted({WINDOW_START.year - 1, WINDOW_START.year, WINDOW_END.year, WINDOW_END.year + 1}):
        try:
            x = date(y, mo, d)
        except ValueError:
            continue
        if DAYS[x.weekday()] == wd:
            return x
    return None


def parse(body: str, url: str, fetched_at: str | None) -> list[dict]:
    soup = BeautifulSoup(body, "lxml")
    out, cur = [], None
    for el in soup.find_all("div", class_=re.compile(r"__styled(?:Date|Event)\b|__event\b")):
        cls = " ".join(el.get("class") or [])
        if "styledDate" in cls:
            cur = day_of(el.get_text(" ", strip=True))
            continue
        if cur is None or not re.search(r"__event\b|__styledEvent\b", cls):
            continue
        h = el.find(class_=re.compile(r"__styledTitle\b"))
        ps = [p.get_text(" ", strip=True) for p in el.find_all(class_=re.compile(r"__styledContent\b"))]
        if not h:
            continue
        t = next((p for p in ps if re.fullmatch(r"\d{1,2}(?::\d\d)?\s*[ap]\.?m\.?", p, re.I)), None)
        full = el.get_text(" ", strip=True)                     # v2: descriptions sit in plain divs too
        title_t = h.get_text(" ", strip=True)
        rest = full.replace(title_t, "", 1)
        if t:
            rest = rest.replace(t, "", 1)
        desc = re.sub(r"\s+", " ", re.sub(r"\bwebsite\b", "", rest)).strip() or None
        link = h.find_parent("a")
        eb = next((a["href"] for a in el.select("a[href]") if "eventbrite." in a["href"]), None)
        out.append({"title": h.get_text(" ", strip=True), "date": cur.isoformat(), "time_text": t,
                    "description": desc, "artist_url": link["href"] if link and link.get("href") else None,
                    "ticket_url": eb, "ticket_platform": "eventbrite" if eb else None,
                    "event_url": url, "source_url": url, "fetched_at": fetched_at,
                    "performers": [{"name": h.get_text(" ", strip=True), "name_basis": "page_lineup", "role": "headliner"}]})
    return out


def collect(ctx, cfg: dict) -> list[dict]:
    url = cfg.get("url") or "https://www.petescandystore.com/calendar"
    p = ctx.get(url)
    if not p.ok:
        ctx.stats["errors"].append(f"petes_calendar: {p.status}")
        return []
    rx = cfg.get("exclude_rx")
    items = []
    for it in parse(p.body, url, p.fetched_at):
        if not (WINDOW_START.isoformat() <= it["date"] <= WINDOW_END.isoformat()):
            continue
        m = re.search(rx, f"{it['title']} {it.get('description') or ''}", re.I) if rx else None
        if m:
            set_aside(it, "exclude_rx", m.group(0))
        items.append(it)
    if not items:
        ctx.stats["errors"].append("petes_calendar: no events read")
    return items
