"""Helpers shared by listing / site collectors: ticketing platform IDs, socials, per-venue aggregation."""
from __future__ import annotations

import re
from urllib.parse import urlsplit, parse_qs

from . import schema

TICKET_PATTERNS = [
    ("dice", re.compile(r"dice\.fm/(?:venue|event)/([\w\-]+)", re.I)),
    ("eventbrite", re.compile(r"eventbrite\.com/(?:o|e)/[\w\-]*?-?(\d{6,})", re.I)),
    ("venuepilot", re.compile(r"(?:venuepilot\.(?:co|com)|tix\.venuepilot\.co)/(?:[\w\-]+/)*?(\d+|[\w\-]+)", re.I)),
    ("opendate", re.compile(r"(?:app\.)?opendate\.io/(?:v|e|c|venues?)/([\w\-]+)", re.I)),
    ("tixr", re.compile(r"tixr\.com/(?:groups|e)/([\w\-]+)", re.I)),
    ("seetickets", re.compile(r"seetickets\.us/(?:event|venue|wafform)?/?([\w\-/]+)", re.I)),
    ("ticketweb", re.compile(r"ticketweb\.com/(?:venue|event)/([\w\-/]+)", re.I)),
    ("axs", re.compile(r"axs\.com/(?:venues|events)/(\d+)", re.I)),
    ("shotgun", re.compile(r"shotgun\.live/(?:[a-z]{2}/)?(?:venues|events|festivals)/([\w\-]+)", re.I)),
    ("etix", re.compile(r"etix\.com/ticket/[pv]/(\d+)", re.I)),
    ("showclix", re.compile(r"showclix\.com/(?:event|venue)s?/([\w\-]+)", re.I)),
    ("prekindle", re.compile(r"prekindle\.com/(?:events|event)/([\w\-]+)", re.I)),
    ("eventim", re.compile(r"eventim\.us/[\w\-/]+", re.I)),
    ("ticketleap", re.compile(r"([\w\-]+)\.ticketleap\.com", re.I)),
    ("humanitix", re.compile(r"humanitix\.com/(?:e|o)?/?([\w\-]+)", re.I)),
    ("universe", re.compile(r"universe\.com/(?:events|users)/([\w\-]+)", re.I)),
    ("brownpapertickets", re.compile(r"brownpapertickets\.com/(?:event|producer)/(\d+)", re.I)),
    ("ticketfairy", re.compile(r"ticketfairy\.com/event/([\w\-]+)", re.I)),
    ("posh", re.compile(r"posh\.vip/(?:e|g)/([\w\-]+)", re.I)),
    ("partiful", re.compile(r"partiful\.com/e/([\w\-]+)", re.I)),
    ("resident_advisor", re.compile(r"ra\.co/(?:events|clubs)/(\d+)", re.I)),
    ("songkick", re.compile(r"songkick\.com/venues/(\d+)", re.I)),
    ("bandsintown", re.compile(r"bandsintown\.com/v/(\d+)", re.I)),
    ("squadup", re.compile(r"squadup\.com/events/([\w\-]+)", re.I)),
    ("ludus", re.compile(r"([\w\-]+)\.ludus\.com", re.I)),
    ("ovationtix", re.compile(r"ovationtix\.com/trs/(?:pe|cal)[\w\.]*/(\d+)", re.I)),
    ("tock", re.compile(r"exploretock\.com/([\w\-]+)", re.I)),
    ("resy", re.compile(r"resy\.com/cities/[\w\-]+/(?:venues/)?([\w\-]+)", re.I)),
    ("sevenrooms", re.compile(r"sevenrooms\.com/(?:reservations|events|experiences)/([\w\-]+)", re.I)),
]
# excluded sources: platform recorded by name only, no URL / ID (we don't use their data)
NAME_ONLY = {"ticketmaster": re.compile(r"ticketmaster\.com|livenation\.com", re.I),
             "seatgeek": re.compile(r"seatgeek\.com", re.I)}


def ticketing_of(url: str | None) -> dict | None:
    if not isinstance(url, str) or not url:
        return None
    for name, rx in NAME_ONLY.items():
        if rx.search(url):
            return {"platform": name, "account_or_venue_id": None, "url": None}
    for name, rx in TICKET_PATTERNS:
        m = rx.search(url)
        if m:
            is_venue = bool(re.search(r"/(venues?|v|o|groups|organizer|org|clubs|c|users|producer)/", url, re.I)) or name in ("ticketleap", "ludus", "tock", "songkick", "bandsintown")
            return {"platform": name, "account_or_venue_id": (m.group(1) if m.groups() else None) if is_venue else None,
                    "url": schema.norm_url(url.replace("&amp;", "&")), "kind": "venue" if is_venue else "event"}
    return None


def merge_ticketing(lst: list, t: dict | None, cap: int = 12) -> list:
    if not t:
        return lst
    if t.get("kind") == "event" and any(x["platform"] == t["platform"] for x in lst):
        return lst  # one sample event URL per platform is enough
    key = (t["platform"], t.get("account_or_venue_id"))
    same = [x for x in lst if (x["platform"], x.get("account_or_venue_id")) == key]
    if not same and len(lst) < cap:
        if t.get("kind") == "venue":  # a venue/account page supersedes an event-only entry of the same platform
            lst[:] = [x for x in lst if not (x["platform"] == t["platform"] and x.get("kind") == "event")]
        lst.append(t)
    return lst


