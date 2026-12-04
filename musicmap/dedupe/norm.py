"""Normalizers for dedupe: names, addresses, phones, hosts, social handles, platform IDs."""
from __future__ import annotations

import json
import re
import unicodedata
from urllib.parse import urlsplit

from rapidfuzz import fuzz

# ------------------------------------------------------------------ names --
LEGAL = {"llc", "inc", "corp", "corporation", "co", "ltd", "lp", "llp", "pllc", "incorporated", "pc",
         "company", "l", "dba"}
SPELL = {"theatre": "theater", "theatres": "theaters", "centre": "center", "saint": "st", "mount": "mt",
         "cafe": "cafe", "caffe": "cafe", "avenue": "ave", "street": "st", "brothers": "bros", "nyc": "nyc",
         "newyork": "new york", "ctr": "center", "intl": "international", "assn": "association",
         "assoc": "association", "bklyn": "brooklyn", "restaurante": "restaurant", "ristorante": "restaurant"}
# generic tokens: kept in the name, down-weighted in similarity
GENERIC = {"the", "and", "of", "at", "a", "bar", "club", "restaurant", "nyc", "ny", "new", "york", "cafe",
           "lounge", "kitchen", "grill", "music", "hall", "venue", "room", "nightclub", "tavern", "pub", "bk",
           "brooklyn", "manhattan", "queens", "bronx", "staten", "island", "theater", "theatre", "center",
           "centre", "studio", "studios", "space", "house", "bistro", "and", "food", "deli", "pizza", "shop",
           "store", "market", "church", "inc", "gallery", "bk", "east", "west", "village", "lic", "harlem",
           "williamsburg", "bushwick", "astoria", "on", "in", "de", "la", "el", "le", "les", "nyc", "llc",
           "corp", "wine", "cocktail", "cocktails", "beer", "garden", "rooftop", "social", "events", "event",
           "entertainment", "productions", "presents", "arts", "art", "foundation", "society", "group"}
ROOM_NUM_RX = re.compile(r"(\s*[-–—:@|/,;(]\s*|\s+)((stage|room|studio|floor|level|hall)\s*(\d{1,2}|one|two|three|four|"
                         r"[abc]|[ivx]{1,3}))\s*\)?\s*$", re.I)
ROOM_SEP_RX = re.compile(r"(\s+[-–—:|/;]\s*|\s*\(\s*)((main|back|front|upstairs|downstairs|basement|lower|upper|small|"
                         r"big|large|little|side|rooftop|garden|mezzanine|lobby|cellar|outdoor|indoor)(\s+(room|stage|"
                         r"bar|lounge|level|floor|space|hall|patio))?|loft|annex|terrace|rooftop|patio|courtyard|"
                         r"backroom|ballroom|cabaret|theater|theatre|showroom)\s*\)?\s*$", re.I)
ROOM_BARE_RX = re.compile(r"\s+((back|front|main|upstairs|downstairs)\s+(room|stage|bar))\s*$", re.I)


def fold(s) -> str:
    if not isinstance(s, str):
        return ""
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return s.casefold()


def norm_name(s) -> str:
    s = fold(s)
    if not s:
        return ""
    s = s.replace("&", " and ").replace("+", " and ")
    s = re.sub(r"['’`´]", "", s)
    s = re.sub(r"\bd/?b/?a\b.*$", "", s)
    s = re.sub(r"[^a-z0-9 ]+", " ", s)
    # iteration 4: NYC school names ("Public School 46", "P.S. 46", "PS046") -> "ps 46"
    s = re.sub(r"\b(?:public school|p s)\s*0*(\d+)", r"ps \1", s)
    s = re.sub(r"\b(?:intermediate school|i s)\s*0*(\d+)", r"is \1", s)
    s = re.sub(r"\b(?:middle school|m s)\s*0*(\d+)", r"ms \1", s)
    s = re.sub(r"\b(?:junior high school|j h s)\s*0*(\d+)", r"jhs \1", s)
    s = re.sub(r"\b(ps|is|ms|jhs)0*(\d+)\b", r"\1 \2", s)
    toks = [SPELL.get(t, t) for t in s.split()]
    while toks and toks[-1] in LEGAL:
        toks.pop()
    while len(toks) > 1 and toks[0] == "the":
        toks.pop(0)
    return " ".join(toks)


def split_room(raw) -> tuple[str, str | None]:
    """'Rockwood Music Hall Stage 2' -> ('rockwood music hall', 'stage 2'). Only explicit room suffixes."""
    s = fold(raw)
    if not s:
        return "", None
    for rx, g in ((ROOM_NUM_RX, 2), (ROOM_SEP_RX, 2), (ROOM_BARE_RX, 1)):
        m = rx.search(s)
        if m and m.start() > 2:
            base = norm_name(s[:m.start()])
            if len(base) >= 3:
                return base, norm_name(m.group(g))
    return norm_name(s), None


