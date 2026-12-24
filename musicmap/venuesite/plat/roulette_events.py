"""Roulette (roulette.org) — tier 1 venue reader (venue-specific round 2026-12-24).

List: the calendar pages (/calendar/, /calendar/page/N/) through the shared html adapter (config `html`, `urls`).
Each in-window event page then gives what the short calendar line lacks (checker, Roulette):
  .single-event-tickets spans  '$30 advance', '$35 doors', '$25 STUDENT/SENIOR ...', 'doors 7pm', 'Free w/ RSVP'
     -> price_min/max over the general advance/door prices (student, senior, member lines left out); free when the
        only price is free; doors from 'doors 7pm'
  'currently sold out' in the page -> sold out
  ticket link: the Buy Tickets button, else the first OvationTix link in the body (an RSVP)
"""
from __future__ import annotations

import re

from bs4 import BeautifulSoup

from ..adapters import html as html_list, in_window_guess

VERSION = 2
CONC_RX = re.compile(r"student|senior|member|child|kid|under \d|youth", re.I)


def page_fields(body: str) -> dict:
    soup = BeautifulSoup(body or "", "lxml")
    out = {}
    box = soup.select_one(".single-event-tickets")
    spans = [s.get_text(" ", strip=True) for s in box.select("span")] if box else []
    prices, free, doors = [], False, None
    for s in spans:
        dm = re.match(r"^doors\s+(\d{1,2}(?::\d\d)?)\s*([ap]m)?\b", s, re.I)
        if dm:
            doors = dm.group(1) + (dm.group(2) or "pm")   # v2: a bare 'doors 7' is an evening door time
            continue
        if re.search(r"\bfree\b", s, re.I) and not re.search(r"\$\s?\d", s):
            free = True
            continue
        if CONC_RX.search(s):
            continue
        for a, b in re.findall(r"\$\s?(\d+(?:\.\d\d)?)(?:\s*[-–]\s*\$?\s?(\d+(?:\.\d\d)?))?", s):
            prices += [float(a)] + ([float(b)] if b else [])   # v2: '$55-65 advance' is a range
    if prices:
        out.update(price_min=min(prices), price_max=max(prices), currency="USD", free=None,
                   price_text=" | ".join(x for x in spans if not re.match(r"^doors\b", x, re.I)))
    elif free:
        out.update(price_min=None, price_max=None, free=True, price_text="Free")
    if doors:
        out["doors_text"] = doors
    if re.search(r"currently sold out", body or "", re.I):
        out["status_text"] = "sold out"
    a = soup.select_one("a.single-purchase") or soup.select_one('.single-event-main a[href*="ovationtix.com"]') \
        or soup.select_one('a[href*="ovationtix.com"]')
    if a and a.get("href"):
        out["ticket_url"] = a["href"]
    return out


def collect(ctx, cfg: dict) -> list[dict]:
    items = html_list(ctx, cfg)
    for it in items:
        if not it.get("event_url") or not in_window_guess(it):
            continue
        q = ctx.get(it["event_url"], max_age_h=24)
        if q.ok:
            f = page_fields(q.body)
            if f.get("price_min") is not None or f.get("free"):
                it.pop("price_text", None)
            it.update(f)
    return items
