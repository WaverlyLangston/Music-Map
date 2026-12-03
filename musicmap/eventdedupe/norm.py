"""Normalisers for event dedupe: URLs and platform event IDs, performer / venue / title names, times."""
from __future__ import annotations

import re
from urllib.parse import parse_qsl, unquote, urlencode, urlsplit

from musicmap.dedupe.norm import fold, host_of, norm_name, site_key, social_keys, split_room, wilson  # noqa: F401

# ------------------------------------------------------------------ URLs --
TRACKING = re.compile(r"^(utm_.*|fbclid|gclid|msclkid|ref|ref_.*|referrer|aff|affiliate|aff_.*|afflky|ct|src|source|"
                      r"campaign|cmp|irgwc|clickid|irclickid|_gl|_ga|mc_.*|camefrom|discount|promo|promocode|"
                      r"tracking.*|tm_link|lang|locale|wt\.mc_id|sscid|cjevent|s_kwcid|ito|igshid|si|share|"
                      r"from|origin|channel|rfr|referer|_ref|aff_id|partner.*|subid|sharedid|ticketing_partner)$",
                      re.I)
LOCALE_RX = re.compile(r"^/(en|en-us|en-gb|us|es|fr|de)(?=/)", re.I)
# hosts whose root / generic pages are not event identity
GENERIC_HOSTS = re.compile(r"(^|\.)(linktr\.ee|linkin\.bio|beacons\.ai|bit\.ly|tinyurl\.com|instagram\.com|"
                           r"facebook\.com|fb\.me|twitter\.com|x\.com|google\.com|goo\.gl|forms\.gle)$", re.I)


def unwrap(url: str) -> str:
    """Follow affiliate wrappers that carry the target URL in a parameter (ticketmaster.evyy.net ?u=...)."""
    try:
        sp = urlsplit(url)
    except ValueError:
        return url
    h = (sp.hostname or "").lower()
    if any(x in h for x in ("evyy.net", "sjv.io", "pxf.io", "prf.hn", "awin1.com", "linksynergy", "dpbolvw",
                            "anrdoezrs", "tkqlhce", "jdoqocy", "kqzyfj")):
        for k, v in parse_qsl(sp.query):
            if k.lower() in ("u", "url", "murl", "p", "destination") and "http" in v:
                return unquote(v)
    return url


def canon_url(url) -> str | None:
    """scheme-less, www-less, lowercased host; tracking params, locale prefixes and trailing slash removed."""
    if not isinstance(url, str) or not url.strip():
        return None
    u = unwrap(url.strip())
    if "://" not in u:
        u = "https://" + u
    try:
        sp = urlsplit(u)
    except ValueError:
        return None
    h = (sp.hostname or "").lower()
    h = re.sub(r"^(www\d?|m)\.", "", h)
    if not h or "." not in h:
        return None
    path = LOCALE_RX.sub("", sp.path or "")
    path = re.sub(r"/+", "/", path).rstrip("/")
    q = [(k, v) for k, v in parse_qsl(sp.query, keep_blank_values=False) if not TRACKING.match(k)]
    qs = urlencode(sorted(q))
    out = h + path + ("?" + qs if qs else "")
    return out


PLATFORM_EVENT_RX = [
    ("eb", re.compile(r"eventbrite\.[a-z.]+/e/(?:[^/?#]*-)?(\d{9,})")),
    ("eb", re.compile(r"eventbrite\.[a-z.]+/.*[?&]eid=(\d{9,})")),
    ("dice", re.compile(r"dice\.fm/event/([a-z0-9]{6})-")),
    ("dicex", re.compile(r"dice\.fm/event/([0-9a-f]{24})\b")),
    ("ra", re.compile(r"ra\.co/events/(\d+)")),
    ("sk", re.compile(r"songkick\.com/concerts/(\d+)")),
    ("tm", re.compile(r"ticketmaster\.com/(?:[^?#]*/)?event/([0-9A-Za-z]{10,})")),
    ("tw", re.compile(r"ticketweb\.com/event/[^?#]*/(\d{5,})")),
    ("axs", re.compile(r"axs\.com/(?:[^?#]*/)?events/(\d+)")),
    ("st", re.compile(r"seetickets\.us/event/[^?#]*/(\d{4,})")),
    ("sg", re.compile(r"shotgun\.live/(?:[a-z]{2}/)?events/([\w-]+)")),
    ("donyc", re.compile(r"donyc\.com/events/(\d{4}/\d{1,2}/\d{1,2}/[\w-]+)")),
    ("omr", re.compile(r"ohmyrockness\.com/shows/(\d+)")),
    ("ae", re.compile(r"allevents\.in/[^?#]*?/(\d{12,})")),
    ("jb", re.compile(r"jambase\.com/show/([\w-]+)")),
    ("vp", re.compile(r"venuepilot\.(?:co|com)/(?:[^?#]*/)?events?/([\w-]+/\d+|\d+)")),
    ("evim", re.compile(r"eventim\.us/(?:[^?#]*/)?event/[^?#]*?(\d{5,})")),
    ("hx", re.compile(r"humanitix\.com/([\w-]+)")),
    ("pf", re.compile(r"partiful\.com/e/([\w-]+)")),
    ("posh", re.compile(r"posh\.vip/e/([\w-]+)")),
    ("tixr", re.compile(r"tixr\.com/groups/[\w-]+/events/[\w-]*?(\d{4,})")),
    ("kyd", re.compile(r"(?:kyd\.to|kydlabs\.com)/(?:e|p|events?)/([\w-]+)")),
    ("smalls", re.compile(r"smallslive\.com/events?/([\w-]+)")),
]
PLATFORM_SELLER = {"eb": "eventbrite", "dice": "dice", "dicex": "dice", "ra": "resident_advisor", "tm": "ticketmaster",
                   "tw": "ticketweb", "axs": "axs", "st": "seetickets", "sg": "shotgun", "evim": "eventim",
                   "hx": "humanitix", "pf": "partiful", "posh": "posh", "tixr": "tixr", "kyd": "kyd", "vp": "venuepilot",
                   "smalls": "smalls"}
