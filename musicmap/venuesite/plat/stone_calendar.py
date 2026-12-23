"""The Stone (thestonenyc.com/calendar.php?month=N) — genre round 2026-12-23, avant-garde family.

The month page is a plain run of spans, one group per night: span.date ('1/6 Wednesday'), span.time ('8:30 pm'),
span.calendarname (the set's name: 'TRIO', 'SHELLEY HIRSCH AND FRIENDS'), span.text (the players, each with an
instrument in parentheses), span.description. `month=N` counts months from the current one (0 = this month).
Config: `base_url` (default http://www.thestonenyc.com/calendar.php), optional `months` (offsets; default: the
window's months worked out from today). A night with two times gives one event per time.
"""
from __future__ import annotations

import re
from datetime import date

from bs4 import BeautifulSoup

from .. import adapters as AD

VERSION = 1
PLAYER = re.compile(r"\s*([^()]+?)\s*\(([^)]*)\)")


def players(text: str) -> list[dict]:
    """'Shelley Hirsch (voice) Hans Tammen (guitar)' -> names; text with no '(instrument)' gives no names."""
    out = []
    for m in PLAYER.finditer(text or ""):
        nm = re.sub(r"^(?:and|with|&|,)\s+", "", m.group(1).strip(" ,;&")).strip()
        if nm and len(nm) < 80:
            out.append({"name": nm, "instrument": m.group(2).strip(), "role": "unknown", "name_basis": "page_lineup"})
    return out


def parse(html: str, year: int, month: int, page_url: str, fetched_at: str | None) -> list[dict]:
    soup = BeautifulSoup(html, "lxml")
    out, cur = [], None
    for sp in soup.select("span.date, span.time, span.calendarname, span.text, span.description"):
        cls = (sp.get("class") or [""])[0]
        txt = re.sub(r"\s+", " ", sp.get_text(" ", strip=True)).strip()
        if cls == "date":
            m = re.match(r"(\d{1,2})/(\d{1,2})", txt)
            cur = None
            if m and int(m.group(1)) == month:
                cur = {"date": date(year, month, int(m.group(2))).isoformat(), "times": "", "title": "", "text": "", "desc": ""}
                out.append(cur)
        elif cur is not None:
            key = {"time": "times", "calendarname": "title", "text": "text", "description": "desc"}[cls]
            cur[key] = (cur[key] + " " + txt).strip()
    items = []
    for c in out:
        if not (c["title"] or c["text"]):
            continue
        times = re.findall(r"\d{1,2}(?::\d\d)?\s*[ap]\.?m", c["times"], re.I) or [None]
        for t in times:
            items.append({"title": c["title"] or c["text"], "date": c["date"], "time_text": t,
                          "performers": players(c["text"]), "performers_text": c["text"] or None,
                          "description": c["desc"] or None, "event_url": page_url, "source_url": page_url,
                          "fetched_at": fetched_at, "date_raw": c["date"]})
    return items


def collect(ctx, cfg: dict) -> list[dict]:
    base = cfg.get("base_url") or "http://www.thestonenyc.com/calendar.php"
    today = date.today()
    items = []
    for y, m in AD.months_in_window():
        off = (y - today.year) * 12 + (m - today.month)
        if off < 0:
            continue
        p = ctx.get(f"{base}?month={off}")
        if not p.ok:
            ctx.stats["errors"].append(f"stone_calendar: {p.status} month={off}")
            continue
        got = parse(p.body, y, m, p.url, p.fetched_at)
        if not got:
            ctx.stats["errors"].append(f"stone_calendar: no nights read for {y}-{m:02d}")
        items += got
    return items
