"""Name cleaning, junk / generic / person-name detection and display styling."""
from __future__ import annotations

import re
from functools import lru_cache

from ..dedupe import norm as N

LEGAL_SUFFIX_RX = re.compile(r"[\s,]*\b(l\.?l\.?c|inc|incorporated|corp|corporation|ltd|l\.?p|l\.?l\.?p|p\.?l\.?l\.?c)"
                             r"\.?\s*$", re.I)   # "Company" / "Co" stay: "Classic Stage Company"
ATTN_RX = re.compile(r"\b(attn|c/o|care of)\b[:.]?.*$", re.I)
DBA_RX = re.compile(r"^.*?\b(d/?b/?a|doing business as|a/?k/?a)\b[:.]?\s*", re.I)
SCHEDULE_RX = re.compile(r"\(([^)]*(rip|closed|covid|reopen|still not|no mo|mon|tue|wed|thu|fri|sat|sun|day|night|"
                         r"\d\s*(am|pm)|weekly|monthly|nightly)[^)]*)\)", re.I)
RIP_RX = re.compile(r"^\s*(rip|r\.i\.p\.?)\b\s*[-–—:]?\s*|\s*[-–—]?\s*\b(rip|r\.i\.p\.?)\s*$|\(\s*(closed|permanently closed|rip)\s*\)",
                    re.I)
CLOSED_HINT = re.compile(r"\b(rip|r\.i\.p|closed|permanently closed|no mo jazz|still not reopened)\b", re.I)
LOC_SUFFIX_RX = re.compile(r"\s*,\s*(brooklyn|new york( city)?|nyc|ny|manhattan|queens|the bronx|bronx|"
                           r"staten island|bk|usa|brooklyn,? ny|new york,? ny)\s*$", re.I)
WIKI_DISAMBIG = re.compile(r"\s*\((music venue|nightclub|venue|club|theater|theatre|concert hall|bar|"
                           r"new york( city)?|manhattan|brooklyn|queens|bronx|staten island|building|church)\)\s*$", re.I)
GENERIC_NAMES = {"studio", "the studio", "house", "the house", "bar", "the bar", "lounge", "club", "cafe", "restaurant",
                 "theater", "theatre", "church", "park", "playground", "stage", "venue", "event space", "rooftop",
                 "office", "home", "space", "the space", "gallery", "loft", "the loft", "room", "the room", "hall",
                 "basement", "garden", "the garden", "bandshell", "amphitheater", "lawn", "plaza", "field", "pier",
                 "dog run", "picnic area", "ballfield", "courtyard", "terrace", "the venue", "music", "live music",
                 "concert", "events", "event", "party", "tba", "tbd", "various", "studio a", "studio b", "main stage",
                 "patio", "the patio", "the stage", "deli", "pizza", "school", "library", "community center"}
