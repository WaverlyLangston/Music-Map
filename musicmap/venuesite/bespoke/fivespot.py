"""Five Spot Jazz — tier 4. /upcomingshows is a free-form Squarespace page (fluid-engine text and button blocks),
not an events collection. Blocks in page order: a text block opening 'DEC 09 (WED.) [BAND]' (or 'EVERY MONDAY
[NAME]') starts a show; its lineup lines ('Name - Instrument 🔗Web'), its time line ('8PM-10PM (Doors Open:
5:30PM)'), any further text blocks (price notes) and the button that follows (RESV. = Resy reservation, SOLD OUT,
or a ticket link) belong to it until the next show heading. 'EVERY MONDAY' expands to the Mondays from the fetch date
to the end of the window. /pastshows is a video archive, not a calendar.
"""
from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from ..extract import NY, times_in
from ..plat.squarespace_events import TICKET_HOSTS, html_lines, parse_lineup, price_line
from ..settings import WINDOW_END, WINDOW_START

URL = "https://www.fivespotjazz.com/upcomingshows"
MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov",
                                      "dec"], 1)}
DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
HEAD_RX = re.compile(r"^\s*(?:(?P<mon>JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)[A-Z]*\.?\s+(?P<day>\d{1,2})\b|"
                     r"EVERY\s+(?P<every>MONDAY|TUESDAY|WEDNESDAY|THURSDAY|FRIDAY|SATURDAY|SUNDAY)S?\b)", re.I)


def _year_for(mo: int, d: int, today: date) -> date:
    cands = [date(y, mo, d) for y in (today.year - 1, today.year, today.year + 1)]
    return min(cands, key=lambda c: abs((c - today).days))


def _block_lines(b) -> list[str]:
    b = BeautifulSoup(str(b), "lxml")
    for a in b.select("a"):
        a.decompose()                       # link labels ('Web', 'IG') are not text of the show
    return [re.sub(r"\s*🔗\s*", " ", ln).strip() for ln in html_lines(b) if ln.replace("🔗", "").strip()]


def parse_page(html: str, page_url: str, fetched_at: str | None = None) -> list[dict]:
    soup = BeautifulSoup(html, "lxml")
    today = datetime.fromisoformat(fetched_at).astimezone(NY).date() if fetched_at else date.today()
    shows, cur = [], None
    for b in (soup.select_one("main") or soup).select(".sqs-block-html, .sqs-block-button"):
        if "sqs-block-button" in (b.get("class") or []):
            if cur is None:
                continue
            a = b.select_one("a[href]")
            if not a:
                continue
            lab, u = a.get_text(" ", strip=True), urljoin(page_url, a["href"])
            cur["buttons"].append((lab, u))
            continue
        lines = _block_lines(b)
        if not lines:
            continue
        head = " ".join(lines[:2])
        m = HEAD_RX.match(head)
        if m:
            cur = {"head": head, "m": m, "lines": lines, "buttons": [], "links": [a["href"] for a in b.select("a[href]")]}
            shows.append(cur)
        elif cur is not None:
            cur["lines"] += lines
    items = []
    for s in shows:
        m = s["m"]
        bt = re.search(r"\[(.+?)\]", s["head"])
        title = bt.group(1).strip() if bt else HEAD_RX.sub("", s["head"]).strip(" -")
        if m.group("every"):
            wd = DAYS.index(m.group("every").lower())
            d = max(today, WINDOW_START)
            d += timedelta(days=(wd - d.weekday()) % 7)
            nights = []
            while d <= WINDOW_END:
                nights.append(d)
                d += timedelta(days=7)
        else:
            nights = [_year_for(MONTHS[m.group("mon").lower()[:3]], int(m.group("day")), today)]
        body = s["lines"][1:] if not bt or bt.group(0) in s["lines"][0] else s["lines"][2:]
        tline = next((ln for ln in body if re.search(r"\d\s*[ap]\.?m", ln, re.I) and not re.search(r"\$", ln)), None)
        doors_m = re.search(r"doors?\s*(?:open)?\s*:?\s*(\d{1,2}(?::\d{2})?\s*[ap]\.?m)", tline or "", re.I)
        ttxt = re.sub(r"\(.*?\)", "", tline or "").strip()
        ts = times_in(ttxt)
        perfs = parse_lineup([ln for ln in body if ln != tline])
        if not perfs:       # a lone performer line under the heading, e.g. 'Jihee Heo' for [JIHEE HEO]
            perfs = [{"name": ln.strip()} for ln in body if ln.strip().lower() == title.lower()][:1]
        for p in perfs:
            p["role"] = "headliner" if p["name"].lower() in title.lower() else "band"
        if perfs and not any(p["role"] == "headliner" for p in perfs):
            perfs = [{**p, "role": "unknown"} for p in perfs]
        ptxt = price_line(body)
        free = True if ptxt and re.search(r"no music charge|no cover|free\b", ptxt, re.I) else None
        tk = next(((u, plat) for lab, u in s["buttons"] for k, plat in TICKET_HOSTS.items() if k in u), (None, None))
        resv = next((u for lab, u in s["buttons"] if "resy.com" in u), None)
        sold = any(re.search(r"sold\s*out", lab, re.I) for lab, _ in s["buttons"])
        for n in nights:
            items.append({
                "title": title, "date": n.isoformat(),
                "start": f"{n.isoformat()}T{ts[0]}:00" if ts else None,
                "end": f"{n.isoformat()}T{ts[1]}:00" if len(ts) > 1 and int(ts[1][:2]) >= 6 else None,
                "time_text": tline, "doors_text": doors_m.group(1) if doors_m else None,
                "date_raw": s["head"][:60], "event_url": page_url,
                "source_event_id": f"{n.isoformat()}|{title}"[:120],
                "ticket_url": tk[0], "ticket_platform": tk[1],
                "price_text": ptxt, "free": free,
                "performers": [dict(p) for p in perfs], "billing_rule": False,
                "performers_text": "; ".join(f"{p['name']} / {p['instrument']}" if p.get("instrument") else p["name"]
                                             for p in perfs) or None,
                "status_text": "sold out" if sold else None,
                "source_url": page_url, "fetched_at": fetched_at,
                "extras": {k: v for k, v in {"reservation_url": resv.replace(
                    re.search(r"date=[\d-]+", resv).group(0), f"date={n.isoformat()}") if resv and
                    re.search(r"date=[\d-]+", resv) else resv, "recurring": m.group("every")}.items() if v},
            })
    return items


def collect(ctx, cfg: dict) -> list[dict]:
    p = ctx.get(cfg.get("url", URL))
    if not p.ok:
        return []
    return [it for it in parse_page(p.body, p.url, p.fetched_at)
            if WINDOW_START <= date.fromisoformat(it["date"]) <= WINDOW_END]
