"""The Stone (thestonenyc.com/calendar.php?month=N) — genre round 2026-12-23, avant-garde family.

The month page is a plain run of spans, one group per night: span.date ('1/6 Wednesday'), span.time ('8:30 pm'),
span.calendarname (the set's name: 'TRIO', 'SHELLEY HIRSCH AND FRIENDS'), span.text (the players, each with an
instrument in parentheses), span.description. `month=N` counts months from the current one (0 = this month).
Config: `base_url` (default http://www.thestonenyc.com/calendar.php), optional `months` (offsets; default: the
window's months worked out from today). A night with two times gives one event per time.
v2: the page is Windows-1252, read as bytes and decoded so (accented names); times like '8:30 & 10 pm' share
the last am/pm.
v3: each span.time starts a new set on the same night (a night with two sets, each with its own name and players,
is two events, never one merged row).
"""
from __future__ import annotations

import re
from datetime import date

from bs4 import BeautifulSoup

from .. import adapters as AD

VERSION = 4
PLAYER = re.compile(r"\s*([^()]+?)\s*\(([^)]*)\)")


def players(text: str) -> list[dict]:
    """'Shelley Hirsch (voice) Hans Tammen (guitar)' -> names; text with no '(instrument)' gives no names."""
    out = []
    for m in PLAYER.finditer(text or ""):
        nm = re.sub(r"^(?:and|with|&|,)\s+", "", m.group(1).strip(" ,;&")).strip()
        if nm and len(nm) < 80 and not re.fullmatch(r"every(?:body|one)|all|tba|special guests?", nm, re.I):
            out.append({"name": nm, "instrument": m.group(2).strip(), "role": "unknown", "name_basis": "page_lineup"})
    return out


def split_times(t: str) -> list[str]:
    """'8:30 pm' -> ['8:30 pm']; '8:30 & 10 pm' -> ['8:30 pm', '10 pm']; no am/pm anywhere -> pm (evening sets)."""
    t = t or ""
    nums = re.findall(r"(\d{1,2}(?::\d\d)?)\s*([ap])?\.?m?\b", t, re.I)
    nums = [(n, ap) for n, ap in nums if re.fullmatch(r"\d{1,2}(?::\d\d)?", n) and int(n.split(":")[0]) <= 12]
    if not nums:
        return []
    last = next((ap for _, ap in reversed(nums) if ap), "p")
    return [f"{n} {(ap or last).lower()}m" for n, ap in nums]


def parse(html: str, year: int, month: int, page_url: str, fetched_at: str | None) -> list[dict]:
    soup = BeautifulSoup(html, "lxml")
    out, cur = [], None
    for sp in soup.select("span.date, span.time, span.calendarname, span.text, span.description"):
        cls = (sp.get("class") or [""])[0]
        txt = re.sub(r"\s+", " ", sp.get_text(" ", strip=True)).strip()
        if cls == "date":
            m = re.match(r"(\d{1,2})/(\d{1,2})", txt)
            cur = None
            day = date(year, month, int(m.group(2))).isoformat() if m and int(m.group(1)) == month else None
            if day:
                cur = {"date": day, "times": "", "title": "", "text": "", "desc": ""}
                out.append(cur)
        elif cls == "time" and cur is not None and (cur["times"] or cur["title"] or cur["text"]):
            cur = {"date": cur["date"], "times": txt, "title": "", "text": "", "desc": ""}   # a second set that night
            out.append(cur)
        elif cur is not None:
            key = {"time": "times", "calendarname": "title", "text": "text", "description": "desc"}[cls]
            cur[key] = (cur[key] + " " + txt).strip()
    items = []
    for c in out:
        if not (c["title"] or c["text"]):
            continue
        times = split_times(c["times"]) or [None]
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
        u = f"{base}?month={off}"
        b = ctx.get_bytes(u)
        if not b:
            ctx.stats["errors"].append(f"stone_calendar: no page month={off}")
            continue
        got = parse(b.decode("cp1252", errors="replace"), y, m, u, None)
        if not got:
            ctx.stats["errors"].append(f"stone_calendar: no nights read for {y}-{m:02d}")
        items += got
    return items
