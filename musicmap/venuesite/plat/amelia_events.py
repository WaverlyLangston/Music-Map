"""Amelia (WordPress booking plugin) events calendar — tier 2 reader. Side work (coverage-collectors, 2026-12-31),
NOT VETTED. First venue: Radegast Hall & Biergarten.

The calendar on the venue's page (`[ameliaeventscalendar]`) loads its events from the plugin's public endpoint
`/wp-admin/admin-ajax.php?action=wpamelia_api&call=/events&dates[]=<from>&dates[]=<to>&page=<n>` (12 per page,
`count` = total). Each event: id, name, description (HTML), price, status, show, tags, periods [{periodStart,
periodEnd}] in the site's local time. One item per period. Events with `show: false` or a status other than
approved are dropped (a cancelled one is kept as cancelled). The site's robots.txt asks for a 60-second crawl delay,
which the fetcher keeps.

Routes: `route: plain` (v1, direct requests) or `route: render` (v2, Waverly 2026-12-31: a browser read). render opens
the venue's calendar page in headless Chromium as a visitor; if that page shows any bot check or verification
screen, the reader stops there and reports it (nothing is solved or waited out). Otherwise it reads the same events
endpoint from inside the loaded page, one page of 12 at a time, keeping the site's crawl delay between requests.

config: base (site root), route, exclude_title_all (regex, e.g. trivia and talks), dj_rx (regex on name+description that
marks a DJ night in extras.dj; how it shows is decided elsewhere).
"""
from __future__ import annotations

import html
import json
import re
from datetime import date

from ..settings import WINDOW_END, WINDOW_START

VERSION = 4   # v4: a no-act title takes the acts its description names after "ft"; v2: route render (browser read); v3: room from the location list, acts from the title


FT = re.compile(r"\s+(?:ft\.?|feat\.?|featuring)\s+", re.I)
BANDISH = re.compile(r"^the\s|\b(?:band|quartet|trio|quintet|players|orchestra|ensemble)$", re.I)


def title_acts(name: str, no_act_rx: str | None, desc: str | None = None) -> list[dict]:
    """Radegast titles name the act ('Lynn Ligammari Quartet'); 'Series ft Act' names the act after 'ft', and a band
    before it is kept too ('The Mooks ft Vic Ruggiero of The Slackers'). Titles matching no_act_rx name none."""
    t = re.sub(r"\s*\([^)]*\)\s*$", "", name).strip()
    if not t or (no_act_rx and re.search(no_act_rx, t, re.I)):
        # 'Radegast NYE' with description 'Double DJ NYE ft Goldkami & JHN SWN': the acts after 'ft' only
        m = re.search(r"\b(?:ft\.?|feat\.?|featuring)\s+(.{3,80}?)\s*(?:[.!]|$)", desc or "", re.I)
        if not m:
            return []
        names = [x.strip() for x in re.split(r"\s*(?:&|,|\band\b)\s*", m.group(1)) if x.strip()]
        return [{"name": n, "role": "headliner" if i == 0 else "support", "basis": "description ('ft ...')"}
                for i, n in enumerate(names[:4])]
    parts = FT.split(t, maxsplit=1)
    if len(parts) == 2:
        names = ([parts[0]] if BANDISH.search(parts[0].strip()) else []) + [parts[1]]
    else:
        names = [t]
    return [{"name": n.strip(), "role": "headliner" if i == 0 else "support", "basis": "event title"}
            for i, n in enumerate(names) if n.strip()]


def items_of(j: dict, base: str, page_url: str, dj_rx: str | None, rooms: dict | None = None,
             acts_from_title: bool = False, no_act_rx: str | None = None) -> list[dict]:
    out = []
    for e in (j.get("data") or {}).get("events") or []:
        if not e.get("show", True):
            continue
        st = (e.get("status") or "").lower()
        if st not in ("approved", "canceled", "cancelled", ""):
            continue
        desc = html.unescape(re.sub(r"<[^>]+>", " ", e.get("description") or ""))
        desc = re.sub(r"\s+", " ", desc).strip() or None
        name = re.sub(r"\s+", " ", e.get("name") or "").strip()
        dj = bool(dj_rx and re.search(dj_rx, f"{name} {desc or ''}", re.I))
        for per in e.get("periods") or []:
            s = (per.get("periodStart") or "").replace(" ", "T")
            en = (per.get("periodEnd") or "").replace(" ", "T")
            if not s:
                continue
            out.append({"title": name, "start": s, "end": en if en and en > s else None,
                        "room": (rooms or {}).get(e.get("locationId")),
                        "performers": (title_acts(name, no_act_rx, desc) or None) if acts_from_title else None,
                        "description": desc, "status_text": "cancelled" if st.startswith("cancel") else None,
                        "event_url": page_url, "source_event_id": f"{e.get('id')}|{per.get('id')}",
                        "source_url": page_url,
                        "extras": {"amelia_id": e.get("id"), "amelia_price": e.get("price"),
                                   "tags": [t.get("name") for t in e.get("tags") or [] if isinstance(t, dict)] or None,
                                   "dj": dj, "period_end_raw": per.get("periodEnd")}})
    return out


