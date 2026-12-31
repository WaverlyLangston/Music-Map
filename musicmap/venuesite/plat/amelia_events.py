"""Amelia (WordPress booking plugin) events calendar — tier 2 reader. Side work (coverage-collectors, 2026-12-31),
NOT VETTED. First venue: Radegast Hall & Biergarten.

The calendar on the venue's page (`[ameliaeventscalendar]`) loads its events from the plugin's public endpoint
`/wp-admin/admin-ajax.php?action=wpamelia_api&call=/events&dates[]=<from>&dates[]=<to>&page=<n>` (12 per page,
`count` = total). Each event: id, name, description (HTML), price, status, show, tags, periods [{periodStart,
periodEnd}] in the site's local time. One item per period. Events with `show: false` or a status other than
approved are dropped (a cancelled one is kept as cancelled). The site's robots.txt asks for a 60-second crawl delay,
which the fetcher keeps.

config: base (site root), exclude_title_all (regex, e.g. trivia and talks), dj_rx (regex on name+description that
marks a DJ night in extras.dj; how it shows is decided elsewhere).
"""
from __future__ import annotations

import json
import re
from datetime import date

from ..settings import WINDOW_END, WINDOW_START

VERSION = 1


def items_of(j: dict, base: str, page_url: str, dj_rx: str | None) -> list[dict]:
    out = []
    for e in (j.get("data") or {}).get("events") or []:
        if not e.get("show", True):
            continue
        st = (e.get("status") or "").lower()
        if st not in ("approved", "canceled", "cancelled", ""):
            continue
        desc = re.sub(r"<[^>]+>", " ", e.get("description") or "")
        desc = re.sub(r"\s+", " ", desc).strip() or None
        name = re.sub(r"\s+", " ", e.get("name") or "").strip()
        dj = bool(dj_rx and re.search(dj_rx, f"{name} {desc or ''}", re.I))
        for per in e.get("periods") or []:
            s = (per.get("periodStart") or "").replace(" ", "T")
            en = (per.get("periodEnd") or "").replace(" ", "T")
            if not s:
                continue
            out.append({"title": name, "start": s, "end": en if en and en > s else None,
                        "description": desc, "status_text": "cancelled" if st.startswith("cancel") else None,
                        "event_url": page_url, "source_event_id": f"{e.get('id')}|{per.get('id')}",
                        "source_url": page_url,
                        "extras": {"amelia_id": e.get("id"), "amelia_price": e.get("price"),
                                   "tags": [t.get("name") for t in e.get("tags") or [] if isinstance(t, dict)] or None,
                                   "dj": dj, "period_end_raw": per.get("periodEnd")}})
    return out


def collect(ctx, cfg: dict) -> list[dict]:
    base = cfg["base"].rstrip("/")
    api = f"{base}/wp-admin/admin-ajax.php"
    a = max(WINDOW_START, date.today()).isoformat() if isinstance(WINDOW_START, date) else str(WINDOW_START)
    b = WINDOW_END.isoformat() if isinstance(WINDOW_END, date) else str(WINDOW_END)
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