def core(name_norm: str) -> str:
    toks = [t for t in name_norm.split() if t not in GENERIC]
    return " ".join(toks)


def name_sim(a: str, b: str) -> float:
    """0..1 similarity of normalized names, generic tokens down-weighted."""
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    ca, cb = core(a), core(b)
    full = fuzz.token_set_ratio(a, b) / 100
    if ca and cb:
        c = max(fuzz.token_set_ratio(ca, cb), fuzz.ratio(ca.replace(" ", ""), cb.replace(" ", ""))) / 100
        return 0.7 * c + 0.3 * full
    # one side is all-generic ("the bar"): only weak evidence
    return 0.5 * full


def contains(a: str, b: str) -> bool:
    """one name's distinctive part contained in the other (alias evidence)."""
    ca, cb = core(a), core(b)
    if not ca or not cb:
        return False
    sa, sb = ca.replace(" ", ""), cb.replace(" ", "")
    if len(min(sa, sb, key=len)) < 4:
        return f" {ca} " in f" {cb} " or f" {cb} " in f" {ca} "
    return sa in sb or sb in sa


# ------------------------------------------------------------------ addresses --
STREET_ABBR = {"street": "st", "str": "st", "avenue": "ave", "av": "ave", "avenu": "ave", "boulevard": "blvd",
               "place": "pl", "road": "rd", "drive": "dr", "parkway": "pkwy", "pky": "pkwy", "lane": "ln",
               "square": "sq", "terrace": "ter", "court": "ct", "expressway": "expy", "highway": "hwy",
               "turnpike": "tpke", "plaza": "plz", "west": "w", "east": "e", "north": "n", "south": "s",
               "saint": "st", "fort": "ft", "mount": "mt", "first": "1", "second": "2", "third": "3",
               "fourth": "4", "fifth": "5", "sixth": "6", "seventh": "7", "eighth": "8", "ninth": "9",
               "tenth": "10", "eleventh": "11", "twelfth": "12", "bway": "broadway", "b way": "broadway",
               "americas": "6", "of": ""}
# Unit keyword must end at a word boundary (or run straight into the unit number: "Fl3", "Ste200"), otherwise
# "Steinway St" -> "ste"+"inway" and "Flatbush Ave" -> "fl"+"atbush" lost their street name (fixed 2026-12-04,
# linking Step 0; see docs/linking/METHODS.md). "#" needs no boundary.
UNIT_RX = re.compile(r"(?:\b(suite|ste|unit|apt|fl|floor|flr|rm|room|store|space|bsmt|basement)(?:\b\.?|(?=\d))"
                     r"\s*(?:#\s*)?|(#)\s*)([a-z0-9][a-z0-9-]*)\b", re.I)


FLOOR_RX = re.compile(r"\b\d{1,2}(st|nd|rd|th)?\s*(fl|floor|flr)\b\.?|\b(ground|lower|upper|main|top)\s+"
                      r"(fl|floor|flr|level)\b\.?", re.I)
STREET_TYPES = {"st", "ave", "blvd", "pl", "rd", "dr", "pkwy", "ln", "sq", "ter", "ct", "plz", "expy", "hwy", "tpke",
                "way", "loop", "aly", "slip", "walk", "row", "path", "oval", "crescent", "cres"}


def norm_street(s) -> str:
    s = fold(s)
    if not s:
        return ""
    s = s.replace("b'way", "broadway").replace("bway", "broadway")
    s = s.replace("avenue of the americas", "6 ave").replace("ave of the americas", "6 ave")
    s = FLOOR_RX.sub(" ", s)
    s = UNIT_RX.sub(" ", s)
    s = re.sub(r"[^a-z0-9 -]+", " ", s)
    s = re.sub(r"\b(\d+)(st|nd|rd|th)\b", r"\1", s)
    toks = [STREET_ABBR.get(t, t) for t in s.split()]
    return " ".join(t for t in toks if t)


