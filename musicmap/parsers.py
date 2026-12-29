"""Platform parsers. Order of attack on any page:

1. schema.org Event JSON-LD (most listing sites and many venue sites)
2. embedded framework state (__NEXT_DATA__ for Dice / RA style Next.js sites)
3. ticketing-widget detection (Dice, Eventbrite, Venuepilot, Tixr, SeeTickets,
   Squarespace, Ticketweb, ...) -> tells us which platform API/page to follow
4. custom per-venue parsers only for the remainder (musicmap/events/custom.py)

Every parser returns a list of RawEvent dicts with a common shape.
"""
from __future__ import annotations

import html as htmlmod
import json
import re
from typing import Any, Iterable
from urllib.parse import urljoin

from bs4 import BeautifulSoup

EXCERPT_CHARS = 200  # we keep only a short excerpt, never full descriptions

WIDGET_PATTERNS = {
    "dice": re.compile(r"(widgets\.dice\.fm|dice\.fm/(event|venue)/|DiceEventListWidget)", re.I),
    "eventbrite": re.compile(r"(eventbrite\.com/(e|o|tickets-external)/|eventbrite\.com/static/widgets)", re.I),
    "venuepilot": re.compile(r"(venuepilot\.(co|com)|vp-widget|tix\.venuepilot)", re.I),
    "tixr": re.compile(r"tixr\.com/(groups|e)/", re.I),
    "seetickets": re.compile(r"(seetickets\.us|wl\.seetickets)", re.I),
    "ticketweb": re.compile(r"ticketweb\.com/(event|venue)", re.I),
    "ticketmaster": re.compile(r"ticketmaster\.com/[^\"']*event/", re.I),
    "axs": re.compile(r"axs\.com/events/", re.I),
    "etix": re.compile(r"etix\.com/ticket/", re.I),
    "showclix": re.compile(r"showclix\.com/event/", re.I),
    "squarespace": re.compile(r"(static1\.squarespace\.com|Static\.SQUARESPACE_CONTEXT)", re.I),
    "wix": re.compile(r"(wix-events|static\.wixstatic\.com)", re.I),
    "opendate": re.compile(r"app\.opendate\.io", re.I),
    "prekindle": re.compile(r"prekindle\.com", re.I),
    "resident_advisor": re.compile(r"ra\.co/events/\d+", re.I),
    "tw_wordpress": re.compile(r'class="tw-section"', re.I),
    "wp_featured_cards": re.compile(r'class="event-date[^"]*"[^>]*>[^<]{3,40}</p>\s*<h\d', re.I),
}


def detect_platforms(html: str) -> list[str]:
    return [k for k, rx in WIDGET_PATTERNS.items() if rx.search(html)]


def excerpt(text: str | None, n: int = EXCERPT_CHARS) -> str | None:
    if not text:
        return None
    t = re.sub(r"\s+", " ", BeautifulSoup(htmlmod.unescape(str(text)), "lxml").get_text(" ")).strip()
    return (t[: n - 1] + "…") if len(t) > n else t


# ----------------------------------------------------------------- JSON-LD ---
def _iter_jsonld(soup: BeautifulSoup) -> Iterable[Any]:
    for tag in soup.find_all("script", type=lambda t: t and "ld+json" in t.lower()):
        raw = tag.string or tag.get_text() or ""
        raw = raw.strip()
        if not raw:
            continue
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            try:  # common breakage: trailing commas / control chars
                data = json.loads(re.sub(r",\s*([}\]])", r"\1", raw.replace("\n", " ")))
            except json.JSONDecodeError:
                continue
        yield data


def _flatten(node: Any) -> Iterable[dict]:
    if isinstance(node, list):
        for x in node:
            yield from _flatten(x)
    elif isinstance(node, dict):
        if "@graph" in node:
            yield from _flatten(node["@graph"])
        if node.get("@type") == "ItemList" and "itemListElement" in node:
            for li in node["itemListElement"]:
                yield from _flatten(li.get("item", li) if isinstance(li, dict) else li)
        yield node


def _types(node: dict) -> set[str]:
    t = node.get("@type", [])
    return set([t] if isinstance(t, str) else t)


EVENT_TYPES = {"Event", "MusicEvent", "ComedyEvent", "TheaterEvent", "DanceEvent",
               "SocialEvent", "Festival", "LiteraryEvent", "ScreeningEvent", "EducationEvent"}


