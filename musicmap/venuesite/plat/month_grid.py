"""Month-grid calendars whose day cells show only the day number ("4") — tier 2 helper for custom venue sites,
written for the side-work custom-site drafts (sidework/custom, NOT VETTED).

config: urls with {year} {mm} {month_name} {month_abbr}, expanded for each window month; the month a page was opened
        for gives the year and month of its day numbers.
  html: the built-in `html` selectors (item, title, time_text, event_url, ...), plus
  html.day_cell: CSS of the element that holds a day's cards and its day number
  html.day_number: CSS, inside that cell, of the day number
  html.skip_cell: optional CSS; cells matching it are another month's days shown in grey (skipped)
A card with no day number found is skipped (a blank beats a wrong date).
  offers: optional (Kaufman, 2026-12-21): read each in-window event's own page and take price and ticket link from its
          JSON-LD offers, skipping offers whose name or url matches offers.skip (subscriptions, packages); a price
          "25-89" is a range. offers.age: regex over the JSON-LD description whose match is kept as age_text.
"""
from __future__ import annotations

import calendar
import re

from bs4 import BeautifulSoup

from ..adapters import verification_page

from .. import adapters as AD

VERSION = 4


def _urls(cfg: dict) -> list[tuple[str, int, int]]:
    out = []
    for u in cfg.get("urls") or []:
        for y, m in AD.months_in_window():
            v = u.format(month_name=calendar.month_name[m], month_abbr=calendar.month_abbr[m], year=y, mm=f"{m:02d}",
                         m=m)
            if v not in [x[0] for x in out]:
                out.append((v, y, m))
    return out


def collect(ctx, cfg: dict) -> list[dict]:
    h = cfg["html"]
    items = []
    for url, y, m in _urls(cfg):
        p = ctx.get(url)
        if not p.ok:
            continue
        soup = BeautifulSoup(p.body, "lxml")
        if cfg.get("retry_empty") and not soup.select(h["item"]) and not verification_page(p.body):
            # opt-in (Kaufman, 2026-12-21): the site sometimes answers 200 with a short page that has no events;
            # wait and fetch the month once more, uncached (a 200 page, not a block)
            import time
            time.sleep(float(cfg["retry_empty"]))
            p2 = ctx.get(url, max_age_h=0)
            if p2.ok:
                p, soup = p2, BeautifulSoup(p2.body, "lxml")
        skip = {id(x) for x in soup.select(h["skip_cell"])} if h.get("skip_cell") else set()
        for cell in soup.select(h["day_cell"]):
            if id(cell) in skip:
                continue
            dn = cell.select_one(h["day_number"])
            mt = re.search(r"\d{1,2}", dn.get_text(" ", strip=True)) if dn is not None else None
            if not mt or not 1 <= int(mt.group(0)) <= calendar.monthrange(y, m)[1]:
                continue
            day = f"{y}-{m:02d}-{int(mt.group(0)):02d}"
            for c in cell.select(h["item"]):
                it = AD._item_from(c, p.url, h)
                if not (it.get("title") or it.get("performers")):
                    continue
                it["date"] = day
                it.update(source_url=p.url, fetched_at=p.fetched_at)
                items.append(it)
    if cfg.get("offers"):
        return _offers_pass(ctx, cfg, items)
    return AD.detail_pass(ctx, cfg, items)


_ROSTER = re.compile(r"^((?:[A-ZÀ-Ý][\w.'’-]+)(?:\s+(?:de|da|van|von|del|la|le|[A-ZÀ-Ý][\w.'’-]+)){1,4}),\s*"
                     r"(piano|violin|viola|cello|double bass|bass|bassoon|trumpet|trombone|french horn|horn|flute|"
                     r"oboe|clarinet|saxophones?|guitar|drums|percussion|harp|organ|harpsichord|mezzo-soprano|soprano|"
                     r"alto|tenor|bass-baritone|baritone|countertenor|conductor|vocals?|voice|accordion|tuba|mandolin)\.?$")


def _num(x) -> list[float]:
    return [float(v) for v in re.findall(r"\d+(?:\.\d+)?", str(x or ""))]


def _offers_pass(ctx, cfg: dict, items: list[dict]) -> list[dict]:
    from ...events import ld
    oc = cfg["offers"]
    skip = re.compile(oc.get("skip") or r"(?!x)x", re.I)
    for it in items:
        url = it.get("event_url")
        if not url or not AD.in_window_guess(it):
            continue
        p = ctx.get(url)
        if not p.ok:
            continue
        nodes = list(ld.events_in(p.body))
        if not nodes:
            continue
        n = nodes[0]
        offs = n.get("offers") or []
        offs = offs if isinstance(offs, list) else [offs]
        keep = [o for o in offs if isinstance(o, dict)
                and not skip.search(f"{o.get('name') or ''} {o.get('url') or ''}")]
        prices = [v for o in keep for k in ("price", "lowPrice", "highPrice") for v in _num(o.get(k))]
        if prices:
            it["price_min"], it["price_max"] = min(prices), max(prices)
            it["currency"] = next((o.get("priceCurrency") for o in keep if o.get("priceCurrency")), "USD")
        tk = next((str(o["url"]).strip() for o in keep if o.get("url")), None)
        if tk and not it.get("ticket_url"):
            it["ticket_url"] = tk
        if oc.get("roster") and not it.get("performers"):
            soup = BeautifulSoup(p.body, "lxml")
            box = soup.select_one(oc.get("roster_scope") or "#event .description")
            if box is not None:
                low = (it.get("title") or "").lower()
                ppl = []
                for ln in box.get_text("\n", strip=True).split("\n"):
                    m = _ROSTER.match(ln.strip())
                    if m:
                        who = m.group(1).strip()
                        ppl.append({"name": who, "role": "headliner" if who.lower() in low else "band",
                                    "instrument": m.group(2).lower()})
                if ppl and not any(x["role"] == "headliner" for x in ppl):
                    for x in ppl:
                        x["role"] = "headliner"
                it["performers"] = ppl
        if oc.get("age"):
            m = re.search(oc["age"], str(n.get("description") or ""), re.I)
            if m:
                it["age_text"] = m.group(0)
    return items
