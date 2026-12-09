"""Turntable Tickets (tickets.<venue>.com, assets-prod.turntabletickets.com) — tier 2.

The show list is a Vue app; its data comes from the public JSON endpoint the page itself calls:
  GET /api/performance/?booking=true&pagination=false&start_date=YYYY-MM-DD&end_date=YYYY-MM-DD
-> {"results": [performance]}: one per set with `datetime` (UTC), `show_id`, `button_text` ("6:00PM DINNER SHOW"),
`sold`, `availability_state`, and `show` {name, description (HTML), price_per_person [min, max]}.
Ticket link = the show/date page the list links to (`/shows/<show_id>/<YYYY-MM-DD>`). Performers come from the
description's lineup lines ("Name – instrument" paragraphs), never from the show name.
Config: `base` (https://tickets.smokejazz.com).
"""
from __future__ import annotations

import re
from datetime import timedelta

from bs4 import BeautifulSoup

from ..extract import parse_start
from ..settings import WINDOW_END, WINDOW_START

VERSION = 4


def lineup(desc_html: str | None) -> list[dict]:
    if not desc_html:
        return []
    soup = BeautifulSoup(desc_html, "lxml")
    out = []
    for p in soup.find_all("p"):
        t = re.sub(r"[\s\xa0]+", " ", p.get_text(" ", strip=True)).strip()
        m = re.match(r"^([^“”\"$:]{2,60}?)\s+[–—-]\s+([a-z][^$]{1,60})$", t)
        if not m or len(m.group(1).split()) > 5 or re.search(r"\d", m.group(1)):
            continue
        out.append({"name": m.group(1).strip(), "instrument": m.group(2).strip(), "role": "unknown"})
    return out


def _local(v):
    """Turntable datetimes are UTC ('2027-01-01T00:00:00Z' = 7 pm New York): convert explicitly, so a midnight-UTC
    start is not mistaken for a date-only value (v4)."""
    from datetime import datetime
    from zoneinfo import ZoneInfo
    try:
        dt = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return parse_start(v)
    if dt.tzinfo is None:
        return parse_start(v)
    dt = dt.astimezone(ZoneInfo("America/New_York"))
    return dt.date(), dt.strftime("%H:%M")


DAYS = {"mon": 0, "tue": 1, "wed": 2, "thu": 3, "fri": 4, "sat": 5, "sun": 6}


def day_prices(desc_html: str | None) -> dict[int, tuple[str, list[float]]]:
    """'$25.00 / $40.00 / $50.00 / $55.00 – Wed, Thu, Fri & Sun' lines -> {weekday: (line, [amounts])}."""
    out = {}
    if not desc_html:
        return out
    for p in BeautifulSoup(desc_html, "lxml").find_all("p"):
        t = re.sub(r"[\s\xa0]+", " ", p.get_text(" ", strip=True)).strip()
        m = re.match(r"^((?:\$\s?\d+(?:\.\d\d)?\s*[/|]?\s*)+)\s*[–—-]\s*(.+)$", t)   # '/' or '|' between tiers
        if not m:
            continue
        amounts = [float(x) for x in re.findall(r"\$\s?(\d+(?:\.\d\d)?)", m.group(1))]
        days = m.group(2).lower()
        keys = set()
        for a, b in re.findall(r"\b(mon|tue|wed|thu|fri|sat|sun)[a-z]*\.?\s*[–—-]\s*(mon|tue|wed|thu|fri|sat|sun)", days):
            i, j = DAYS[a], DAYS[b]                       # 'Mon – Wed' is a range
            keys |= {(i + k) % 7 for k in range(((j - i) % 7) + 1)}
        keys |= {DAYS[k] for k in re.findall(r"\b(mon|tue|wed|thu|fri|sat|sun)", days)}
        for k in keys:
            out[k] = (t, amounts)
    return out


def seating_prices(desc_html: str | None) -> dict[str, tuple[str, float]]:
    """Per-seating lines ('7:00 p.m. … Ticket (Base) = $350') -> {'19:00': (line, 350.0)} (NYE-style shows)."""
    from ..extract import times_in
    out = {}
    if not desc_html:
        return out
    text = BeautifulSoup(desc_html, "lxml").get_text("\n", strip=True)
    cur = None
    for ln in text.splitlines():
        ts = times_in(ln) if re.search(r"\d{1,2}(?::\d\d)?\s*[ap]\.\s?m\.?|\d{1,2}:\d\d\s*[ap]m", ln, re.I) else []
        if ts:
            cur = ts[0]
        m = re.search(r"ticket\s*\(base\)\s*=\s*\$\s?(\d+(?:\.\d\d)?)", ln, re.I)
        if m and cur and cur not in out:
            out[cur] = (ln.strip()[:120], float(m.group(1)))
    return out


def items_from(results: list[dict], base: str, src: str, fetched_at: str | None) -> list[dict]:
    items = []
    for r in results:
        show = r.get("show") or {}
        name = show.get("name")
        d, hhmm = _local(r.get("datetime"))
        if d is None:
            continue
        perfs = lineup(show.get("description"))
        if perfs and perfs[0]["name"].lower() in (name or "").lower():
            perfs = [{**p, "role": "headliner" if i == 0 else "band"} for i, p in enumerate(perfs)]
        ppp = [float(x) for x in show.get("price_per_person") or [] if x not in (None, "")]
        night = d - timedelta(days=1) if hhmm and int(hhmm[:2]) < 6 else d
        dp = day_prices(show.get("description")).get(night.weekday())
        price_text = dp[0] if dp else None
        if dp:
            ppp = dp[1]
        sp = seating_prices(show.get("description")).get(hhmm)
        if sp:                                     # a per-seating base price beats the show-wide range
            price_text, ppp = sp[0], [sp[1]]
        sold = r.get("sold") or r.get("availability_state") in ("sold_out", "soldout")
        items.append({
            "title": name, "start": f"{d.isoformat()}T{hhmm}:00" if hhmm else r.get("datetime"),
            "time_text": r.get("button_text"), "event_url": f"{base}/shows/{r.get('show_id')}/{night.isoformat()}",
            "ticket_url": f"{base}/shows/{r.get('show_id')}/{night.isoformat()}", "ticket_platform": "turntable",
            "source_event_id": r.get("id"), "price_min": min(ppp) if ppp else None,
            "price_max": max(ppp) if ppp else None, "currency": "USD" if ppp else None, "price_text": price_text,
            "performers": perfs, "billing_rule": False,
            "performers_text": "; ".join(f"{p['name']} – {p['instrument']}" for p in perfs) or None,
            "description": BeautifulSoup(show.get("description") or "", "lxml").get_text("\n", strip=True) or None, "status_text": "sold out" if sold else None,
            "source_url": src, "fetched_at": fetched_at,
            "extras": {k: v for k, v in {"availability": r.get("availability_state"),
                                         "residency": ", ".join(x.get("name") for x in r.get("residencies") or []
                                                                if x.get("name")) or None,
                                         "price_per_person": show.get("price_per_person")}.items() if v},
        })
    return items


def collect(ctx, cfg: dict) -> list[dict]:
    base = cfg["base"].rstrip("/")
    j, p = ctx.get_json(f"{base}/api/performance/",
                        params={"booking": "true", "pagination": "false", "start_date": WINDOW_START.isoformat(),
                                "end_date": (WINDOW_END + timedelta(days=1)).isoformat()})
    if not j:
        return []
    res = j.get("results", j) if isinstance(j, dict) else j
    return items_from(res, base, p.url, p.fetched_at)
