"""Zinc Bar (zincbar.com) — tier 4.

WordPress + The Events Calendar; the REST API (/wp-json/tribe/events/v1/events) lists every night as an all-day
event. Show times and the cover are only in the first lines of each description, e.g.
  "Showtimes: 7:00 PM & 8:30 PM | Tickets: $35 at the door"
  "Showtime: 7:00 PM Cover $35 RESERVATIONS | 9:00 PM to late no cover for our Vandojam Session"
One item per listed showtime (two sets = two observations); the time list stops at the first '|', 'Cover' or
'Tickets'. Price from the 'Tickets:'/'Cover' clause. No lineup field (performers empty), no ticket link.
"Club Closed ..." entries are not events and are skipped.
"""
from __future__ import annotations

import re

from ..extract import times_in
from ..plat._util import html_lines
from ..settings import WINDOW_END, WINDOW_START

SHOW_RX = re.compile(r"show\s*times?\s*:?\s*(.*?)(?=\||\bcover\b|\btickets?\b|$)", re.I)
PRICE_RX = re.compile(r"(?:\btickets?\s*:|\bcover\b)\s*([^|\n]*\$[^|\n]*)", re.I)


def parse_event(e: dict, source_url: str, fetched_at: str | None = None) -> list[dict]:
    from html import unescape
    title = unescape(e.get("title") or "").strip()
    if re.search(r"\bclosed\b", title, re.I):
        return []
    lines = html_lines(e.get("description"))
    head = " ".join(lines[:3])
    m = SHOW_RX.search(head)
    ttxt = m.group(1).strip() if m else None
    times = times_in(ttxt) if ttxt else []
    pm = PRICE_RX.search(head)
    ptxt = pm.group(1).strip() if pm else None
    date = (e.get("start_date") or "")[:10]
    base = {"title": title, "date": date, "event_url": e.get("url"), "source_event_id": e.get("id"),
            "price_text": ptxt, "description": "\n".join(lines) or None, "source_url": source_url,
            "fetched_at": fetched_at, "time_text": None,
            "extras": {"showtimes_raw": ttxt, "first_line": lines[0][:200] if lines else None}}
    if not e.get("all_day") and (e.get("start_date") or "")[11:16] not in ("", "00:00"):
        return [{**base, "start": e["start_date"].replace(" ", "T"), "time_text": ttxt}]
    if not times:
        return [base]
    return [{**base, "start": f"{date}T{t}:00", "time_text": ttxt,
             "source_event_id": f"{e.get('id')}-{t.replace(':', '')}" if len(times) > 1 else e.get("id")}
            for t in times]


def collect(ctx, cfg: dict) -> list[dict]:
    base = cfg.get("base", "https://www.zincbar.com").rstrip("/")
    items, page = [], 1
    while page <= 10:
        j, p = ctx.get_json(f"{base}/wp-json/tribe/events/v1/events",
                            params={"per_page": 50, "page": page, "start_date": f"{WINDOW_START} 00:00:00",
                                    "end_date": f"{WINDOW_END} 23:59:59"})
        if not j:
            ctx.stats["errors"].append(f"zincbar: no JSON page {page}")
            break
        for e in j.get("events") or []:
            items += parse_event(e, p.url, p.fetched_at)
        if page >= int(j.get("total_pages") or 1):
            break
        page += 1
    return items
