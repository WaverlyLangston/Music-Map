"""Per-PLATFORM event fetchers for venue sites that don't expose JSON-LD directly.

Each handler takes (fetcher, page_url, html) and returns RawEvent dicts in the
same shape as parsers.jsonld_events. Add a platform here once and every venue
using it is covered.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup

from ..fetch import Fetcher
from .parsers import excerpt, jsonld_events, next_data, price_from_text


def _base(**kw) -> dict:
    d = {"parser": None, "title": None, "start": None, "end": None, "doors": None, "status": None,
         "artists": [], "description_excerpt": None, "event_url": None, "venue_name": None,
         "venue_url": None, "venue_address": {}, "ticket_url": None}
    d.update(kw)
    return d


def squarespace(f: Fetcher, url: str, html: str) -> list[dict]:
    """Squarespace event collections expose ?format=json publicly."""
    p = f.get(url.split("?")[0] + "?format=json", max_age_h=12)
    if not p.ok or not p.body.lstrip().startswith("{"):
        return []
    data = p.json()
    items = data.get("upcoming") or data.get("items") or []
    out = []
    for it in items:
        if "startDate" not in it:
            continue
        ts = lambda ms: datetime.fromtimestamp(ms / 1000, tz=timezone.utc).isoformat() if ms else None
        body = it.get("body") or it.get("excerpt") or ""
        ev = _base(parser="squarespace", title=it.get("title"), start=ts(it.get("startDate")), end=ts(it.get("endDate")),
                   description_excerpt=excerpt(body), event_url=urljoin(url, it.get("fullUrl") or ""),
                   source_url=url)
        ev.update(price_from_text(excerpt(body, 5000) or ""))
        out.append(ev)
    return out


def eventbrite_org(f: Fetcher, url: str, html: str) -> list[dict]:
    """Follow embedded Eventbrite organizer / event links; their pages carry JSON-LD."""
    links = sorted(set(re.findall(r"https://www\.eventbrite\.com/(?:o|e)/[A-Za-z0-9\-_/]+", html)))[:15]
    out = []
    for l in links:
        p = f.get(l, max_age_h=12)
        if p.ok:
            for e in jsonld_events(p.body, l):
                e["parser"] = "eventbrite"
                out.append(e)
    return out


def dice(f: Fetcher, url: str, html: str) -> list[dict]:
    """Dice widget/venue links -> dice.fm venue or event pages (JSON-LD / __NEXT_DATA__)."""
    links = sorted(set(re.findall(r"https://dice\.fm/(?:venue|event)/[A-Za-z0-9\-_]+", html)))[:25]
    out = []
    for l in links:
        p = f.get(l, max_age_h=12)
        if not p.ok:
            continue
        evs = jsonld_events(p.body, l)
        if not evs:
            from ..sources.leads import nextjs_events
            evs = nextjs_events(next_data(p.body) or {}, l)
        for e in evs:
            e["parser"] = "dice"
        out += evs
    return out


def tixr(f: Fetcher, url: str, html: str) -> list[dict]:
    links = sorted(set(re.findall(r"https://(?:www\.)?tixr\.com/groups/[A-Za-z0-9\-_]+", html)))[:3]
    out = []
    for l in links:
        p = f.get(l, max_age_h=12)
        if p.ok:
            for e in jsonld_events(p.body, l):
                e["parser"] = "tixr"; out.append(e)
    return out


def seetickets(f: Fetcher, url: str, html: str) -> list[dict]:
    """SeeTickets white-label listing pages (HTML cards)."""
    links = sorted(set(re.findall(r"https://wl\.seetickets\.us/[A-Za-z0-9\-_/?=&]+", html)))[:3]
    out = []
    for l in links:
        p = f.get(l, max_age_h=12)
        if not p.ok:
            continue
        out += [dict(e, parser="seetickets") for e in jsonld_events(p.body, l)]
        soup = BeautifulSoup(p.body, "lxml")
        for card in soup.select(".seetickets-list-event-container, .event-info-block"):
            title = card.select_one(".title, .event-title, h3")
            date = card.select_one(".date, .event-date")
            time_ = card.select_one(".see-showtime, .showtime, .doortime-showtime")
            a = card.find("a", href=True)
            if title and date:
                ev = _base(parser="seetickets", title=title.get_text(" ", strip=True),
                           start=f"{date.get_text(' ', strip=True)} {time_.get_text(' ', strip=True) if time_ else ''}".strip(),
                           event_url=urljoin(l, a["href"]) if a else l, ticket_url=urljoin(l, a["href"]) if a else None,
                           source_url=l)
                ev.update(price_from_text(card.get_text(" ", strip=True)))
                out.append(ev)
    return out


def ticketweb(f: Fetcher, url: str, html: str) -> list[dict]:
    links = sorted(set(re.findall(r"https://www\.ticketweb\.com/venue/[A-Za-z0-9\-_/]+", html)))[:2]
    out = []
    for l in links:
        p = f.get(l, max_age_h=12)
        if p.ok:
            out += [dict(e, parser="ticketweb") for e in jsonld_events(p.body, l)]
    return out


HANDLERS = {"squarespace": squarespace, "eventbrite": eventbrite_org, "dice": dice, "tixr": tixr,
            "seetickets": seetickets, "ticketweb": ticketweb}
