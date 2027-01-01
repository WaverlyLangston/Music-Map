"""Title / name cleaning, casing, and name comparison for display values."""
from __future__ import annotations

import html
import re
import unicodedata

from rapidfuzz import fuzz

SMALL = {"a", "an", "and", "the", "of", "in", "on", "at", "with", "for", "to", "by", "or", "vs", "vs.", "w/", "ft.",
         "feat.", "de", "la", "le", "del", "y", "et", "x"}
ACRO = {"DJ", "DJS", "NYC", "NYE", "MC", "USA", "UK", "LA", "R&B", "II", "III", "IV", "VI", "EP", "LP", "CD", "BK",
        "LES", "AM", "PM", "TV", "ATL", "B2B", "NY", "UES", "UWS", "BX", "NJ", "OG", "MTV", "BBQ", "LGBTQ", "LGBTQ+",
        "AACM", "JALC", "MIDI", "KISS", "ABBA", "ACDC", "AC/DC", "XL", "BPM", "SXSW", "NPR", "WFMU", "WBGO", "RIP",
        "HBCU", "PS", "ISO", "EDM", "DMV", "UFO", "VIP", "BYOB", "CBGB", "MGMT", "HAIM", "TLC", "SZA", "ASAP", "R.E.M."}

YEAR_RX = re.compile(r"(?<![\w$])(20[2-3]\d)(?![\w])")
MONTHS = r"(jan(uary)?|feb(ruary)?|mar(ch)?|apr(il)?|may|june?|july?|aug(ust)?|sep(t(ember)?)?|oct(ober)?|nov(ember)?|dec(ember)?)"
DAYS = r"(mon(day)?|tue(s(day)?)?|wed(nesday)?|thu(r(s(day)?)?)?|fri(day)?|sat(urday)?|sun(day)?)"
DATE_RX = re.compile(rf"(\b{DAYS}\.?,?\s+)?\b{MONTHS}\.?\s+\d{{1,2}}(st|nd|rd|th)?\b(,?\s*20\d\d)?|"
                     rf"\b{DAYS}\.?,?\s+\d{{1,2}}/\d{{1,2}}(/\d{{2,4}})?\b|\b(12|0?1)/\d{{1,2}}(/\d{{2,4}})?\b", re.I)
AGE_TAG_RX = re.compile(r"[\(\[]\s*(all ages|18\s?\+|21\s?\+|16\s?\+|aa)\s*[\)\]]|(?<![\w$])(18|21|16)\s?\+(?!\w)|"
                        r"\ball ages\b", re.I)
TICKETS_RX = re.compile(r"\b(tickets?|tix|buy now|on sale now|rsvp( now| here| required)?|register( now)?|"
                        r"limited (tickets|availability)|sold out|low tickets|get tickets)\b", re.I)
SPAM_RX = re.compile(r"^#\d+\s*|\bfree\s+(b4|before)\s+\d{1,2}(:\d\d)?\s*(am|pm)?(\s*(w/|with)\s*rsvp)?|"
                     r"\b(w/|with)\s*rsvp\b|\bfree entry (b4|before)\b.*$|\bopen bar\b.*$|\b(\d+|one)\s*hr? open bar\b|"
                     r"\bbottle service\b.*$|\btable reservations?\b.*$|[🔥🎉🎶🎵🎄✨🎊💃🕺🎅❄️⭐️🎤🎷🎸🥂🍾👑💥🌟]+",
                     re.I)
JAMBASE_RX = re.compile(r"\s+-\s+(new york|brooklyn|queens|bronx|staten island|nyc|long island city)(,\s*ny)?\s+-\s+.*$",
                        re.I)
GENERIC_RX = re.compile(r"^(live music|music|live|concert|show|jam session|jazz jam|open jam|blues jam|open mic|"
                        r"live jazz|jazz|blues|jazz night|dj night|dj|djs|dj set|happy hour|brunch|jazz brunch|"
                        r"late night|late night jam|late set|early set|after hours|sunday brunch|live band|"
                        r"live band karaoke|karaoke|trivia|tba|tbd|event|private event|special event|"
                        r"new year'?s eve|nye|new years eve party|nye party|christmas party|holiday party|"
                        r"dance party|party|showcase|music night|live music night|weekly jam|vinyl night|"
                        r"salsa night|latin night|open mic night)( night| session| party)?s?$", re.I)


# a bare ensemble word names no act (The Stone's listings: "Duo", "Quintet", "Two Duos")
ENSEMBLE_RX = re.compile(r"^(?:(?:two|three|solo and) )?(?:solos?|duos?|trios?|quartets?|quintets?|sextets?|septets?|octets?|"
                         r"ensembles?|band)$", re.I)


def fold(s: str) -> str:
    s = unicodedata.normalize("NFKD", s)
    return "".join(ch for ch in s if not unicodedata.combining(ch))


def key(s: str | None) -> str:
    if not s:
        return ""
    s = fold(s).lower().replace("&", " and ")
    s = re.sub(r"^the\s+", "", s)
    return re.sub(r"[^a-z0-9]+", "", s)


