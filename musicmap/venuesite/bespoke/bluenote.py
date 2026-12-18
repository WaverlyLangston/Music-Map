"""Blue Note New York (bluenotejazz.com/nyc) — tier 4.

The site is WordPress with its own "event-discovery" theme (not the TicketWeb plugin markup, though event pages live
under /nyc/tm-event/ and sell through TicketWeb):
  1. month calendar `/nyc/shows/?calendar_view&month=M&yr=Y` (server-rendered table): one block per run per day with
     title, event-page link, set times and room ("Blue Note Jazz Club");
  2. each run's event page once: one `li.event` per *upcoming* set (day, time, doors, TicketWeb buy link). Sets that
     have passed drop off the event page, so the calendar is the list of record and the event page adds doors and
     ticket links where it still lists the set.
The site shows no ticket price (TicketWeb does); the "$20 Minimum Per Person" line is a food/drink minimum and goes
to extras. Performers come only from a lineup block ("Trumpet / Bandleader: Chris Botti" lines, with optional
"(Dec 10 – Dec 27)" date qualifiers) when the page has one; never from the title.
"""
from __future__ import annotations

import re
from datetime import date, timedelta

from bs4 import BeautifulSoup

from ..extract import times_in
from ..plat.squarespace_events import INSTR_RX
from ..settings import WINDOW_END, WINDOW_START

BASE = "https://www.bluenotejazz.com/nyc"
MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov",
                                      "dec"], 1)}


def _txt(el) -> str:
    return re.sub(r"\s+", " ", el.get_text(" ", strip=True)).strip() if el else ""


def _months() -> list[tuple[int, int]]:
    out, d = [], WINDOW_START.replace(day=1)
    while d <= WINDOW_END:
        out.append((d.year, d.month))
        d = (d.replace(day=28) + timedelta(days=4)).replace(day=1)
    return out


def parse_calendar(html: str, year: int, month: int) -> list[dict]:
    """-> [{date, title, url, times: ['20:00', ...], time_text, room}] for the month's cells."""
    soup = BeautifulSoup(html, "lxml")
    out = []
    for td in soup.select(".mini_calendar td"):
        dn = td.select_one(".day")
        if not dn or not _txt(dn).isdigit():
            continue
        d = date(year, month, int(_txt(dn)))
        for w in td.select(".day-wrap"):
            a = w.select_one("h3 a[href]")
            if not a:
                continue
            tt = " & ".join(_txt(t) for t in w.select(".showtimes time"))
            out.append({"date": d, "title": _txt(a), "url": a["href"], "times": times_in(tt), "time_text": tt,
                        "room": _txt(w.select_one(".venue")) or None})
    return out


def _md(text: str, near: date) -> date | None:
    m = re.search(r"\b([A-Z][a-z]{2})[a-z]*\.?\s+(\d{1,2})\b", text)
    if not m or m.group(1).lower() not in MONTHS:
        return None
    mo, dd = MONTHS[m.group(1).lower()], int(m.group(2))
    cands = []
    for y in (near.year - 1, near.year, near.year + 1):
        try:
            cands.append(date(y, mo, dd))
        except ValueError:
            pass
    return min(cands, key=lambda c: abs((c - near).days)) if cands else None


def _in_qualifier(q: str, night: date) -> bool:
    """'(Dec 10 – Dec 27)', '(Dec 19)', '(Dec 10 -18)', '(Dec 10 – Dec 20, Dec 28 – Jan 3)' -> does night fall in it.
    An unreadable qualifier keeps the musician (listed for the run)."""
    parts = [p for p in re.split(r",|&|\band\b", q) if p.strip()]
    seen = False
    for p in parts:
        ends = re.split(r"\s*[–—-]\s*", p.strip())
        a = _md(ends[0], night)
        if a is None:
            continue
        seen = True
        if len(ends) > 1:
            e = ends[1].strip()
            b = _md(e, night) if re.search(r"[A-Za-z]", e) else (
                a.replace(day=int(re.sub(r"\D", "", e))) if re.sub(r"\D", "", e) else a)
        else:
            b = a
        if b < a:
            b = date(b.year + 1, b.month, b.day)
        if a <= night <= b:
            return True
    return not seen


