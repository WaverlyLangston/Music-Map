"""Kissa Kissa (kissakissa.us/upcoming/) — tier 3 venue reader. Side work (coverage-collectors, 2026-12-31), NOT VETTED.

The upcoming page is server-rendered: one `li.kk-night[data-date]` per night, one `.kk-slot[data-kind]` per program
(kinds seen: se = special/listening night, dj = guest selector, vm = Verve Mondays, ct = Coltrane 100, cn = curated
night, closed). Each slot has the label (`.kk-tk`), the name (`h3.kk-tt`), the clock text (`.kk-time`: '7:00–11:00 PM',
'from 7:00 PM', 'doors 5:30 PM · needle 7:00 PM'), a subtitle, a body and the cover line (`.kk-free`). The page's
JSON-LD lists only some of these nights, so the cards are read.

Kissa Kissa plays records: every slot is marked `extras.dj = true` unless its own text says players perform live
(`extras.dj_basis` says why). How DJ nights show on the map is decided elsewhere (DJ rule, 2026-12-31); this reader only
marks them. Closed nights are dropped. Guest selectors are named in the title; no performer is split out of it.
"""
from __future__ import annotations

import re

from bs4 import BeautifulSoup

VERSION = 4   # v4: a slot with no link takes its night's own event page and that page's ticket links; v2: guest-selector list; v3: route render (the page adds booked nights by script), $ per person, sold out
LIVE_RX = re.compile(r"\b(?:the players perform|perform(?:s|ing)? live|live (?:performance|set|music)|in concert)\b", re.I)


def _t(el) -> str:
    return re.sub(r"\s+", " ", el.get_text(" ", strip=True)).strip() if el is not None else ""


def items_of(html: str, page_url: str) -> list[dict]:
    soup = BeautifulSoup(html or "", "lxml")
    out = []
    for li in soup.select("li.kk-night[data-date]"):
        d = li["data-date"]
        for i, sl in enumerate(li.select(".kk-slot")):
            kind = sl.get("data-kind") or ""
            if kind == "closed":
                continue
            title = _t(sl.select_one(".kk-tt"))
            if not title:
                continue
            label, tm, sub, body = (_t(sl.select_one(s)) for s in (".kk-tk", ".kk-time", ".kk-sub", ".kk-body"))
            cover = _t(sl.select_one(".kk-free"))
            pm = re.search(r"\$\s?(\d+(?:\.\d\d)?)\s*per person", sub)
            if pm and not re.search(r"\$\d", cover):
                cover = sub            # '$50 per person · all of it food and drink credit' (ticketed nights)
            sold = sl.select_one(".kk-so") is not None
            m = re.search(r"needle\s+(\d{1,2}(?::\d\d)?\s*[AP]M)", tm, re.I)
            time_text = m.group(1) if m else tm
            doors = re.search(r"doors\s+(\d{1,2}(?::\d\d)?\s*[AP]M)", tm, re.I)
            link = sl.select_one('a[href*="/upcoming/"]')
            if link is None and li.get("id"):     # NYE: the night's banner (#kk-<id>-banner) links its own event page
                link = soup.select_one(f'#kk-{li["id"]}-banner a[href]')
            res = sl.select_one("a.kk-res[href]")
            live = LIVE_RX.search(" ".join([title, sub, body]))
            out.append({"title": title, "date": d, "time_text": time_text,
                        "doors_text": doors.group(1) if doors else None,
                        "description": "\n".join(x for x in (sub, body) if x) or None,
                        "price_text": cover or None,
                        "price_min": float(pm.group(1)) if pm else None,
                        "price_max": float(pm.group(1)) if pm else None,
                        "status_text": "Sold out" if sold else None,
                        "free": True if not pm and re.search(r"\bfree\b|no cover", cover, re.I) else None,
                        "event_url": link["href"] if link else f"{page_url.rstrip('/')}/#{d}",
                        "ticket_url": res["href"] if res else None,
                        "source_event_id": f"{d}|{i}|{title}"[:200], "source_url": page_url,
                        "event_type": None,
                        "extras": {"kind": kind, "label": label or None, "time_raw": tm or None,
                                   "dj": not bool(live), "dj_basis": ("text says players perform: " + live.group(0)) if live
                                   else "records played on the house system (listening bar)"}})
    return out


MONTHS = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august",
                                       "september", "october", "november", "december"], 1)}


def _year_for(month: int, day: int, weekday: str, today) -> int | None:
    """'Friday, January 1' has no year: take this year or next, whichever matches the weekday and is not past."""
    from datetime import date
    wd = weekday.lower()[:3]
    for y in (today.year, today.year + 1):
        try:
            d = date(y, month, day)
        except ValueError:
            continue
        if d.strftime("%a").lower() == wd and d >= today:
            return y
    return None