def smart_case(s: str) -> str:
    out = []
    words = s.split(" ")
    for i, w in enumerate(words):
        core = re.sub(r"[^\w&+/.']", "", w)
        if core.upper() in ACRO or re.fullmatch(r"[A-Z]\.([A-Z]\.)+", core) or re.search(r"\d", w) and \
                re.fullmatch(r"[\dA-Z]+", core or "x"):
            out.append(w if core.upper() in ACRO and w.isupper() else w.upper() if core.upper() in ACRO else w)
            continue
        lw = w.lower()
        if i > 0 and lw in SMALL and not (out and out[-1].endswith((":", "-", "–", "|"))):
            out.append(lw)
            continue
        # capitalise after leading punctuation, and after hyphens / apostrophe-Mc
        out.append(re.sub(r"(^|[-(\"“/])([a-zà-ÿ])", lambda m: m.group(1) + m.group(2).upper(), lw))
    return " ".join(out)


def fix_case(s: str) -> str:
    letters = [c for c in s if c.isalpha()]
    if len(letters) < 3:
        return s
    up = sum(c.isupper() for c in letters) / len(letters)
    words = s.split()
    if up > 0.97 and len(letters) >= 6 and not (len(words) == 1 and len(letters) <= 5):
        return smart_case(s)
    if up == 0 and len(letters) >= 3:
        return smart_case(s)
    return s


def tidy(s: str) -> str:
    s = re.sub(r"\(\s*\)|\[\s*\]", " ", s)
    s = re.sub(r"\s{2,}", " ", s)
    s = re.sub(r"\s+([,:;!?])", r"\1", s)
    return s.strip(" -–—|:,·•/~*").strip()


def clean_title(t: str | None, venues: list[str] | None = None) -> str | None:
    """Clean one title variant for display (no construction: only removal and casing)."""
    if not isinstance(t, str) or not t.strip():
        return None
    s = html.unescape(t).replace(" ", " ")
    s = re.sub(r"\s+", " ", s).strip()
    s = JAMBASE_RX.sub("", s)
    s = re.sub(r"\s*\|\s*TicketWeb\b.*$", "", re.sub(r"^(?:buy )?tickets for\s+(?=\S)", "", s, flags=re.I))    # TicketWeb's page titles
    s = SPAM_RX.sub(" ", s)
    # "@ Venue" / "at Venue" / "| Venue" / "- Venue" tails when the tail is the venue (or anything after " @ ")
    vkeys = [key(v) for v in (venues or []) if v]
    m = re.search(r"\s(@|\bat\b|\||–|—|-|::)\s+(?:the\s+)?([^@|]+)$", s, re.I)
    if m:
        tail = m.group(2)
        tk = key(tail)
        if m.group(1) == "@" or (tk and any(tk == v or (len(v) >= 5 and (tk.startswith(v) or v.startswith(tk)))
                                           or fuzz.ratio(tk, v) >= 85 for v in vkeys)) \
                or re.fullmatch(r"(nyc|new york( city)?|brooklyn|queens|bronx|manhattan|harlem|ny)\.?", tail.strip(), re.I):
            s = s[:m.start()]
    s = AGE_TAG_RX.sub(" ", s)
    s = TICKETS_RX.sub(" ", s)
    s = DATE_RX.sub(" ", s)
    s = YEAR_RX.sub(" ", s)
    s = re.sub(r"\b\d{1,2}(:\d\d)?\s?(am|pm)\b(\s*(show|doors|start))?", " ", s, flags=re.I)
    s = tidy(s)
    s = re.sub(r"\(\s*(nyc|new york|brooklyn)\s*\)", "", s, flags=re.I)
    s = tidy(s)
    if not s or len(re.sub(r"\W", "", s)) < 2:
        return None
    return fix_case(s)


def is_generic(title: str | None, venues: list[str] | None = None) -> bool:
    if not title:
        return True
    if re.fullmatch(r"\$?\s?\d+(\.\d\d)?\s?\+?|free|sold out|tba|tbd", title.strip(), re.I):
        return True
    k = key(title)
    if GENERIC_RX.match(title.strip()) or ENSEMBLE_RX.match(title.strip()):
        return True
    for v in venues or []:
        vk = key(v)
        if vk and (k == vk or fuzz.ratio(k, vk) >= 90):
            return True
        if vk and k.startswith(vk) and GENERIC_RX.match(title[len(v):].strip(" -:|@").strip() or "x"):
            return True
    return False


def similar(a: str | None, b: str | None) -> float:
    if not a or not b:
        return 0.0
    ka, kb = fold(a).lower(), fold(b).lower()
    return max(fuzz.token_set_ratio(ka, kb), fuzz.ratio(key(a), key(b))) / 100


ADDRESS_RX = re.compile(r"^\d{1,5}[a-z]?\s+(\w+\s){0,4}(st|street|ave|avenue|blvd|boulevard|rd|road|pl|place|ln|"
                        r"lane|dr|drive|way|broadway|bowery|pkwy|parkway|ter|terrace|sq|square)\b", re.I)


def is_address(s: str | None) -> bool:
    return bool(s and ADDRESS_RX.match(s.strip()))


def clean_venue(s: str | None) -> str | None:
    if not isinstance(s, str) or not s.strip():
        return None
    v = html.unescape(s).replace(" ", " ")
    v = re.sub(r"\s+", " ", v).strip(" -|,")
    v = re.sub(r",\s*(new york|brooklyn|queens|bronx|ny|nyc)(,?\s*ny)?(\s+\d{5})?$", "", v, flags=re.I)
    v = re.sub(r"\s*\((new york|nyc|brooklyn|ny)\)$", "", v, flags=re.I)
    v = re.sub(r",?\s+(llc|inc\.?|corp\.?)$", "", v, flags=re.I)
    return fix_case(v.strip()) or None