def _text(v) -> str | None:
    if v is None:
        return None
    if isinstance(v, dict):
        return v.get("name") or v.get("@id")
    if isinstance(v, list):
        return _text(v[0]) if v else None
    return htmlmod.unescape(str(v)).strip() or None


def _address(loc: dict) -> dict:
    a = loc.get("address") or {}
    if isinstance(a, str):
        return {"street": a, "full": a}
    if isinstance(a, list):
        a = a[0] if a else {}
    street = _text(a.get("streetAddress"))
    city = _text(a.get("addressLocality"))
    region = _text(a.get("addressRegion"))
    zipc = _text(a.get("postalCode"))
    full = ", ".join([x for x in (street, city, region) if x]) + (f" {zipc}" if zipc else "")
    geo = loc.get("geo") or {}
    return {"street": street, "city": city, "region": region, "postal_code": zipc,
            "full": full or None,
            "lat": _num(geo.get("latitude")), "lon": _num(geo.get("longitude"))}


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _offers(node: dict) -> dict:
    offers = node.get("offers")
    if offers is None:
        return {}
    if isinstance(offers, dict):
        offers = [offers]
    prices, url, avail = [], None, None
    for o in offers:
        if not isinstance(o, dict):
            continue
        for k in ("price", "lowPrice", "highPrice"):
            p = _num(str(o.get(k, "")).replace("$", "").replace(",", "")) if o.get(k) not in (None, "") else None
            if p is not None:
                prices.append(p)
        url = url or _text(o.get("url"))
        avail = avail or _text(o.get("availability"))
    out = {"ticket_url": url, "availability": avail}
    if prices:
        out.update(price_min=min(prices), price_max=max(prices), is_free=max(prices) == 0)
    return out


def _performers(node: dict) -> list[str]:
    p = node.get("performer") or node.get("performers") or []
    if isinstance(p, dict):
        p = [p]
    names = []
    for x in p if isinstance(p, list) else [p]:
        n = x.get("name") if isinstance(x, dict) else _text(x)
        n = htmlmod.unescape(str(n)).strip() if n else None
        if n and re.match(r"https?://", n):  # performer given only as a URL/@id -> not a name
            continue
        if n and n not in names:
            names.append(n)
    return names


def _status(node: dict) -> str | None:
    s = _text(node.get("eventStatus"))
    if not s:
        return None
    s = s.rsplit("/", 1)[-1]
    return {"EventCancelled": "cancelled", "EventPostponed": "postponed",
            "EventRescheduled": "rescheduled", "EventMovedOnline": "moved_online",
            "EventScheduled": "scheduled"}.get(s, s.lower())


def jsonld_events(html: str, page_url: str) -> list[dict]:
    soup = BeautifulSoup(html, "lxml")
    out = []
    for data in _iter_jsonld(soup):
        for node in _flatten(data):
            if not (_types(node) & EVENT_TYPES):
                continue
            loc = node.get("location") or {}
            if isinstance(loc, list):
                loc = next((l for l in loc if isinstance(l, dict) and _types(l) & {"Place", "MusicVenue", "EventVenue", "BarOrPub", "NightClub"}), loc[0] if loc else {})
            if isinstance(loc, str):
                loc = {"name": loc}
            ev = {
                "parser": "jsonld",
                "title": _text(node.get("name")),
                "start": _text(node.get("startDate")),
                "end": _text(node.get("endDate")),
                "doors": _text(node.get("doorTime")),
                "status": _status(node),
                "artists": _performers(node),
                "description_excerpt": excerpt(node.get("description")),
                "event_url": urljoin(page_url, _text(node.get("url")) or page_url),
                "age_restriction": _text(node.get("typicalAgeRange")),
                "venue_name": _text(loc.get("name")),
                "venue_url": _text(loc.get("url") or loc.get("sameAs")),
                "venue_address": _address(loc) if isinstance(loc, dict) else {},
                "source_url": page_url,
            }
            ev.update(_offers(node))
            # facts from the full description (we keep only the excerpt)
            full = excerpt(node.get("description"), 10_000) or ""
            for k, v in price_from_text(full).items():
                if ev.get(k) is None:
                    ev[k] = v
            if not ev.get("doors"):
                m = DOORS_RX.search(full)
                ev["doors_text"] = m.group(1) if m else None
            out.append(ev)
    return out


# ------------------------------------------------------- __NEXT_DATA__ etc ---
def next_data(html: str) -> dict | None:
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(1))
    except json.JSONDecodeError:
        return None


