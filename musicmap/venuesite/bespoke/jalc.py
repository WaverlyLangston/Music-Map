"""Jazz at Lincoln Center (jazz.org): Dizzy's Club + main-stage halls — tier 4.

The JSON-LD on /dizzys/ has one Event per *run* (first night only), so it undercounts sets. The calendar page
`/concerts-events/calendar/` (Sugar Calendar block, server-rendered for the current month) has one cell per
performance: `data-eventurl` = the TNEW ticketing page of that performance (ticketing.jazz.org/<production>/<perf>),
`data-calendarsinfo` = calendar name ("Dizzy's" or "Main Stage Performances"; the config's `rooms` maps these to venue
ids), `<time datetime>` start/end (local, floating) and the title. Past days of the month are not shown.
Each production's ticketing page (once per production, robots allow it) adds the "PERFORMANCE LINEUP" block
("Name, instrument" lines) when it has one, plus a "With special guests:" block after it. v2: each performance's
ticketing page is read (cfg `per_performance: true`) for its price — the server-rendered seating options
("Table Seating: $30.00 - $60.00"; Dizzy's) — and "Sold Out!". Main Stage seat maps render their prices in JS only,
so Main Stage price stays empty. Crawl-delay 10 s.
"""
from __future__ import annotations

import html as H
import json
import re
from datetime import datetime

from bs4 import BeautifulSoup

from ..settings import WINDOW_END, WINDOW_START

URL = "https://jazz.org/concerts-events/calendar/"


def _txt(el) -> str:
    return re.sub(r"[\s\xa0]+", " ", el.get_text(" ", strip=True)).strip() if el else ""


def parse_calendar(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "lxml")
    out, seen = [], set()
    for c in soup.select(".sugar-calendar-block__calendar-month .sugar-calendar-block__event-cell[data-eventurl]"):
        times = [t.get("datetime") for t in c.select(".sugar-calendar-block__event-cell__time time")]
        if not times or not times[0]:
            continue
        try:
            cals = [x.get("name") for x in json.loads(c.get("data-calendarsinfo") or "{}").get("calendars", [])]
        except json.JSONDecodeError:
            cals = []
        url = c["data-eventurl"]
        key = (url, times[0])
        if key in seen:
            continue
        seen.add(key)
        title = _txt(c.select_one(".sugar-calendar-block__event-cell__title")) or H.unescape(c.get("title") or "")
        m = re.search(r"ticketing\.jazz\.org/(\d+)/(\d+)", url)
        out.append({"start": times[0], "end": times[1] if len(times) > 1 else None, "title": title,
                    "ticket_url": url, "room": H.unescape(cals[0]) if cals else None,
                    "production": m.group(1) if m else url, "perf_id": m.group(2) if m else None,
                    "time_raw": _txt(c.select_one(".sugar-calendar-block__event-cell__time"))})
    return out


def parse_lineup(html: str) -> tuple[list[dict], str | None, str | None]:
    """ticketing page -> (performers, title, description text)."""
    soup = BeautifulSoup(html, "lxml")
    title = _txt(soup.select_one(".tn-event-detail__title")) or None
    box = soup.select_one(".tn-event-detail__performance-details-container") or soup
    desc = _txt(box.select_one(".tn-event-detail__description")) or None
    h = next((x for x in box.find_all(["h3", "h4", "p", "strong"])
              if re.fullmatch(r"performance line\s*-?\s*up:?", _txt(x), re.I)), None)
    perfs = []
    blocks = []
    if h is not None:
        nxt = h.find_next(["p", "ul"])
        blocks.append((nxt, "unknown"))
        if nxt is not None:      # "With special guests:" then another block of lines
            g = nxt.find_next_sibling(["p", "ul"])
            if g is not None and re.fullmatch(r"with special guests?:?", _txt(g), re.I):
                blocks.append((g.find_next_sibling(["p", "ul"]), "band"))
    for nxt, grole in blocks:
        if nxt is not None:
            for br in nxt.find_all("br"):
                br.replace_with("\x00")
            for li in nxt.find_all("li"):
                li.append("\x00")
            for line in nxt.get_text("").split("\x00"):
                line = re.sub(r"[\s\xa0]+", " ", line).strip(" ,")
                if not line:
                    continue
                parts = [x.strip() for x in line.split(",")]
                name, rest = parts[0], parts[1:]
                if rest and re.fullmatch(r"(jr|sr|ii|iii|iv)\.?", rest[0], re.I):   # "Ulysses Owens, Jr., drums"
                    name, rest = f"{name}, {rest[0]}", rest[1:]
                inst = ", ".join(rest)
                if re.fullmatch(r"(tbd|tba|tbc)\.?", name, re.I):
                    continue
                if len(name.split()) > 6:
                    break
                perfs.append({"name": name, "instrument": inst or None, "role": grole, "guest": grole == "band"})
        desc = desc
    return perfs, title, desc


