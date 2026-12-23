"""Shrine (shrinenyc.com/calendar_main.php) — genre round 2026-12-23, african / caribbean.

v3 (checker 2026-12-23): the page ignores cYear/cMonth in the URL and shows a rolling month from today; other dates
come from its form (POST room, cYear, cMonth, cDay: 'Start Date'). The reader posts from the day before the window
(a late set on Dec 31 belongs to Jan 1 00:00) and again from the day after the last day shown, until the window ends.
Each day cell has span.dy ('January 2') and one <p> per set, a link or plain text, written '8pm-10pm: ACT - genre',
'7pm-8pm - ACT', '10-12am ACT' or '10pm: ACT'. Start = the first time (its am/pm, else the end's, else pm; a range
ending '12am' starts pm); end = the second time; a start before 06:00 is that night's late set and is dated the next
calendar day (the pipeline files it under the night). Title = the text after the times; act = the part before ' - '.
Shrine is free entry: no prices or ticket links on the calendar.
v4: times carry New York's offset, so a midnight set ('12am', T00:00) is not read as a date with no time.
"""
from __future__ import annotations

import re
from datetime import date, timedelta

from bs4 import BeautifulSoup

from ..extract import WINDOW_END, WINDOW_START

VERSION = 4
URL = "https://shrinenyc.com/calendar_main.php"
MONTHS = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august",
                                      "september", "october", "november", "december"], 1)}
SET = re.compile(r"^(\d{1,2}(?::\d\d)?)\s*(am|pm)?(?:\s*-\s*(\d{1,2}(?::\d\d)?)\s*(am|pm)?)?\s*(?::\s*|\s+-\s+|\s+)(.+)$", re.I)


def _hm(t: str, ap: str) -> str:
    h, m = (t.split(":") + ["0"])[:2]
    h, m = int(h), int(m)
    h = (0 if h == 12 else h) if ap == "am" else (12 if h == 12 else h + 12)
    return f"{h:02d}:{m:02d}"


def _off(d: date) -> str:
    """New York's UTC offset that day (EST -05:00 / EDT -04:00)."""
    from datetime import datetime
    from zoneinfo import ZoneInfo
    o = datetime(d.year, d.month, d.day, 12, tzinfo=ZoneInfo("America/New_York")).utcoffset()
    h = int(o.total_seconds() // 3600)
    return f"{h:+03d}:00"


def one_set(cell: date, txt: str) -> dict | None:
    m = SET.match(re.sub(r"\s+", " ", txt).strip())
    if not m:
        return None
    a, ap1, b, ap2, title = m.groups()
    ap1, ap2 = (ap1 or "").lower() or None, (ap2 or "").lower() or None
    if ap1:
        sap = ap1
    elif b and ap2 == "am" and b.startswith("12"):
        sap = "pm"
    else:
        sap = ap2 or "pm"
    st = _hm(a, sap)
    end = _hm(b, ap2 or "pm") if b else None
    d = cell + timedelta(days=1) if int(st[:2]) < 6 else cell
    title = title.strip()
    act = re.split(r"\s+-\s+", title, maxsplit=1)[0].strip()
    return {"title": title, "start": f"{d.isoformat()}T{st}:00{_off(d)}", "date": d.isoformat(),
            "end": (f"{(e := (d + timedelta(days=1) if end < st else d)).isoformat()}T{end}:00{_off(e)}") if end else None,
            "performers": [{"name": act, "name_basis": "title_split", "role": "headliner"}] if act else [],
            "night_text": cell.isoformat(), "date_raw": txt}


def cells(html: str, start: date) -> list[tuple[date, list[tuple[str, str | None, str | None]]]]:
    """[(cell date, [(set text, act link, description)])]; years run on from the start date."""
    soup = BeautifulSoup(html, "lxml")
    out, prev = [], start
    for td in soup.find_all("td"):
        dy = td.find("span", class_="dy")
        if not dy:
            continue
        m = re.match(r"([A-Za-z]+)\s+(\d{1,2})", dy.get_text(" ", strip=True))
        if not m or m.group(1).lower() not in MONTHS:
            continue
        mo, da = MONTHS[m.group(1).lower()], int(m.group(2))
        y = prev.year + (1 if mo < prev.month else 0)
        d = date(y, mo, da)
        prev = d
        sets = []
        for p in td.find_all("p"):
            t = p.get_text(" ", strip=True)
            if not t:
                continue
            a = p.find("a", id=re.compile(r"^t\d+"))
            n = a["id"][1:] if a else None
            u = td.find(id=f"u{n}") if n else None
            x = td.find(id=f"x{n}") if n else None
            ut = u.get_text(strip=True) if u else ""
            sets.append((t, ("https://" + ut if ut and not ut.startswith("http") else ut) or None,
                         (x.get_text(" ", strip=True) or None) if x else None))
        out.append((d, sets))
    return out


def collect(ctx, cfg: dict) -> list[dict]:
    url = cfg.get("base_url") or URL
    room = cfg.get("room", "")
    day = WINDOW_START - timedelta(days=1)
    items, seen_days = [], set()
    for _ in range(int(cfg.get("max_pages", 6))):
        r = ctx.post_form(url, {"room": room, "cYear": f"{day.year}", "cMonth": f"{day.month:02d}", "cDay": f"{day.day:02d}"})
        if not r.ok:
            ctx.stats["errors"].append(f"shrine_calendar: {r.status} start {day}")
            break
        got = cells(r.body, day)
        if not got or got[0][0] != day:
            ctx.stats["errors"].append(f"shrine_calendar: page for {day} starts at {got[0][0] if got else None}")
            if not got:
                break
        for d, sets in got:
            if d in seen_days:
                continue
            seen_days.add(d)
            for t, link, desc in sets:
                it = one_set(d, t)
                if it is None:
                    ctx.stats.setdefault("notes", []).append(f"shrine_calendar: set not read {d} {t[:60]}")
                    continue
                if WINDOW_START.isoformat() <= it["date"] <= (WINDOW_END + timedelta(days=1)).isoformat():
                    items.append({**it, "artist_url": link, "description": desc, "event_url": url, "source_url": url,
                                  "fetched_at": r.fetched_at})
        last = got[-1][0]
        if last >= WINDOW_END:
            break
        day = last + timedelta(days=1)
    return items