# keys from listing sites (not sellers): an ID on the listing site, still an event identity
LISTING_KEYS = {"sk", "donyc", "omr", "ae", "jb"}


def platform_keys(url) -> list[str]:
    if not isinstance(url, str):
        return []
    u = unwrap(url)
    out = []
    for p, rx in PLATFORM_EVENT_RX:
        m = rx.search(u)
        if m:
            out.append(f"{p}:{m.group(1).lower()}")
    return out


def url_is_generic(cu: str | None) -> bool:
    """Homepages, platform roots and link-in-bio roots are not event identity."""
    if not cu:
        return True
    h, _, rest = cu.partition("/")
    if GENERIC_HOSTS.search(h):
        return True
    if not rest or rest in ("events", "calendar", "tickets", "shows", "event", "e", "concerts", "whats-on",
                            "upcoming", "schedule", "music", "live-music"):
        return True
    return False


# ------------------------------------------------------------------ performers --
BRACKET_RX = re.compile(r"\s*[\(\[][^\)\]]*[\)\]]")
FEAT_RX = re.compile(r"\s+(?:feat\.?|featuring|ft\.?|with|w/|w\.|plus|\+|special guests?)\s+", re.I)
PERF_GENERIC = {"dj", "djs", "band", "live", "nyc", "the", "and", "music", "project", "presents", "group", "ensemble",
                "orchestra", "trio", "quartet", "quintet", "sextet", "septet", "octet", "nonet", "duo", "big",
                "collective", "experience", "jazz", "set", "all", "stars", "allstars", "friends", "special", "guest",
                "guests", "residency", "jam", "session", "open", "mic", "night", "party"}
ENSEMBLE_RX = re.compile(r"\s+(trio|quartet|quintet|sextet|septet|octet|nonet|duo|band|big band|orchestra|ensemble|"
                         r"project|group|collective|experience|and (his|her|their) (orchestra|band|trio|quartet|"
                         r"friends))$")


def norm_perf(name) -> str:
    s = fold(name)
    if not s:
        return ""
    s = BRACKET_RX.sub(" ", s)
    s = re.sub(r"\b(dj set|live set|live|album release( show)?|record release( show)?|solo|duo set|in concert)\s*$",
               "", s.strip())
    s = s.replace("&", " and ")
    s = re.sub(r"['’`´.]", "", s)
    s = re.sub(r"[^a-z0-9 ]+", " ", s)
    s = re.sub(r"^\s*the\s+", "", s)
    s = re.sub(r"^\s*dj\s+", "dj ", s)
    return re.sub(r"\s+", " ", s).strip()


def perf_core(n: str) -> str:
    """Name with an ensemble suffix removed ("joe lovano nonet" -> "joe lovano"), kept as a variant."""
    c = ENSEMBLE_RX.sub("", n).strip()
    c = re.sub(r"^dj\s+", "", c)
    return c if len(c) >= 3 else n


def split_feat(name) -> list[str]:
    """'A feat. B' -> ['A', 'B'] (featured names kept as separate performers)."""
    if not isinstance(name, str):
        return []
    s = BRACKET_RX.sub(" ", name)
    parts = [p.strip() for p in FEAT_RX.split(s) if p and p.strip()]
    # co-leaders "A Name/B Name" (both sides two words or more; keeps "AC/DC")
    out = []
    for p in parts:
        bits = [b.strip() for b in p.split("/")]
        if len(bits) > 1 and all(len(b.split()) >= 2 for b in bits):
            out += bits
        else:
            out.append(p)
    parts = out
    return parts or [name]