ZONE_RX = re.compile(r"(?:Table|Bar|General|Reserved|Standing)[A-Za-z ]*:\s*\$\s?(\d+(?:\.\d\d)?)(?:\s*-\s*\$\s?(\d+(?:\.\d\d)?))?")


def parse_price(html: str) -> dict:
    """performance page -> {price_text, min, max, sold_out}."""
    soup = BeautifulSoup(html, "lxml")
    opts = [_txt(o) for o in soup.select(".tn-zone-selector__option")]
    vals = [(float(m.group(1)), float(m.group(2) or m.group(1))) for o in opts for m in [ZONE_RX.search(o)] if m]
    sold = bool(re.search(r"\bsold\s*out!?", _txt(soup.select_one(".tn-event-detail") or soup), re.I)) and not vals
    if not vals:
        return {"price_text": None, "min": None, "max": None, "sold_out": sold}
    return {"price_text": "; ".join(o for o in opts if "$" in o)[:160], "min": min(v[0] for v in vals),
            "max": max(v[1] for v in vals), "sold_out": False}


def items_for(cells: list[dict], prods: dict[str, tuple], src: str, fetched_at: str | None,
              prices: dict | None = None) -> list[dict]:
    items = []
    for c in cells:
        perfs, _, desc = prods.get(c["production"], ([], None, None))
        if perfs and (perfs[0]["name"].split(",")[0].lower() in c["title"].lower()):
            perfs = [{**p, "role": "headliner" if i == 0 else "band"} for i, p in enumerate(perfs)]
        pr = (prices or {}).get(c["ticket_url"]) or {}
        items.append({
            "title": c["title"], "start": c["start"], "end": c["end"], "time_text": c["time_raw"],
            "event_url": c["ticket_url"], "ticket_url": c["ticket_url"], "ticket_platform": "jalc_tnew",
            "source_event_id": c["perf_id"] or c["ticket_url"], "performers": perfs, "billing_rule": False,
            "performers_text": "; ".join(f"{p['name']}, {p['instrument'] or ''}".rstrip(", ") for p in perfs) or None,
            "description": desc, "room": c["room"], "source_url": src, "fetched_at": fetched_at,
            "price_text": pr.get("price_text"), "price_min": pr.get("min"), "price_max": pr.get("max"),
            "currency": "USD" if pr.get("min") is not None else None,
            "status_text": "sold out" if pr.get("sold_out") else None,
            "extras": {"production": c["production"]},
        })
    return items


def collect(ctx, cfg: dict) -> list[dict]:
    url = cfg.get("url", URL)
    p = ctx.get(url)
    if not p.ok:
        return []
    cells = []
    for c in parse_calendar(p.body):
        d = datetime.fromisoformat(c["start"]).date()
        if WINDOW_START <= d <= WINDOW_END:
            cells.append(c)
    prods = {}
    if cfg.get("lineups", True):
        for c in cells:
            if c["production"] in prods:
                continue
            q = ctx.get(c["ticket_url"], max_age_h=24)
            prods[c["production"]] = parse_lineup(q.body) if q.ok else ([], None, None)
    prices = {}
    if cfg.get("per_performance"):
        for c in cells:
            q = ctx.get(c["ticket_url"], max_age_h=12)
            if q.ok:
                prices[c["ticket_url"]] = parse_price(q.body)
                if c["production"] not in prods or not prods[c["production"]][0]:
                    prods[c["production"]] = parse_lineup(q.body)
    return items_for(cells, prods, p.url, p.fetched_at, prices)