def _render(ctx, cfg: dict, a: str, b: str) -> list[dict]:
    import time
    from playwright.sync_api import sync_playwright
    from musicmap import config
    from ..adapters import VERIFY_RX
    base = cfg["base"].rstrip("/")
    page_url = cfg.get("page_url") or base
    delay = float(cfg.get("min_interval") or 60)
    items = []
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_context(user_agent=config.USER_AGENT, locale="en-US", timezone_id="America/New_York").new_page()
        r = pg.goto(page_url, wait_until="domcontentloaded", timeout=90_000)
        first = r.text() if r else ""
        pg.wait_for_timeout(3000)
        html = pg.content()
        ctx.stats["requests"] += 1
        ctx.stats["render_status"] = r.status if r else None
        if (r is None or r.status != 200 or VERIFY_RX.search(first[:20000]) or VERIFY_RX.search(html[:20000])
                or "amelia" not in html.lower()):
            ctx.stats["errors"].append(f"amelia_events render: the page showed a bot check or no calendar "
                                       f"(status {r.status if r else None}); stopped, nothing solved")
            br.close()
            return []
        rooms = {}
        try:      # the calendar's own location list (Bar Stage, Garden, ...): one request
            st, body = pg.evaluate("async (u) => { const r = await fetch(u, {credentials: 'same-origin'});"
                                   " return [r.status, await r.text()]; }",
                                   f"{base}/wp-admin/admin-ajax.php?action=wpamelia_api&call=/entities&types=locations&lite=true")
            ctx.stats["requests"] += 1
            rooms = {x.get("id"): x.get("name") for x in (json.loads(body).get("data") or {}).get("locations") or []}
        except Exception:  # noqa: BLE001
            ctx.stats["errors"].append("amelia_events: location list not read")
        page, total = 1, None
        while page <= 20:
            time.sleep(delay)
            u = f"{base}/wp-admin/admin-ajax.php?action=wpamelia_api&call=/events&dates[]={a}&dates[]={b}&page={page}"
            res = pg.evaluate("async (u) => { const r = await fetch(u, {credentials: 'same-origin'});"
                              " return [r.status, await r.text()]; }", u)
            ctx.stats["requests"] += 1
            st, body = res
            try:
                j = json.loads(body)
            except ValueError:
                ctx.stats["errors"].append(f"amelia_events render: page {page} status {st}, not JSON; stopped")
                break
            got = items_of(j, base, page_url, cfg.get("dj_rx"), rooms, bool(cfg.get("acts_from_title")), cfg.get("no_act_rx"))
            items += got
            total = (j.get("data") or {}).get("count") or 0
            n = len((j.get("data") or {}).get("events") or [])
            if not n or page * 12 >= total:
                break
            page += 1
        br.close()
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for it in items:
        it.update(fetched_at=now, extras={**it["extras"], "read": "browser"})
    ctx.stats["amelia_total"] = total
    return items


def collect(ctx, cfg: dict) -> list[dict]:
    base = cfg["base"].rstrip("/")
    api = f"{base}/wp-admin/admin-ajax.php"
    a = max(WINDOW_START, date.today()).isoformat() if isinstance(WINDOW_START, date) else str(WINDOW_START)
    b = WINDOW_END.isoformat() if isinstance(WINDOW_END, date) else str(WINDOW_END)
    if cfg.get("route") == "render":
        return _render(ctx, cfg, a, b)
    items, page, total = [], 1, None
    while page <= 20:
        p = ctx.get(f"{api}?action=wpamelia_api&call=/events&dates[]={a}&dates[]={b}&page={page}")
        if not p.ok:
            ctx.stats["errors"].append(f"amelia_events: {p.status} page {page}")
            break
        try:
            j = json.loads(p.body)
        except ValueError:
            ctx.stats["errors"].append(f"amelia_events: page {page} is not JSON")
            break
        got = items_of(j, base, cfg.get("page_url") or base, cfg.get("dj_rx"))
        for it in got:
            it["fetched_at"] = p.fetched_at
        items += got
        total = (j.get("data") or {}).get("count") or 0
        n = len((j.get("data") or {}).get("events") or [])
        if not n or page * 12 >= total:
            break
        page += 1
    ctx.stats["amelia_total"] = total
    return items
