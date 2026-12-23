"""Shrine (shrinenyc.com/calendar_main.php?cYear=YYYY&cMonth=M) — genre round 2026-12-23, african / caribbean.

The month page is a table: each day cell has span.dy ('January 2'), then one <p><a id="tN"> per set, its text
'8pm-10pm: RADIO EXP - Blues / Raggae / Rock' or '10pm: DJ Dakar - REGGAE NEW YEAR', and hidden divs gN (image),
uN (the act's link) and xN (description). Time range -> start (and end); the text after the time is the title; the
part before ' - ' is the act. Shrine is free entry (no ticket links on the calendar).
v2: a set listed in a day's cell at 12am-5am is that night's late set: it is dated the next calendar day, so the
pipeline's night rule (a start before 06:00 belongs to the previous night) files it under the cell's day.
"""
from __future__ import annotations

import re
from datetime import date, timedelta

from bs4 import BeautifulSoup

from .. import adapters as AD

VERSION = 2
MONTHS = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august",
                                      "september", "october", "november", "december"], 1)}
ENTRY = re.compile(r"^\s*(\d{1,2}(?::\d\d)?\s*(?:[ap]m)?)(?:\s*-\s*(\d{1,2}(?::\d\d)?\s*[ap]m))?\s*:\s*(.+)$", re.I)


def parse(html: str, year: int, month: int, page_url: str) -> list[dict]:
    soup = BeautifulSoup(html, "lxml")
    out = []
    for td in soup.find_all("td"):
        dy = td.find("span", class_="dy")
        if not dy:
            continue
        m = re.match(r"([A-Za-z]+)\s+(\d{1,2})", dy.get_text(" ", strip=True))
        if not m or MONTHS.get(m.group(1).lower()) != month:
            continue
        d = date(year, month, int(m.group(2))).isoformat()
        for a in td.select("a[id^=t]"):
            txt = re.sub(r"\s+", " ", a.get_text(" ", strip=True))
            e = ENTRY.match(txt)
            if not e:
                continue
            st, en, title = e.group(1), e.group(2), e.group(3).strip()
            if not re.search(r"[ap]m", st, re.I):
                st += " " + (re.search(r"[ap]m", en or "pm", re.I).group(0))
            hm = re.match(r"(\d{1,2})(?::\d\d)?\s*([ap])m", st, re.I)
            h24 = (int(hm.group(1)) % 12) + (12 if hm.group(2).lower() == "p" else 0) if hm else 20
            day = (date.fromisoformat(d) + timedelta(days=1)).isoformat() if h24 < 6 else d
            n = a["id"][1:]
            link = td.find(id=f"u{n}")
            desc = td.find(id=f"x{n}")
            act = re.split(r"\s+-\s+", title, maxsplit=1)[0].strip()
            out.append({"title": title, "date": day, "time_text": st, "end_text": en,
                        "performers": [{"name": act, "name_basis": "title_split", "role": "headliner"}] if act else [],
                        "description": desc.get_text(" ", strip=True) if desc and desc.get_text(strip=True) else None,
                        "artist_url": ("https://" + link.get_text(strip=True)) if link and link.get_text(strip=True) and not link.get_text(strip=True).startswith("http") else (link.get_text(strip=True) if link else None),
                        "event_url": page_url, "source_url": page_url, "date_raw": dy.get_text(" ", strip=True), "night_text": d})
    return out


def collect(ctx, cfg: dict) -> list[dict]:
    base = cfg.get("base_url") or "https://shrinenyc.com/calendar_main.php"
    items = []
    for y, m in AD.months_in_window():
        u = f"{base}?cYear={y}&cMonth={m}"
        p = ctx.get(u)
        if not p.ok:
            ctx.stats["errors"].append(f"shrine_calendar: {p.status} {u}")
            continue
        got = parse(p.body, y, m, u)
        if not got:
            ctx.stats["errors"].append(f"shrine_calendar: nothing read for {y}-{m:02d}")
        items += got
    return items
