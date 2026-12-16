"""Cards whose date box can hold one or more date lines (one show per line) — tier 2 helper for small custom venue
sites, written for the side-work custom-site drafts (sidework/custom, NOT VETTED). Built for Wix repeaters, where a
card has a title box, a date box ("Friday, December 18 | 11:00 AM" / "Friday, December 18 | 12:30 PM") and links.

config: urls; item: CSS selector for one card; title: selector for the title box (its text lines are joined with a
        space; title_skip: regex for lines to drop, such as a kicker "FOR SCHOOLS"); dates: selector for the date box;
        date_line: regex on one line of the date box with a named group date and an optional group time (cards whose
        date box has no matching line, such as an exhibition's "On View" range, are skipped);
        event_url / ticket_url: "selector@attr" as in the html adapter.
"""
from __future__ import annotations

import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

VERSION = 1


def _lines(el) -> list[str]:
    return [x.strip() for x in el.get_text("\n", strip=True).split("\n") if x.strip()] if el else []


def _attr(card, spec, base):
    if not spec:
        return None
    sel, attr = spec.rsplit("@", 1) if "@" in spec else (spec, "href")
    x = card.select_one(sel)
    return urljoin(base, x.get(attr)) if x is not None and x.get(attr) else None


def collect(ctx, cfg: dict) -> list[dict]:
    items = []
    for url in cfg.get("urls") or []:
        p = ctx.get(url)
        if not p.ok:
            continue
        soup = BeautifulSoup(p.body, "lxml")
        for card in soup.select(cfg["item"]):
            tl = [ln for ln in _lines(card.select_one(cfg["title"]))
                  if not (cfg.get("title_skip") and re.search(cfg["title_skip"], ln, re.I))]
            title = " ".join(tl).strip()
            if not title:
                continue
            ev, tk = _attr(card, cfg.get("event_url"), p.url), _attr(card, cfg.get("ticket_url"), p.url)
            for ln in _lines(card.select_one(cfg["dates"])):
                m = re.search(cfg["date_line"], ln, re.I)
                if not m:
                    continue
                g = m.groupdict()
                it = {"title": title, "date": g["date"], "time_text": g.get("time"),
                      "source_url": p.url, "fetched_at": p.fetched_at}
                if ev:
                    it["event_url"] = ev
                if tk:
                    it["ticket_url"] = tk
                items.append(it)
    return items