# ------------------------------------------------------------------ venues --
VENUE_JUNK = {"", "tba", "tbd", "online", "virtual", "various", "various locations", "secret location", "new york",
              "brooklyn", "manhattan", "queens", "bronx", "staten island", "nyc", "new york city", "location tba",
              "dm for address", "address tba", "to be announced", "multiple venues", "see description"}


def norm_venue(name) -> tuple[str, str | None]:
    name = BRACKET_RX.sub(" ", name) if isinstance(name, str) else name
    base, room = split_room(name or "")
    n = norm_name(base)
    n = re.sub(r"^the\s+", "", n)
    n = re.sub(r"\s+(nyc|ny|new york|brooklyn|bk|bklyn|manhattan|queens)$", "", n).strip()
    return ("" if n in VENUE_JUNK else n), room


# ------------------------------------------------------------------ titles --
PRESENTER_RX = re.compile(r"^\s*([^:|]{2,60}?)\s+(presents?|pres\.|hosts?|proudly presents)\s*[:\-–]?\s+", re.I)
TITLE_BOILER = re.compile(r"\b(tickets?|sold out|21\s*\+|18\s*\+|all ages|free entry|free admission|free|rsvp|"
                          r"live music|live|in concert|concert|show|nyc|new york|brooklyn|manhattan|ny|"
                          r"at|@|the|and|with|w|feat|ft|featuring|presents|pm|am|night|plus|tour|music)\b", re.I)
FEST_RX = re.compile(r"\b(festival|fest|marathon|weekender|all[- ]dayer|series pass|festival pass|weekend pass|"
                     r"day pass|multi[- ]day|showcase series|concert series|music series|winter jazzfest|"
                     r"jazzfest|jazz fest)\b", re.I)
SERIES_RX = re.compile(r"\b(every (mon|tues|wednes|thurs|fri|satur|sun)day|weekly|monthly|residency|"
                       r"(mon|tues|wednes|thurs|fri|satur|sun)days\b|each (week|month)|recurring)", re.I)
PLACEHOLDER_RX = re.compile(r"^\s*(live (music|jazz|band|dj|entertainment|blues|salsa)|music|jazz|open mic|"
                            r"jam session|jazz jam|blues jam|open jam|karaoke|dj night|happy hour|brunch|"
                            r"dance party|late night|tba|tbd|private event|closed|event)\b", re.I)


def norm_title(t) -> str:
    s = fold(t)
    if not s:
        return ""
    s = PRESENTER_RX.sub("", s)
    s = s.replace("&", " and ")
    s = re.sub(r"['’`´.]", "", s)
    s = re.sub(r"[^a-z0-9: ]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def title_tokens(t: str) -> list[str]:
    s = TITLE_BOILER.sub(" ", t.replace(":", " "))
    return sorted({w for w in s.split() if len(w) > 1 and not w.isdigit()})


# ------------------------------------------------------------------ times --
def minutes(ts) -> int | None:
    """'2026-12-05T20:30:00' -> 1230 (minutes after midnight), None if no clock time."""
    if not isinstance(ts, str) or len(ts) < 16 or "T" not in ts:
        return None
    try:
        return int(ts[11:13]) * 60 + int(ts[14:16])
    except ValueError:
        return None


SET_TIME_RX = re.compile(r"(\d{1,2})(?::(\d{2}))?")


def parse_times_text(tt: str) -> list[int]:
    """NYC Jazz Record '7, 9:30 pm' -> [1140, 1290]; '10 am' -> [600]; noon/midnight crude."""
    if not isinstance(tt, str):
        return []
    s = tt.lower()
    ampm = "pm" if "pm" in s else ("am" if "am" in s else "pm")
    out = []
    for m in SET_TIME_RX.finditer(s.split("-")[0] if "-" in s and "," not in s else s):
        h, mi = int(m.group(1)), int(m.group(2) or 0)
        if h > 12:
            continue
        hh = h % 12 + (12 if ampm == "pm" else 0)
        if ampm == "pm" and h in (12,):
            hh = 12
        if ampm == "pm" and hh < 12 + 3 and h <= 3 and out and out[-1] > 20 * 60:   # "10, 12, 1:30" pm sets -> late
            hh = h % 12 + 24
        if ampm == "pm" and h == 12 and out and out[-1] >= 20 * 60:
            hh = 24
        out.append(hh * 60 + mi)
    return out