def lineup(desc_el, night: date, title: str) -> list[dict]:
    """Lineup lines 'Instrument: Name (dates)' in the description's first paragraph (>= 2 such lines)."""
    if desc_el is None:
        return []
    p = desc_el.find("p")
    if p is None:
        return _lineup_parens(desc_el.get_text(" "))
    for br in p.find_all("br"):
        br.replace_with("\x00")
    lines = [re.sub(r"[\s\xa0]+", " ", x).strip() for x in p.get_text("").split("\x00")]
    rx = re.compile(r"^([A-Za-z][A-Za-z /&.'-]{1,40}):\s*([^():$]+?)\s*(\(([^)]*)\))?$")
    hits = [rx.match(x) for x in lines if x]
    if sum(1 for h in hits if h) < 2:
        return _lineup_name_first(lines, night, title) or _lineup_parens(desc_el.get_text(" "))
    out = []
    for h in hits:
        if not h:
            continue
        inst, name, qual = h.group(1).strip(), h.group(2).strip(), h.group(4)
        if qual and not _in_qualifier(qual, night):
            continue
        lead = bool(re.search(r"leader|\bled by\b", inst, re.I)) or name.lower() == title.lower()
        out.append({"name": name, "role": "headliner" if lead else "band",
                    "instrument": re.sub(r"\s*/\s*bandleader|\s*/\s*leader", "", inst, flags=re.I).strip()})
    if not any(x["role"] == "headliner" for x in out):
        out = [{**x, "role": "unknown"} for x in out]
    return out


NAME_FIRST = re.compile(r"^(?P<name>[A-Z][A-Za-z.'’ -]{1,40}?)\s*[–—-]\s*(?P<inst>[A-Za-z][A-Za-z /&,'-]{1,40}?)"
                        r"(?:\s+(?P<q>\d{1,2}/\d{1,2}(?:\s*(?:&|,|and|[–—-])\s*\d{1,2}/\d{1,2})*))?$")


def _in_md_qualifier(q: str, night: date) -> bool:
    """'12/4 & 12/5', '12/4-12/6' -> does night fall in it (year from the night)."""
    md = lambda t: date(night.year, int(t.split("/")[0]), int(t.split("/")[1]))
    for part in re.split(r"\s*(?:&|,|and)\s*", q):
        ends = re.split(r"\s*[–—-]\s*", part.strip())
        try:
            a, b = md(ends[0]), md(ends[-1])
        except (ValueError, IndexError):
            return True
        if a <= night <= b:
            return True
    return False


def _lineup_name_first(lines: list[str], night: date, title: str) -> list[dict]:
    """Second form: 'Name – Instrument [12/4 & 12/5]' lines (>= 2 such lines), v2."""
    hits = [NAME_FIRST.match(x) for x in lines if x]
    if sum(1 for h in hits if h) < 2:
        return []
    out = []
    for h in hits:
        if not h:
            continue
        if h.group("q") and not _in_md_qualifier(h.group("q"), night):
            continue
        name = h.group("name").strip()
        out.append({"name": name, "role": "headliner" if name.lower() == title.lower() else "band",
                    "instrument": h.group("inst").strip()})
    if not any(x["role"] == "headliner" for x in out):
        out = [{**x, "role": "unknown"} for x in out]
    return out


PAREN_ENTRY = re.compile(r"(?P<name>[A-ZÀ-Þ][\w.'’-]*(?:\s+[A-ZÀ-Þ][\w.'’-]*){1,4})\s*\((?P<inst>[^()]{3,50})\)")


def _lineup_parens(text: str) -> list[dict]:
    """Third form (v2, Waverly's note 2026-12-17): 'Featuring Francois Wiss (Guitar & Vocals) Bryan Vargas (Guitar & Vocals)'.
    At least two entries in a row, each with an instrument in brackets and nothing but separators between them."""
    text = re.sub(r"[\s\xa0\x00]+", " ", text)      # \x00: the line breaks lineup() marked
    run, best, end = [], [], None
    for m in PAREN_ENTRY.finditer(text):
        if not INSTR_RX.search(m.group("inst")):
            continue
        if end is not None and not re.fullmatch(r"[\s,;&•|/+-]*(?:and\s+|with\s+)?", text[end:m.start()], re.I):
            run = []
        name = re.sub(r"^(?:featuring|with|feat\.?)\s+", "", m.group("name"), flags=re.I)
        run.append({"name": name, "role": "unknown", "instrument": m.group("inst").strip()})
        end = m.end()
        best = run if len(run) > len(best) else best
    return best if len(best) >= 2 else []