def parse_addr(street_or_raw) -> tuple[str, str, str | None]:
    """'34- 61 Junction Blvd, Store #1' -> ('34-61', 'junction blvd', 'store 1')."""
    s = fold(street_or_raw)
    if not s:
        return "", "", None
    s = s.split(",")[0] if re.match(r"^\s*\d", s) and "," in s and not re.match(r"^\s*\d+\s*,", s) else s
    s = re.sub(r"^\s*(\d+[a-z]?)\s*,\s*", r"\1 ", s)            # "8320, 3 AVENUE"
    s = re.sub(r"^\s*(\d+)\s*-\s*(\d+)", r"\1-\2", s)           # "34- 61"
    unit = None
    mu = UNIT_RX.search(fold(street_or_raw))
    if mu:
        kw = (mu.group(1) or "unit").lower()
        unit = f"{kw} {mu.group(3).lower()}"
    m = re.match(r"\s*(\d+[a-z]?(?:-\d+[a-z]?)?)\s+(.*)$", s)
    if not m:
        return "", norm_street(s.split(",")[0]), unit
    hn, rest = m.group(1), m.group(2).split(",")[0]
    rest = re.sub(r"\(.*?\)", " ", rest)
    rest = re.split(r"\b(btw|between|at|near|corner of|nr)\b", rest)[0]
    return hn, trim_after_type(norm_street(rest)), unit


LOCALITY = {"flushing", "brooklyn", "queens", "bronx", "manhattan", "ny", "nyc", "new", "york", "astoria", "jamaica",
            "corona", "elmhurst", "woodside", "sunnyside", "ridgewood", "bayside", "forest", "hills", "long",
            "island", "city", "lic", "staten", "jackson", "heights", "far", "rockaway", "whitestone", "maspeth",
            "middle", "village", "glendale", "college", "point", "fresh", "meadows", "rego", "park", "kew",
            "gardens", "ozone", "richmond", "hill", "woodhaven", "howard", "beach", "arverne", "hollis",
            "queens", "village", "rosedale", "springfield", "laurelton", "cambria", "st", "albans", "oakland",
            "douglaston", "little", "neck", "glen", "oaks", "floral", "bellerose", "east", "elmhurst"}


def trim_after_type(st: str) -> str:
    """'bowne st flushing' -> 'bowne st': drop a postal locality left after the street type when the source had
    no comma. Only trailing tokens that are all locality words are dropped ('w loop rd', 'park ave s' unchanged).
    Added 2026-12-04 (linking Step 0)."""
    toks = st.split()
    for i, t in enumerate(toks):
        if i > 0 and t in STREET_TYPES:
            j = i + 1
            if j < len(toks) and len(toks[j]) == 1 and toks[j].isalpha():
                j += 1
            tail = toks[j:]
            if tail and all(x in LOCALITY for x in tail):
                return " ".join(toks[:j])
    return st


def street_tokens(st: str) -> set[str]:
    return {t for t in st.split() if t not in {"w", "e", "n", "s", "st", "ave", "blvd", "pl", "rd"}}


# ------------------------------------------------------------------ contacts --
def norm_phone(s) -> str | None:
    if not isinstance(s, str):
        return None
    d = re.sub(r"\D", "", s)
    if len(d) == 11 and d.startswith("1"):
        d = d[1:]
    if len(d) != 10 or d[0] in "01" or d[3] in "01" or len(set(d)) == 1 or d[3:6] == "555":
        return None
    return "+1" + d


PLATFORM_HOSTS = re.compile(
    r"(^|\.)(linktr\.ee|linkin\.bio|beacons\.ai|squarespace\.com|wixsite\.com|wix\.com|weebly\.com|"
    r"godaddysites\.com|business\.site|sites\.google\.com|google\.com|goo\.gl|g\.page|facebook\.com|fb\.com|"
    r"instagram\.com|twitter\.com|x\.com|tiktok\.com|youtube\.com|bsky\.app|yelp\.com|tripadvisor\.com|"
    r"opentable\.com|resy\.com|sevenrooms\.com|exploretock\.com|toasttab\.com|square\.site|"
    r"eventbrite\.[a-z.]+|dice\.fm|songkick\.com|bandsintown\.com|donyc\.com|ohmyrockness\.com|"
    r"ticketmaster\.com|ticketweb\.com|axs\.com|seetickets\.us|tixr\.com|ra\.co|venuepilot\.co|"
    r"partiful\.com|posh\.vip|wordpress\.com|blogspot\.com|tumblr\.com|carrd\.co|bandcamp\.com|"
    r"soundcloud\.com|spotify\.com|apple\.com|meetup\.com|grubhub\.com|seamless\.com|doordash\.com|"
    r"ubereats\.com|order\.online|menufy\.com|slicelife\.com|allmenus\.com|menupages\.com|"
    r"wikipedia\.org|wikidata\.org|musicbrainz\.org|nyc\.gov|ny\.gov|github\.io|netlify\.app|vercel\.app|"
    r"myshopify\.com|shopify\.com|mailchi\.mp|bit\.ly|tinyurl\.com|t\.co|later\.com|campsite\.bio|"
    r"hotels\.com|booking\.com|expedia\.com|marriott\.com|hilton\.com|hyatt\.com|ihg\.com|"
    r"starbucks\.com|mcdonalds\.com|dunkindonuts\.com|subway\.com)$", re.I)