def walk_dicts(node: Any) -> Iterable[dict]:
    if isinstance(node, dict):
        yield node
        for v in node.values():
            yield from walk_dicts(v)
    elif isinstance(node, list):
        for v in node:
            yield from walk_dicts(v)


# --------------------------------------------------------------- text bits ---
PRICE_RX = re.compile(r"\$\s?(\d{1,4}(?:\.\d{2})?)")
FREE_RX = re.compile(r"\b(free|no cover)\b", re.I)
AGE_RX = re.compile(r"\b(all ages|(?:18|21)\s?\+|(?:18|21) and over)(?!\w)", re.I)
DOORS_RX = re.compile(r"doors?\s*(?:open)?\s*(?:at|@|:)?\s*(\d{1,2}(?::\d{2})?\s*[ap]\.?m\.?)", re.I)
SHOW_RX = re.compile(r"(?:show|music|set)\s*(?:starts?)?\s*(?:at|@|:)?\s*(\d{1,2}(?::\d{2})?\s*[ap]\.?m\.?)", re.I)


def price_from_text(text: str) -> dict:
    out = {}
    if not text:
        return out
    prices = [float(p) for p in PRICE_RX.findall(text)]
    if prices:
        out["price_min"], out["price_max"] = min(prices), max(prices)
        adv = re.search(r"\$\s?(\d+)\s*(?:adv|advance)", text, re.I) or \
            re.search(r"(?:in\s+)?advance\s*:?\s*\$\s?(\d+)", text, re.I)
        door = re.search(r"\$\s?(\d+)\s*(?:dos|door|day of)", text, re.I) or \
            re.search(r"(?:at\s+(?:the\s+)?doors?|day of show)\s*:?\s*\$\s?(\d+)", text, re.I)
        if adv:
            out["price_advance"] = float(adv.group(1))
        if door:
            out["price_door"] = float(door.group(1))
    if FREE_RX.search(text) and not prices:
        out["is_free"] = True
    m = AGE_RX.search(text)
    if m:
        out["age_restriction"] = m.group(1).replace(" ", "")
    return out


# ---- moved from the LES pilot's sources/leads.py (used by collect/listings.py) ----
ZIP_RX = re.compile(r"\b(1[01]\d{3})(?:-\d{4})?\b")      # New York City ZIP codes


def _zip(s: str | None) -> str | None:
    m = ZIP_RX.search(s or "")
    return m.group(1) if m else None


def nextjs_events(nd: dict, page_url: str) -> list[dict]:
    """Generic walk over Next.js page state for event-like dicts with a venue (Dice/RA style)."""
    out = []
    for d in walk_dicts(nd):
        v = d.get("venue") or d.get("venues")
        if isinstance(v, list):
            v = v[0] if v else None
        if not (isinstance(v, dict) and (d.get("name") or d.get("title")) and
                (d.get("date") or d.get("startTime") or d.get("dates") or d.get("date_unix"))):
            continue
        loc = v.get("location") or {}
        addr = v.get("address")
        if isinstance(addr, dict):
            addr = ", ".join(str(x) for x in addr.values() if x)
        start = d.get("startTime") or d.get("date")
        if isinstance(d.get("dates"), dict):
            start = d["dates"].get("event_start_date") or start
        price = {}
        pr = d.get("price")
        if isinstance(pr, dict) and pr.get("currency", "USD") == "USD":
            amt = pr.get("amount") if pr.get("amount") is not None else pr.get("amount_from")
            if isinstance(amt, (int, float)):
                price = {"price_min": amt / 100, "is_free": amt == 0}
                if pr.get("amount_from") is not None and pr.get("amount") is None:
                    price["price_note"] = "from"
        out.append({**price,
            "parser": "nextjs", "title": d.get("name") or d.get("title"), "start": start,
            "end": d.get("endTime"), "doors": None, "status": d.get("status"),
            "artists": [a.get("name") for a in (d.get("artists") or d.get("lineup") or []) if isinstance(a, dict) and a.get("name")],
            "event_url": urljoin(page_url, d.get("perm_name") or d.get("contentUrl") or d.get("url") or ""),
            "venue_name": v.get("name"), "venue_url": urljoin(page_url, v.get("contentUrl") or v.get("url") or "") or None,
            "venue_address": {"full": addr, "postal_code": _zip(addr),
                              "lat": loc.get("lat") or loc.get("latitude"), "lon": loc.get("lng") or loc.get("longitude")},
            "source_url": page_url,
        })
    return out
