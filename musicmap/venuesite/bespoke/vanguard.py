"""Village Vanguard (villagevanguard.com) — tier 4.

The front page is the calendar: one `.event-details` block per engagement — h2 band name, h3 date range
("December 8 - December 13", or a single night "December 31 - "), a lineup of h4 lines "<strong>Name</strong> –
Instrument", and a SquadUp ticket button. The Monday Vanguard Jazz Orchestra block says "Every Monday Night" instead
of dates. The site shows no set times (except notes like "shows on New Year's Eve are at 9pm and 11pm", which give
one observation per time) and no prices (SquadUp does).
  * a residency gives one observation per night in its range (Mondays left to the VJO when a VJO block is listed);
  * a single-night block (NYE) replaces that night of an overlapping residency;
  * "Every Monday Night" gives every Monday from the fetch date to the window end (past Mondays are not on the page);
  * blocks without a date range or Monday tagline (the book) are skipped;
  * v4: the "Coming soon" block lists later weeks as h4 "February 9-14<strong>Name</strong>" + "with A, B, C" (no ticket
    links yet), closed weeks, and "We will reopen with the … on Monday, January 11";
  * v4: the FAQ gives the club's nightly show times ("8:00 p.m. and 10:00 p.m."), used when a block states none;
  * config `checked_nights`: nights read by hand on the club's ticket page, which needs a browser.
"""
from __future__ import annotations

import re
from datetime import date, datetime, timedelta

from bs4 import BeautifulSoup

from ..extract import lead_roles, NY, times_in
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
    return lead_roles(out, title)


SOON_RX = re.compile(r"^([A-Za-z]+ \d{1,2})\s*[–—\u2010\u2011-]\s*((?:[A-Za-z]+ )?\d{1,2})$")


def coming_soon(box, today: date) -> tuple[list[dict], list[tuple[date, date]]]:
    """-> (engagement blocks, closed ranges) of the 'Coming soon' list."""
    blocks, closed = [], []
    for h4 in box.select("h4"):
        strong = h4.find("strong")
        title = _txt(strong)
        raw = _txt(h4)
        rng = raw[:len(raw) - len(title)].strip() if title and raw.endswith(title) else ""
        m = SOON_RX.match(rng)
        if not m:
            continue
        start = _d(m.group(1), today)
        end = _d(m.group(2) if " " in m.group(2) else f"{m.group(1).split()[0]} {m.group(2)}", start) if start else None
        if not end or end < start or (end - start).days > 20:
            continue
        if re.fullmatch(r"closed", title, re.I):
            closed.append((start, end))
            continue
        nxt = h4.find_next_sibling(["h4", "p"])
        line = _txt(nxt) if nxt is not None and nxt.name == "p" else ""
        act = re.split(r":\s+", title)[0].strip()
        band = [x.strip() for x in re.split(r",\s*(?!jr\b|sr\b)|\s+and\s+", re.sub(r"^with\s+", "", line, flags=re.I), flags=re.I)] \
            if re.match(r"with\s", line, re.I) else []
        perfs = [{"name": act, "role": "headliner"}] + [{"name": x, "role": "band"} for x in band if x]
        blocks.append({"title": title, "ticket_url": None, "performers": perfs, "times": [], "sold": False, "note": None,
                       "range_raw": rng, "kind": "run", "start": start, "end": end})
    for m in re.finditer(r"reopen with (?:the )?(.+?) on (?:[A-Z][a-z]+day), ([A-Z][a-z]+ \d{1,2})", _txt(box)):
        d = _d(m.group(2), today)
        if d:
            blocks.append({"title": m.group(1), "ticket_url": None, "performers": [{"name": m.group(1), "role": "headliner"}],
                           "times": [], "sold": False, "note": None, "range_raw": m.group(2), "kind": "single",
                           "start": d, "end": d})
    return blocks, closed


def faq_times(html: str | None) -> list[str]:
    """'What time are the shows?' -> '8:00 p.m. and 10:00 p.m.'"""
    txt = re.sub(r"\s+", " ", BeautifulSoup(html or "", "lxml").get_text(" "))
    m = re.search(r"(\d{1,2}(?::\d\d)?) ?p\.?m\.? and (\d{1,2}(?::\d\d)?) ?p\.?m\.?(?= .{0,60}what time do the doors)", txt, re.I)
    return times_in(f"{m.group(1)} pm and {m.group(2)} pm") if m else []


def parse(html: str, url: str, today: date, nightly: list[str] | None = None, checked: list[dict] | None = None) -> list[dict]:
    soup = BeautifulSoup(html, "lxml")
    blocks, closed = [], []
    for c in checked or []:
        for x in c["dates"]:
            d = date.fromisoformat(str(x))
            blocks.append({"title": c["title"], "ticket_url": c.get("ticket_url"),
                           "performers": [{"name": c["title"], "role": "headliner"}], "times": [], "sold": False,
                           "note": None, "range_raw": f"read by hand {c['checked']}", "kind": "single", "start": d, "end": d})
    for b in soup.select(".event-details"):
        title = _txt(b.select_one("h2"))
        if re.match(r"coming soon", title, re.I):
            more, closed = coming_soon(b, today)
            held = {x["start"] for x in blocks if x["kind"] == "single"}
            blocks += [x for x in more if x["kind"] != "single" or x["start"] not in held]
            continue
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
        if not (WINDOW_START <= d <= WINDOW_END) or any(a <= d <= z for a, z in closed):
            continue
        slots = b["times"] or nightly or [None]
        for i, t in enumerate(slots):
            cal = d + timedelta(days=1) if t and int(t[:2]) < 6 else d
            items.append({
                "title": b["title"], "date": d.isoformat(), "start": f"{cal.isoformat()}T{t}:00" if t else None,
                "time_text": (b["note"] if b["times"] else "nightly show times from the club's FAQ") if t else None, "event_url": url, "ticket_url": b["ticket_url"],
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
    faq = ctx.get(url.rstrip("/") + "/faq", max_age_h=24)
    nightly = faq_times(faq.body) if faq.ok else []
    if not nightly:
        ctx.stats.setdefault("notes", []).append("vanguard: no show times found on the FAQ page")
    items = parse(p.body, p.url, today, nightly, cfg.get("checked_nights"))
    for it in items:
        it["fetched_at"] = p.fetched_at
    return items
