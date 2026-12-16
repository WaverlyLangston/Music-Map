"""Village Vanguard (villagevanguard.com) — tier 4.

The front page is the calendar: one `.event-details` block per engagement — h2 band name, h3 date range
("December 8 - December 13", or a single night "December 31 - "), a lineup of h4 lines "<strong>Name</strong> –
Instrument", and a SquadUp ticket button. The Monday Vanguard Jazz Orchestra block says "Every Monday Night" instead
of dates. The site shows no set times (except notes like "shows on New Year's Eve are at 9pm and 11pm", which give
one observation per time) and no prices (SquadUp does).
  * a residency gives one observation per night in its range (Mondays left to the VJO when a VJO block is listed);
  * a single-night block (NYE) replaces that night of an overlapping residency;
  * "Every Monday Night" gives every Monday from the fetch date to the window end (past Mondays are not on the page);
  * blocks without a date range or Monday tagline (the book, "Coming soon" lists) are skipped.
"""
from __future__ import annotations

import re
from datetime import date, datetime, timedelta

from bs4 import BeautifulSoup

from ..extract import NY, times_in
from ..settings import WINDOW_END, WINDOW_START

URL = "https://villagevanguard.com/"
MONTHS = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august",
                                      "september", "october", "november", "december"], 1)}


def _txt(el) -> str:
    return re.sub(r"\s+", " ", el.get_text(" ", strip=True)).strip() if el else ""


def _d(text: str, near: date) -> date | None:
    m = re.search(r"\b([A-Za-z]+)\s+(\d{1,2})\b", text)
    if not m or m.group(1).lower() not in MONTHS:
        return None
    mo, dd = MONTHS[m.group(1).lower()], int(m.group(2))
    cands = [date(y, mo, dd) for y in (near.year - 1, near.year, near.year + 1)]
    return min(cands, key=lambda c: abs((c - near).days))


def lineup(block, title: str) -> list[dict]:
    out = []
    for h4 in block.select(".event-short-description h4"):
        for s in h4.find_all("strong"):
            name = _txt(s).strip(" ;,")
            if not name or name.endswith(":"):
                continue
            after = ""
            for sib in s.next_siblings:
                t = sib.get_text(" ") if hasattr(sib, "get_text") else str(sib)
                if getattr(sib, "name", None) == "strong":
                    break
                after += t
            inst = re.sub(r"^[\s–—-]+", "", after.split(";")[0]).strip() or None
            out.append({"name": name, "instrument": inst})
    if not out:
        return []
    lead = out[0]["name"].lower() in title.lower() or out[0]["name"].split()[-1].lower() in title.lower()
    return [{**p, "role": ("headliner" if i == 0 else "band") if lead else "unknown"} for i, p in enumerate(out)]


def parse(html: str, url: str, today: date) -> list[dict]:
    soup = BeautifulSoup(html, "lxml")
    blocks = []
    for b in soup.select(".event-details"):
        title = _txt(b.select_one("h2"))
        h3 = b.select_one("h3")
        rng = _txt(h3)
        a = b.select_one("a.btn[href]")
        perfs = lineup(b, title)
        note = " ".join(_txt(p) for p in b.select(".event-short-description p"))
        times = times_in(note) if re.search(r"\bshows?\b.*\bat\b", note, re.I) else []
        # sold out only when the block's own ticket button says so (scrapercheck: Kenny Barron, VJO)
        sold = bool(re.search(r"\bsold\s*out\b", _txt(a) or "", re.I)) or bool(b.select_one(".sold-out, .soldout"))
        base = {"title": title, "ticket_url": a["href"] if a else None, "performers": perfs, "times": times, "sold": sold,
                "note": note or None, "range_raw": rng}
        if re.search(r"every monday", rng, re.I):
            blocks.append({**base, "kind": "monday"})
            continue
        parts = [p.strip() for p in re.split(r"\s+[–—\u2010\u2011-]\s*|\s*[–—\u2010\u2011-]\s+|\s*[–—\u2010\u2011-]$", rng)]
        start = _d(parts[0], today) if parts and parts[0] else None
        if start is None or not perfs:
            continue
        end = _d(parts[1], start) if len(parts) > 1 and parts[1] else start
        if end < start:
            end = date(end.year + 1, end.month, end.day)
        blocks.append({**base, "kind": "single" if end == start else "run", "start": start, "end": end})
    has_monday = any(b["kind"] == "monday" for b in blocks)
    singles = {b["start"] for b in blocks if b["kind"] == "single"}
    nights = []    # (date, block)
    for b in blocks:
        if b["kind"] == "monday":
            d = max(today, WINDOW_START)
            while d <= WINDOW_END:
                if d.weekday() == 0 and d not in singles:
                    nights.append((d, b))
                d += timedelta(days=1)
            continue
        d = b["start"]
        while d <= b["end"]:
            if not (b["kind"] == "run" and (d in singles or (has_monday and d.weekday() == 0))):
                nights.append((d, b))
            d += timedelta(days=1)
    items = []
    for d, b in nights:
        if not (WINDOW_START <= d <= WINDOW_END):
            continue
        slots = b["times"] or [None]
        for i, t in enumerate(slots):
            cal = d + timedelta(days=1) if t and int(t[:2]) < 6 else d
            items.append({
                "title": b["title"], "date": d.isoformat(), "start": f"{cal.isoformat()}T{t}:00" if t else None,
                "time_text": b["note"] if t else None, "event_url": url, "ticket_url": b["ticket_url"],
                "status_text": "sold out" if b.get("sold") else None,
                "ticket_platform": "squadup" if b["ticket_url"] and "squadup" in b["ticket_url"] else None,
                "source_event_id": f"{(b['ticket_url'] or b['title']).rstrip('/').rsplit('/', 1)[-1]}#{d}#{t or ''}",
                "performers": b["performers"], "billing_rule": False,
                "performers_text": "; ".join(f"{p['name']} – {p.get('instrument') or ''}".rstrip(" –")
                                             for p in b["performers"]) or None,
                "source_url": url, "date_raw": b["range_raw"],
                "extras": {k: v for k, v in {"engagement": b["range_raw"], "note": b["note"],
                                             "set": i + 1 if len(slots) > 1 else None}.items() if v},
            })
    return items


def collect(ctx, cfg: dict) -> list[dict]:
    url = cfg.get("url", URL)
    p = ctx.get(url)
    if not p.ok:
        return []
    today = datetime.fromisoformat(p.fetched_at).astimezone(NY).date() if p.fetched_at else date.today()
    items = parse(p.body, p.url, today)
    for it in items:
        it["fetched_at"] = p.fetched_at
    return items