VENUE_WORDS = set(N.GENERIC) | {
    "hall", "theater", "theatre", "center", "centre", "club", "bar", "lounge", "cafe", "café", "pub", "tavern", "room",
    "studio", "studios", "gallery", "church", "temple", "chapel", "cathedral", "synagogue", "school", "academy",
    "music", "jazz", "blues", "records", "sound", "sounds", "dance", "company", "ensemble", "orchestra", "band",
    "choir", "chorus", "quartet", "trio", "productions", "presents", "arts", "art", "park", "garden", "house",
    "kitchen", "grill", "restaurant", "bistro", "brasserie", "diner", "deli", "pizza", "pizzeria", "bakery",
    "market", "shop", "store", "hotel", "inn", "rooftop", "terrace", "loft", "space", "foundation", "society",
    "association", "institute", "museum", "library", "fund", "trust", "project", "projects", "collective",
    "group", "llc", "inc", "corp", "ltd", "events", "event", "entertainment", "media", "management", "agency",
    "photography", "photo", "design", "consulting", "services", "service", "law", "office", "offices", "salon",
    "spa", "fitness", "yoga", "pilates", "boxing", "gym", "lessons", "piano", "guitar", "violin", "voice",
    "vocal", "drums", "drum", "dj", "djs", "live", "nyc", "ny", "brooklyn", "queens", "bronx", "harlem", "new",
    "york", "city", "east", "west", "north", "south", "street", "avenue", "ave", "st", "place", "plaza", "square",
    "the", "and", "of", "at", "on", "by", "for", "y", "de", "la", "el", "le", "les", "los", "las", "du", "des",
    "wine", "beer", "brewery", "brewing", "distillery", "cocktail", "cocktails", "coffee", "tea", "taqueria",
    "cantina", "bodega", "saloon", "social", "supper", "ballroom", "cabaret", "stage", "playhouse", "opera",
    "philharmonic", "symphony", "conservatory", "recording", "rehearsal", "label", "radio", "tv", "film",
    "films", "pictures", "studio", "club", "co", "bros", "brothers", "sisters", "sons", "daughters", "family",
    "friends", "mission", "ministries", "ministry", "baptist", "methodist", "lutheran", "presbyterian",
    "episcopal", "catholic", "parish", "congregation", "fellowship", "community", "center", "youth", "kids",
    "children", "senior", "seniors", "cultural", "culture", "heritage", "festival", "fest", "series", "concerts",
    "nights", "night", "party", "parties", "sessions", "collective", "crew", "lab", "labs", "works", "workshop",
    "factory", "warehouse", "garage", "barn", "yard", "lot", "pier", "boat", "ship", "vessel", "hotel", "motel",
    "tours", "tour", "travel", "bookstore", "books", "comics", "vinyl", "audio", "pro", "instruments", "repair",
    "rentals", "rental", "catering", "caterers", "banquet", "banquets", "manor", "palace", "castle", "mansion",
    "estate", "hills", "gardens", "terrace", "point", "landing", "harbor", "beach", "island", "bay", "river",
    "lake", "creek", "grove", "woods", "field", "fields", "court", "corner", "junction", "station", "depot",
    "terminal", "exchange", "assembly", "union", "league", "guild", "circle", "alliance", "council",
    "committee", "partnership", "initiative", "network", "coalition", "federation", "chamber", "club",
    "playground", "stadium", "arena", "apartments", "apartment", "condominium", "condos", "houses", "towers",
    "forum", "amphitheater", "amphitheatre", "bandshell", "cottage", "orchard", "campaign", "magazine", "medical",
    "news", "violins", "violin", "psychotherapy", "therapy", "lcsw", "phd", "md", "esq", "dds", "malls", "mall",
    "together", "players", "commons", "triangle", "hq", "nyhq", "embroidery", "plus", "salsa", "tango", "ballet",
    "pub", "public", "light", "lights", "list", "roses", "green", "gold", "orchestra", "records", "vinyl",
    "auditorium", "pavilion", "pool", "rink", "court", "courts", "memorial", "monument", "bridge", "tunnel",
    "gate", "steps", "wall", "playhouse", "conservancy", "residence", "residences", "hall", "college",
    "university", "seminary", "hospital", "clinic", "center", "cafe", "kaffe", "coffee", "boutique", "shop",
    "studios", "photography", "photographer", "photo", "films", "productions", "dj", "band", "trio", "duo"}


@lru_cache(maxsize=1)
def _detector():
    try:
        import gender_guesser.detector as g
        return g.Detector(case_sensitive=False)
    except ImportError:  # pragma: no cover
        return None


def is_first_name(tok: str) -> bool:
    d = _detector()
    if d is None or not tok or not tok.isalpha() or len(tok) < 2:
        return False
    return d.get_gender(tok.capitalize()) in ("male", "female")


def looks_like_person(raw: str | None) -> bool:
    """'Sara Gruen', 'GRUEN, SARA', 'John Q. Smith' -> True. Possessives and anything with a venue word -> False."""
    if not isinstance(raw, str):
        return False
    s = raw.strip()
    if ATTN_RX.search(s) and re.search(r"\battn\b", s, re.I):
        return True
    if re.search(r"['’]s\b|&|\d|@|/", s):
        return False
    m = re.fullmatch(r"\s*([A-Za-z][A-Za-z'\-]+)\s*,\s*([A-Za-z][A-Za-z'\-]+)(\s+[A-Za-z]\.?)?\s*", s)
    if m:                                          # "SMITH, JOHN" (licence style)
        return is_first_name(m.group(2)) and m.group(1).lower() not in VENUE_WORDS
    toks = re.sub(r"[.,]", " ", s).split()
    if not 2 <= len(toks) <= 4:
        return False
    low = [t.lower() for t in toks]
    if any(t in VENUE_WORDS for t in low):
        return False
    if not all(re.fullmatch(r"[A-Za-z][A-Za-z'\-]*", t) for t in toks):
        return False
    if not is_first_name(toks[0]):
        return False
    # middle initials allowed; last token must not itself be a common first name only ("Rose Mary" ambiguity ok)
    return len(toks[-1]) >= 2


