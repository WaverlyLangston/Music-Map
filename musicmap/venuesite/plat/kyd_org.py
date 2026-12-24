"""KYD Labs organizer page (<org>.kydlabs.com) — tier 2 ticketing reader (genre round 2026-12-23; Brooklyn Monarch).

The organizer page carries a schema.org ItemList of Events (name, start/end in UTC, location name, event url). Each
in-window event page embeds the event's data as escaped JSON: display_price per ticket tier ("$35.75", fees as KYD
shows them), display_doors_at ("6:30PM"). One organizer can sell for several rooms, so `include_room` (generic, on
the JSON-LD location name) keeps this venue's rows.
config: urls (the organizer page).
"""
from __future__ import annotations

import re

from ..adapters import expand_urls, in_window_guess, jsonld_items

VERSION = 1
PRICE_RX = re.compile(r'display_price\\\\?"\s*:\s*\\\\?"\$(\d+(?:\.\d\d)?)')
DOORS_RX = re.compile(r'display_doors_at\\\\?"\s*:\s*\\\\?"(\d{1,2}:\d\d\s*[AP]M)', re.I)


def page_fields(body: str) -> dict:
    ps = sorted({float(x) for x in PRICE_RX.findall(body or "")})
    d = DOORS_RX.search(body or "")
    out = {}
    if ps:
        out.update(price_min=ps[0], price_max=ps[-1], currency="USD",
                   price_text=f"${ps[0]:.2f}" + (f" - ${ps[-1]:.2f}" if ps[-1] != ps[0] else "") + " (KYD)")
    if d:
        out["doors_text"] = d.group(1)
    return out


def collect(ctx, cfg: dict) -> list[dict]:
    items = []
    for u in expand_urls(cfg):
        p = ctx.get(u)
        if not p.ok:
            ctx.stats["errors"].append(f"kyd_org: {p.status} {u}")
            continue
        items += jsonld_items(p.body, p.url, p.fetched_at)
    for it in items:
        if not it.get("event_url") or not in_window_guess(it):
            continue
        q = ctx.get(it["event_url"], max_age_h=24)
        if q.ok:
            it.update(page_fields(q.body))
    return items
