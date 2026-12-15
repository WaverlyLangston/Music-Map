"""Calendar cards on WordPress theme pages — tier 2 helper for venue sites whose events come from the theme (no events
plugin, no dates in the REST API), written for the side-work WordPress drafts (sidework/wordpress, NOT VETTED).

Same selectors as the built-in `html` adapter (cfg["html"]: item, title, date, time_text, event_url, ...), plus:
  urls:            may use {month_name} ("December"), {month_abbr} ("Dec"), {year}, {mm} for each window month
  html.date_ancestor:    CSS of the element that holds a card and its date (a month-grid day cell)
  html.date_in_ancestor: CSS, inside that element, of the date text ("Dec 5"); used when the card has no date
  html.date_from_url:    regex on the card's event_url with named groups y, m, d (date only; time still from the card)
A card is skipped when it has neither a title nor performers, or no date could be found (a blank beats a wrong date).
"""
from __future__ import annotations

import calendar
import re

from bs4 import BeautifulSoup

from .. import adapters as AD

VERSION = 1


def _urls(cfg: dict) -> list[str]:
    out = []
    for u in cfg.get("urls") or []:
        if not re.search(r"\{(month_name|month_abbr|year|mm)\}", u):
            out.append(u)
            continue
        for y, m in AD.months_in_window():
            v = u.format(month_name=calendar.month_name[m], month_abbr=calendar.month_abbr[m], year=y, mm=f"{m:02d}")
            if v not in out:
                out.append(v)
    return out


def _ancestor(el, ids: set[int]):
    for p in el.parents:
        if id(p) in ids:
            return p
    return None


def collect(ctx, cfg: dict) -> list[dict]:
    h = cfg["html"]
    items = []
    for url in _urls(cfg):
        p = ctx.get(url)
        if not p.ok:
            continue
        soup = BeautifulSoup(p.body, "lxml")
        anc_ids = {id(x) for x in soup.select(h["date_ancestor"])} if h.get("date_ancestor") else set()
        for c in soup.select(h["item"]):
            it = AD._item_from(c, p.url, h)
            if not (it.get("title") or it.get("performers")):
                continue
            if h.get("date_from_url") and it.get("event_url"):
                m = re.search(h["date_from_url"], it["event_url"])
                if m:
                    it["date"] = f"{m['y']}-{m['m']}-{m['d']}"
            if not it.get("date") and anc_ids:
                a = _ancestor(c, anc_ids)
                d = a.select_one(h["date_in_ancestor"]) if a is not None and h.get("date_in_ancestor") else None
                if d is not None:
                    it["date"] = d.get_text(" ", strip=True)
            if not it.get("date"):
                continue
            it.update(source_url=p.url, fetched_at=p.fetched_at)
            items.append(it)
    return AD.detail_pass(ctx, cfg, items)