def parse_event(html: str, url: str, near: date) -> dict:
    """-> {title, prefix, sets: {(date, 'HH:MM'): {doors, ticket_url, sold_out}}, minimum, desc_el, soup}"""
    soup = BeautifulSoup(html, "lxml")
    hdr = soup.select_one(".page-header")
    title = _txt(hdr.select_one("h1")) if hdr else ""
    prefix = _txt(hdr.select_one(".prefix-text")) if hdr else ""
    sets = {}
    for li in soup.select("li.event"):
        d = _md(_txt(li.select_one(".day")), near)
        t = (times_in(_txt(li.select_one(".time"))) or [None])[0]
        if d is None or t is None:
            continue
        a = li.select_one("a.buy-tickets[href]")
        sets[(d, t)] = {"doors": _txt(li.select_one(".doors")).strip("() ") or None,
                        "ticket_url": a["href"] if a else None,
                        "sold_out": bool(re.search(r"sold\s*out", _txt(li), re.I))}
    desc = soup.select_one(".event-description")
    # round 2: the act's links block sits outside the description; keep the page minus header / nav / footer
    # (links on most different shows, the club's own, are dropped by collect.act_links)
    body = BeautifulSoup(html, "lxml")
    for el in body.select("header, nav, footer, .site-header, .site-footer, script, style"):
        el.decompose()
    m = re.search(r"\$\s?\d+\s+minimum(?:\s+per\s+person)?", _txt(desc), re.I)
    a = re.search(r"[^.]*\ball[- ]ages\b[^.]*", _txt(desc), re.I)
    return {"title": title, "prefix": prefix or None, "sets": sets, "minimum": m.group(0) if m else None,
            "age_text": re.sub(r"all-ages", "all ages", a.group(0).strip(), flags=re.I) if a else None,
            "desc_el": desc, "links_html": str(body.body or body), "description": desc.get_text("\n", strip=True) if desc else None}


def items_for(cal: list[dict], pages: dict[str, dict], cal_url: str, fetched: dict[str, str]) -> list[dict]:
    items = []
    for c in cal:
        ev = pages.get(c["url"]) or {}
        slots = c["times"] or [None]
        for i, t in enumerate(slots):
            s = (ev.get("sets") or {}).get((c["date"], t)) or {}
            cal_day = c["date"] + timedelta(days=1) if t and int(t[:2]) < 6 else c["date"]
            perfs = lineup(ev.get("desc_el"), c["date"], ev.get("title") or c["title"]) if ev else []
            tk = s.get("ticket_url")
            m = re.search(r"/(\d{6,})", tk or "")
            items.append({
                "title": ev.get("title") or c["title"], "date": c["date"].isoformat(),
                "start": f"{cal_day.isoformat()}T{t}:00" if t else None, "time_text": c["time_text"],
                "doors_text": s.get("doors"), "event_url": c["url"], "ticket_url": tk,
                "ticket_platform": "ticketweb" if tk and "ticketweb" in tk else None,
                "source_event_id": m.group(1) if m else f"{c['url']}#{c['date']}#{t}",
                "performers": perfs, "billing_rule": False,
                "performers_text": "; ".join(f"{p['instrument']}: {p['name']}" for p in perfs) or None,
                "status_text": "sold out" if s.get("sold_out") else None, "room": c["room"],
                "age_text": ev.get("age_text"),
                "description": ev.get("description"), "source_url": cal_url, "fetched_at": fetched.get(cal_url),
                "html_for_links": ev.get("links_html") or (str(ev.get("desc_el")) if ev.get("desc_el") is not None
                                                           else None),
                "date_raw": c["date"].isoformat(),
                "extras": {k: v for k, v in {"series": ev.get("prefix"), "minimum": ev.get("minimum"),
                                             "set": i + 1 if len(slots) > 1 else None,
                                             "sets": len(slots)}.items() if v} or None,
            })
    return items


def collect(ctx, cfg: dict) -> list[dict]:
    base = cfg.get("base", BASE).rstrip("/")
    keep_rooms = set(cfg.get("keep_rooms") or [])
    cal, fetched = [], {}
    cal_url = None
    for y, m in _months():
        url = f"{base}/shows/?calendar_view&month={m}&yr={y}"
        p = ctx.get(url)
        if not p.ok:
            continue
        cal_url = cal_url or p.url
        fetched[p.url] = p.fetched_at
        for c in parse_calendar(p.body, y, m):
            if WINDOW_START <= c["date"] <= WINDOW_END and (not keep_rooms or c["room"] in keep_rooms):
                c["cal_url"] = p.url
                cal.append(c)
    pages = {}
    for u in dict.fromkeys(c["url"] for c in cal):
        q = ctx.get(u, max_age_h=12)
        if q.ok:
            near = min((c["date"] for c in cal if c["url"] == u))
            pages[u] = parse_event(q.body, u, near)
    out = []
    for cu in dict.fromkeys(c["cal_url"] for c in cal):
        out += items_for([c for c in cal if c["cal_url"] == cu], pages, cu, fetched)
    return out