SOCIAL_URL_RX = re.compile(r"https?://(?:www\.|m\.)?(instagram\.com|facebook\.com|fb\.com|tiktok\.com|x\.com|twitter\.com|"
                           r"youtube\.com|bandcamp\.com|soundcloud\.com|linktr\.ee|threads\.net|mixcloud\.com)/[^\s\"'<>)]+", re.I)
SOCIAL_JUNK = re.compile(r"(sharer|share\?|intent/|/plugins/|/dialog/|/tr\?|/hashtag/|/p/|/reel/|/watch\?|/embed|/status/|"
                         r"facebook\.com/(?:events|groups|pages/category)|/policy|/legal|/help|/login|/home\.php|"
                         r"instagram\.com/(?:explore|accounts)|youtube\.com/(?:results|playlist))", re.I)


def socials_in(text: str, cap: int = 10) -> list[str]:
    out = []
    for m in SOCIAL_URL_RX.finditer(text or ""):
        u = m.group(0).rstrip("/.,;")
        if SOCIAL_JUNK.search(u):
            continue
        u = schema.norm_url(u)
        if u and u not in out:
            out.append(u)
        if len(out) >= cap:
            break
    return out


class VenueAgg:
    """Aggregate many event sightings into one observation per venue key (per source & run)."""

    def __init__(self):
        self.v: dict[str, dict] = {}

    def see(self, key: str, **kw):
        if not key:
            return None
        d = self.v.setdefault(key, {"events": 0, "ticketing": [], "music_evidence": [], "exclusion_signals": set(),
                                    "socials": [], "alt_names": set(), "event_dates": []})
        for k, val in kw.items():
            if val in (None, "", [], {}):
                continue
            if k == "event":
                d["events"] += 1
                if val.get("date"):
                    d["event_dates"].append(str(val["date"])[:10])
                title = val.get("title")
                if title and len(d["music_evidence"]) < 3:
                    d["music_evidence"].append({"kind": "listed_event", "excerpt": schema.clip(title), "url": val.get("url")})
                d["exclusion_signals"] |= set(schema.exclusion_signals(" ".join(str(x) for x in (title, val.get("genre")) if x)))
                merge_ticketing(d["ticketing"], ticketing_of(val.get("ticket_url")))
            elif k == "ticket_url":
                merge_ticketing(d["ticketing"], ticketing_of(val))
            elif k == "socials":
                d["socials"] += [s for s in val if s not in d["socials"]]
            elif k == "alt_name":
                d["alt_names"].add(val)
            elif k == "music_evidence":
                d["music_evidence"] += val
            elif k == "exclusion_signals":
                d["exclusion_signals"] |= set(val)
            elif d.get(k) in (None, ""):
                d[k] = val
        return d

    def rows(self):
        for key, d in self.v.items():
            dates = sorted(d.pop("event_dates"))
            d["alt_names"] = sorted(n for n in d["alt_names"] if n != d.get("name"))
            d["exclusion_signals"] = sorted(d["exclusion_signals"])
            d["last_event_seen"] = d.get("last_event_seen") or (dates[-1] if dates else None)
            ex = d.pop("extras", None) or {}
            ex.update({"events_listed": d.pop("events"), "first_event_seen": dates[0] if dates else None})
            d["extras"] = ex
            yield key, d


PLACE_TYPES = {"Place", "MusicVenue", "EventVenue", "BarOrPub", "NightClub", "LocalBusiness", "Restaurant",
               "PerformingArtsTheater", "CivicStructure", "Organization", "EntertainmentBusiness", "FoodEstablishment",
               "CafeOrCoffeeShop", "Library", "Church", "PlaceOfWorship", "TouristAttraction", "Museum", "LodgingBusiness",
               "Hotel", "Store", "MusicStore", "ArtGallery", "StadiumOrArena", "Park", "CommunityCenter"}


def jsonld_nodes(html: str):
    from bs4 import BeautifulSoup
    from ..events.parsers import _iter_jsonld, _flatten
    soup = BeautifulSoup(html, "lxml")
    for data in _iter_jsonld(soup):
        for node in _flatten(data):
            if isinstance(node, dict):
                yield node


def _types(n):
    t = n.get("@type")
    return set(t if isinstance(t, list) else [t]) if t else set()


def place_from_node(n: dict) -> dict:
    from ..events.parsers import _address, _text
    a = _address(n)
    same = n.get("sameAs")
    same = same if isinstance(same, list) else ([same] if same else [])
    tel = n.get("telephone")
    return {"name": _text(n.get("name")), "street": a.get("street"), "city": a.get("city"), "zip": a.get("postal_code"),
            "address_raw": a.get("full"), "lat": a.get("lat"), "lon": a.get("lon"),
            "phone": _text(tel[0] if isinstance(tel, list) and tel else tel), "email": _text(n.get("email")),
            "website": _text(n.get("url")), "same_as": [s for s in same if isinstance(s, str)],
            "capacity": n.get("maximumAttendeeCapacity"), "types": sorted(_types(n) - {None}),
            "hours": n.get("openingHours")}


def places_in(html: str) -> list[dict]:
    out = []
    for n in jsonld_nodes(html):
        if _types(n) & PLACE_TYPES:
            try:
                out.append(place_from_node(n))
            except (AttributeError, TypeError, ValueError):
                continue
    return out