def selector_items(html: str, page_url: str, today) -> list[dict]:
    """The guest-selector schedule (div.dj-entry and div.kk-booking-entry: date, 'H:MM PM ET', name, handle, note, reservation link)."""
    soup = BeautifulSoup(html or "", "lxml")
    out = []
    for en in soup.select("div.dj-entry, div.kk-booking-entry"):
        dd = en.select_one(".dj-date")
        info = en.select_one(".dj-info")
        if dd is None or info is None:
            continue
        parts = [_t(x) for x in dd.find_all("div", recursive=False)]
        m = next((re.match(r"(\w+),\s+([A-Za-z]+)\s+(\d{1,2})$", x) for x in parts if re.match(r"\w+,\s+[A-Za-z]+\s+\d", x)), None)
        tm = next((x for x in parts if re.search(r"\d\s*[AP]M", x, re.I)), None)
        if not m or m.group(2).lower() not in MONTHS:
            continue
        y = _year_for(MONTHS[m.group(2).lower()], int(m.group(3)), m.group(1), today)
        if not y:
            continue
        d = f"{y}-{MONTHS[m.group(2).lower()]:02d}-{int(m.group(3)):02d}"
        bits = [_t(x) for x in info.find_all("div", recursive=False)]
        name = bits[0] if bits else ""
        if not name:
            continue
        note = " · ".join(b for b in bits[1:] if b and not b.lower().startswith("reserve"))
        res = info.select_one("a[href*='toasttab'], a[href*='reserve']")
        out.append({"title": name, "date": d, "time_text": re.sub(r"\s*ET$", "", tm or "").strip() or None,
                    "description": note or None, "price_text": None, "free": None,
                    "event_url": f"{page_url.rstrip('/')}/#{d}", "ticket_url": res["href"] if res else None,
                    "source_event_id": f"{d}|selector|{name}"[:200], "source_url": page_url,
                    "extras": {"kind": "dj", "label": "Guest selector (selector list)", "dj": True,
                               "dj_basis": "guest selector: records on the house system"}})
    return out


def _render(u: str, ua: str) -> tuple[int, str]:
    """The page's own script adds booked nights (data-source="booking") to the calendar; read it as a browser shows it."""
    import time
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        pg = br.new_context(user_agent=ua, locale="en-US", timezone_id="America/New_York").new_page()
        r = pg.goto(u, wait_until="domcontentloaded", timeout=90_000)
        try:
            pg.wait_for_selector('.kk-slot[data-source="booking"]', timeout=30_000)
        except Exception:  # noqa: BLE001  (no booked nights this month: the static cards stand)
            pass
        time.sleep(2)
        status, html = (r.status if r else 0), pg.content()
        br.close()
    return status, html


def collect(ctx, cfg: dict) -> list[dict]:
    u = cfg.get("url", "https://kissakissa.us/upcoming/")
    from datetime import date, datetime
    if cfg.get("route") == "render":
        from musicmap import config
        try:
            status, html = _render(u, config.USER_AGENT)
        except Exception as e:  # noqa: BLE001
            ctx.stats["errors"].append(f"kissa_nights render: {type(e).__name__}: {e}"[:300])
            return []
        ctx.stats["requests"] = ctx.stats.get("requests", 0) + 1
        if status != 200 or re.search(r"verify you are human|cf-challenge", html[:20000], re.I):
            ctx.stats["errors"].append(f"kissa_nights render: {status} or a check page")
            return []

        class _P:
            body, url, fetched_at = html, u, datetime.now().astimezone().isoformat(timespec="seconds")
        p = _P()
    else:
        p = ctx.get(u)
        if not p.ok:
            ctx.stats["errors"].append(f"kissa_nights: {p.status} {u}")
            return []
    items = items_of(p.body, p.url)
    have = {(it["date"], re.sub(r"\W+", "", it["title"].lower())) for it in items}
    for it in selector_items(p.body, p.url, cfg.get("_today") or date.today()):
        if (it["date"], re.sub(r"\W+", "", it["title"].lower())) in have:
            ctx.stats["selector_dup"] = ctx.stats.get("selector_dup", 0) + 1
            continue
        items.append(it)
    pages: dict = {}
    for it in items:      # no reservation link on the card: the night's own page lists one ticket link per seating
        u2 = it.get("event_url") or ""
        if it.get("ticket_url") or "#" in u2 or "kissakissa.us" not in u2:
            continue
        if u2 not in pages:
            q = ctx.get(u2)
            pages[u2] = q.body if q.ok else ""
        soup = BeautifulSoup(pages[u2], "lxml")
        words = set(re.findall(r"[a-z]{4,}", it["title"].lower())) - {"year", "years", "with", "kissa"}
        best = None
        for a in soup.select('a[href*="toasttab.com"]'):
            slug = set(re.findall(r"[a-z]{4,}", a["href"].lower()))
            k = len(words & slug)
            if k and (best is None or k > best[0]):
                best = (k, a["href"])
        if best:
            it["ticket_url"] = best[1]
            it["extras"] = {**it["extras"], "ticket_basis": "the night's own event page"}
    for it in items:
        it["fetched_at"] = p.fetched_at
    if not items:
        ctx.stats["errors"].append("kissa_nights: no li.kk-night slots on the page")
    return items