# hosts shared by many places where host+path identifies the place
MULTI_TENANT = re.compile(r"(^|\.)(nycgovparks\.org|nypl\.org|bklynlibrary\.org|bpl\.org|queenslibrary\.org|"
                          r"cuny\.edu|columbia\.edu|nyu\.edu|nycha\.info|schools\.nyc\.gov|"
                          r"lincolncenter\.org|carnegiehall\.org)$", re.I)


def host_of(url) -> str | None:
    if not isinstance(url, str) or not url.strip():
        return None
    u = url.strip()
    if "://" not in u:
        u = "https://" + u
    try:
        h = (urlsplit(u).hostname or "").lower()
    except ValueError:
        return None
    h = re.sub(r"^(www\d?|m)\.", "", h)
    return h or None


def site_key(url) -> str | None:
    """Website identity key; None for platform/aggregator hosts."""
    h = host_of(url)
    if not h or "." not in h or PLATFORM_HOSTS.search(h):
        return None
    if MULTI_TENANT.search(h):
        try:
            p = [x for x in urlsplit(url if "://" in url else "https://" + url).path.lower().split("/") if x]
        except ValueError:
            p = []
        return h + "/" + "/".join(p[:2]) if p else None
    return h


SOCIAL_RX = re.compile(r"(?:https?://)?(?:www\.|m\.)?(instagram\.com|facebook\.com|fb\.com|tiktok\.com|"
                       r"twitter\.com|x\.com)/(?:pg/|people/[^/]+/)?@?([A-Za-z0-9_.\-]+)", re.I)
SOCIAL_SKIP = {"sharer", "sharer.php", "share", "tr", "plugins", "2008", "p", "reel", "reels", "explore",
               "dialog", "events", "watch", "intent", "home", "hashtag", "groups", "profile.php", "pages",
               "login", "privacy", "help", "about", "stories", "tv", "search", "i", "story.php", "photo.php",
               "permalink.php", "video", "l.php", "media", "embed"}


def social_keys(socials_json) -> list[str]:
    out = []
    try:
        arr = json.loads(socials_json) if isinstance(socials_json, str) else []
    except ValueError:
        arr = []
    for u in arr or []:
        if not isinstance(u, str):
            continue
        m = SOCIAL_RX.search(u)
        if not m:
            continue
        plat = {"instagram.com": "ig", "facebook.com": "fb", "fb.com": "fb", "tiktok.com": "tt",
                "twitter.com": "tw", "x.com": "tw"}[m.group(1).lower()]
        h = m.group(2).lower().rstrip(".")
        if h in SOCIAL_SKIP or len(h) < 3:
            continue
        out.append(f"{plat}:{h}")
    return sorted(set(out))


def jload(s):
    if not isinstance(s, str) or not s:
        return None
    try:
        return json.loads(s)
    except ValueError:
        return None


def ticket_ids(ticketing_json) -> list[str]:
    """Venue-level platform IDs from ticketing links (event URLs are not venue IDs)."""
    out = []
    for t in jload(ticketing_json) or []:
        if not isinstance(t, dict):
            continue
        p, vid, url = t.get("platform"), t.get("account_or_venue_id"), t.get("url") or ""
        if p == "dice":
            m = re.search(r"dice\.fm/venue/([a-z0-9-]+)", url)
            if m:
                out.append("dice:" + m.group(1))
            elif vid and t.get("kind") != "event":
                out.append("dice:" + str(vid))
        elif p == "songkick":
            m = re.search(r"songkick\.com/venues/(\d+)", url)
            if m:
                out.append("songkick:" + m.group(1))
        elif p == "resy":
            m = re.search(r"resy\.com/cities/[a-z-]+/(?:venues/)?([a-z0-9-]+)", url)
            if m and m.group(1) not in ("venues", "search"):
                out.append("resy:" + m.group(1))
        elif p == "resident_advisor":
            m = re.search(r"ra\.co/clubs/(\d+)", url)
            if m:
                out.append("ra:" + m.group(1))
        elif p == "sevenrooms":
            m = re.search(r"sevenrooms\.com/(?:reservations|explore)/([a-z0-9-]+)", url)
            if m:
                out.append("sevenrooms:" + m.group(1))
    return sorted(set(out))


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float, float]:
    if n == 0:
        return 0.0, 0.0, 1.0
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return p, max(0.0, c - h), min(1.0, c + h)
