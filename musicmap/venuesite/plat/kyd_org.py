"""KYD Labs organizer page (<org>.kydlabs.com) — tier 2 ticketing reader (genre round 2026-12-23; Brooklyn Monarch).

The organizer page carries a schema.org ItemList of Events (name, start/end in UTC, location name, event url). Each
in-window event page embeds the event's data as escaped JSON, with ticket_types (name, sold_out, hidden, display_price: KYD's
all-in price). One organizer can sell for several rooms, so `include_room` (generic, on
the JSON-LD location name) keeps this venue's rows.
config: urls (the organizer page).
"""
from __future__ import annotations

import re

from ..adapters import expand_urls, in_window_guess, jsonld_items

VERSION = 2
TT_RX = re.compile(r'\{"id":"TT[^{}]*?"display_price":"\$(\d+(?:\.\d\d)?)"[^{}]{0,400}')


def tiers(body: str) -> list[dict]:
    """v2: the ticket types in the page's embedded data (name, description, sold_out, hidden, display_price)."""
    b = (body or "").replace('\\"', '"')
    out = []
    for m in TT_RX.finditer(b):
        s = m.group(0)
        g = lambda k: (re.search(rf'"{k}":"([^"]*)"', s) or [None, None])[1]
        out.append({"name": g("name") or "", "description": g("description") or "", "price": float(m.group(1)),
                    "sold_out": '"sold_out":true' in s, "hidden": '"hidden":true' in s})
    return out


def page_fields(body: str) -> dict:
    """Price range over the tiers a buyer can buy now (not sold out, not hidden, not a livestream); when every
    entry tier is sold out, the range of those tiers and status sold out. KYD prices are all-in. No doors: KYD shows
    buyers one time only (checker v3: the embedded doors field is not shown and can contradict the poster)."""
    ts = [t for t in tiers(body) if not t["hidden"] and not re.search(r"live ?stream|virtual|online",
                                                                       t["name"] + " " + t["description"], re.I)]
    on = [t["price"] for t in ts if not t["sold_out"]]
    ps = sorted(set(on or [t["price"] for t in ts]))
    out = {}
    if ps:
        out.update(price_min=ps[0], price_max=ps[-1], currency="USD",
                   price_text=f"${ps[0]:.2f}" + (f" - ${ps[-1]:.2f}" if ps[-1] != ps[0] else "") + " (KYD, all-in)")
    if ts and not on:
        out["status_text"] = "sold out"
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