def clean(raw: str | None, source: str = "") -> tuple[str, list[str]]:
    """Strip schedule text, RIP markers, ATTN parts, d/b/a prefixes, location suffixes, wiki disambiguation.
    Returns (cleaned, notes)."""
    notes = []
    if not isinstance(raw, str):
        return "", ["empty"]
    s = re.sub(r"\s+", " ", raw).strip().strip("\"'“”")
    s = re.sub(r"\^\s*(the)\s*$", r", \1", s, flags=re.I)                  # NYSCA "Lark Ascending, Inc.^The"
    s = LEGAL_SUFFIX_RX.sub("", s.rsplit(",", 1)[0]) + ("," + s.rsplit(",", 1)[1] if re.search(r",\s*the\s*$", s, re.I) else "") \
        if re.search(r",\s*the\s*$", s, re.I) else s
    m = re.fullmatch(r"(.+?)\s*,\s*(the|le|la|el|les|los)", s, re.I)      # licence style "LEASH,THE"
    if m:
        s = f"{m.group(2)} {m.group(1)}"
    if ATTN_RX.search(s):
        s2 = ATTN_RX.sub("", s).strip(" ,;-")
        notes.append("attn_removed")
        s = s2
    if DBA_RX.search(s):
        s = DBA_RX.sub("", s).strip()
        notes.append("dba_prefix")
    if source in ("venue_sites", "site_check") and re.search(r"\s*\|\s*", s):
        s = re.split(r"\s*\|\s*", s)[0]                    # "InVizibe Agency| New York Creative PR Firm"
    if re.search(r"\b(yellowpages|yelp|tripadvisor|google|facebook|instagram|eventbrite)(\.com)?\b", s, re.I) and \
            len(s.split()) <= 2:
        notes.append("junk")
    if SCHEDULE_RX.search(s):
        s = SCHEDULE_RX.sub("", s).strip()
        notes.append("schedule_text")
    if CLOSED_HINT.search(raw):
        notes.append("closed_hint")
    s2 = RIP_RX.sub("", s).strip(" -–—:")
    if s2 != s:
        s = s2
        notes.append("rip_removed")
    if source == "wikipedia":
        s = WIKI_DISAMBIG.sub("", s)
    s2 = LOC_SUFFIX_RX.sub("", s)
    if s2 != s and len(s2) >= 3:
        s = s2
        notes.append("loc_suffix")
    s = re.sub(r"\s+", " ", s).strip(" ,;:-–—|/")
    if not re.search(r"[A-Za-z0-9]", s) or s.startswith(")") or len(s) < 2:
        notes.append("junk")
    return s, notes


LICENCE_PLACEHOLDER = re.compile(r"^\s*\(?\s*(add'?l|addl|additional|add)\.?\s+bar\b|^\s*\(?\s*(conference|meeting|banquet|party|"
                                 r"private|function|board) room\s*\)?\s*$|^\s*membership club\s*$|^\s*\(.*\)\s*$|"
                                 r"^\s*(main|service|employee|staff|lobby|pool|room service|catering|in-room)\s+(bar|"
                                 r"cafeteria|kitchen|dining)\b|\bemployee cafeteria\b", re.I)


def is_legal_entity(raw: str) -> bool:
    return bool(LEGAL_SUFFIX_RX.search(raw or "")) or bool(re.search(r"\b(llc|l\.l\.c|inc|corp)\b\.?\s*(&|and)\s", raw or "", re.I))


def is_generic(name_n: str) -> bool:
    return not name_n or name_n in GENERIC_NAMES or (not N.core(name_n) and len(name_n.split()) <= 2)


def is_addressish(s: str) -> bool:
    from .addr import parse
    if not re.match(r"^\s*\d", s or ""):
        return False
    s = LEGAL_SUFFIX_RX.sub("", s)
    hn, st = parse(s)
    if not hn or not re.search(r"\b(st|ave|blvd|pl|rd|dr|pkwy|ln|sq|ter|ct|plz|hwy|broadway|bowery)$", st):
        return False
    rest = re.sub(r"[^a-z0-9 ]", " ", N.fold(s)).split()
    return len(rest) <= len(st.split()) + 2   # nothing much beyond "1604 Broadway (NYC)"


# ------------------------------------------------------------------ styling --
SMALL = {"a", "an", "and", "at", "by", "for", "in", "of", "on", "or", "the", "to", "de", "la", "le", "el", "y", "du",
         "des", "del", "da", "di", "von", "van", "with", "between"}
KEEP_UPPER = {"NYC", "NY", "BK", "LIC", "USA", "DJ", "TV", "BAM", "LGBT", "LGBTQ", "MOMA", "CUNY", "NYU", "SUNY", "YMCA",
              "YWCA", "YM", "YWHA", "YMHA", "PS", "IS", "MS", "JHS", "HS", "NYPL", "BPL", "QPL", "UN", "II", "III", "IV",
              "VI", "VII", "VIII", "IX", "XI", "XII", "AME", "UFT", "SOB'S", "SOBS", "CBGB", "BB", "KGB", "LPR", "ABC",
              "NBC", "CBS", "PBS", "WNYC", "WBGO", "WFUV", "HQ", "VFW", "AIA", "P.S.", "I.S.", "UCB", "BRIC", "92NY",
              "92Y", "SVA", "FIT", "NJPAC", "BRC", "PAC", "SRO", "KTV", "BBQ", "UES", "UWS", "LES", "NOHO", "SOHO"}


def _cap_word(w: str, first: bool) -> str:
    if not w:
        return w
    up = w.upper()
    if up in KEEP_UPPER or re.fullmatch(r"(PS|IS|MS|JHS|HS)\d+[A-Z]?", up):
        return up
    lw = w.lower()
    if not first and lw in SMALL:
        return lw
    if re.fullmatch(r"\d+(st|nd|rd|th)", lw):
        return lw
    if len(w) == 1 and w.isalpha() and not first and lw not in SMALL:
        return w.upper()                              # "Avenue Y", "Ave A"
    if re.fullmatch(r"mc[a-z]{2,}", lw):
        return "Mc" + lw[2].upper() + lw[3:]
    # O'Brien, D'Angelo; but keep possessive 's lowercase (Joe's)
    m = re.fullmatch(r"([a-z])['’]([a-z]{2,})", lw)
    if m and m.group(1) in "od":
        return m.group(1).upper() + "'" + m.group(2).capitalize()
    parts = re.split(r"([\-/.])", lw)
    return "".join(p[:1].upper() + p[1:] if p and p not in "-/." else p for p in parts)


def smart_title(s: str) -> str:
    toks = re.split(r"(\s+)", s)
    out, first = [], True
    for t in toks:
        if t.isspace() or not t:
            out.append(t)
            continue
        lead = re.match(r"^[(\[\"“]*", t).group(0)
        core_ = t[len(lead):]
        prev = next((x for x in reversed(out) if x.strip()), "")
        if len(core_) == 1 and core_.isalpha() and prev.lower() in ("avenue", "ave", "ave."):
            out.append(lead + core_.upper()); first = False
            continue
        out.append(lead + _cap_word(core_, first))
        first = core_.endswith(":")
    return "".join(out)


def needs_case_fix(s: str, system_source: bool = True) -> bool:
    """All caps / all lowercase. From sources that write in their own style (site, listings, OSM/Overture), an
    all-caps string of short tokens ("DIY KTV") is treated as real stylisation."""
    letters = re.sub(r"[^A-Za-z]", "", s)
    if len(letters) < 2:
        return False
    if letters.islower():
        return True
    words = [w for w in re.findall(r"[A-Za-z]+", s) if len(w) >= 3]
    if words and system_source and sum(w.isupper() for w in words) / len(words) >= 0.6 and not letters.isupper():
        return True                                  # "PELHAM PARKWAY SOUTH between BOGART AVENUE and …"
    if not letters.isupper() or len(letters) < 4:
        return False
    if s.strip().upper() in KEEP_UPPER:
        return False
    if system_source:
        return True
    return any(len(re.sub(r"[^A-Za-z]", "", t)) >= 4 for t in s.split())


def style(s: str, keep_the: bool, system_source: bool = True) -> str:
    """Venue-style display name: fix ALL CAPS / all lowercase, drop legal suffixes, 'The' only if used."""
    s = LEGAL_SUFFIX_RX.sub("", s).strip(" ,")
    s = LEGAL_SUFFIX_RX.sub("", s).strip(" ,")       # "Foo Group, LLC, Inc"
    if needs_case_fix(s, system_source):
        stylised_lower = s[:1] == "(" or s.islower() and re.search(r"[()'’]", s)
        s = smart_title(s)
        if stylised_lower and s.startswith("("):
            pass
    if not keep_the:
        s = re.sub(r"^the\s+", "", s, flags=re.I)
    elif not re.match(r"^the\s", s, re.I):
        s = "The " + s
    s = re.sub(r"\s+", " ", s).strip()
    return s
