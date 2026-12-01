"""Name / address / phone / domain normalization used by every matcher."""
from __future__ import annotations

import re
import unicodedata
from urllib.parse import urlsplit

LEGAL_SUFFIX = re.compile(
    r"\b(l\.?l\.?c|inc|corp(oration)?|co|ltd|l\.?p|pllc|company|enterprises?|group|holdings?|"
    r"restaurant corp|associates|management)\b\.?", re.I)
GENERIC = re.compile(r"\b(the|nyc|new york|ny|bar|lounge|club|cafe|café|music hall|hall|venue|"
                     r"restaurant|and|&|at)\b", re.I)
ABBREV = {"st": "street", "ave": "avenue", "av": "avenue", "blvd": "boulevard", "pl": "place",
          "rd": "road", "dr": "drive", "sq": "square", "ln": "lane", "e": "east", "w": "west",
          "n": "north", "s": "south", "1st": "first", "2nd": "second", "3rd": "third", "4th": "fourth"}


def _s(x) -> str:
    return x if isinstance(x, str) else ""


def strip_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def norm_name(s: str | None, drop_generic: bool = False) -> str:
    s = _s(s)
    if not s:
        return ""
    s = strip_accents(s).lower()
    s = re.sub(r"\(.*?\)", " ", s)              # "(Le) Poisson Rouge" -> keeps the rest
    s = s.replace("'", "").replace("’", "")
    s = LEGAL_SUFFIX.sub(" ", s)
    s = re.sub(r"[^a-z0-9 ]+", " ", s)
    if drop_generic:
        s = GENERIC.sub(" ", s)
    return re.sub(r"\s+", " ", s).strip()


def name_key(s: str | None) -> str:
    """Aggressive key for blocking/exact compare: no spaces, no generic words."""
    return norm_name(s, drop_generic=True).replace(" ", "")


def norm_street(s: str | None) -> str:
    s = _s(s)
    if not s:
        return ""
    s = strip_accents(s).lower()
    s = re.sub(r"[.,#]", " ", s)
    s = re.sub(r"\b(new york|manhattan|ny|nyc|usa|united states|10\d{3})\b", " ", s)
    toks = [ABBREV.get(t, t) for t in s.split()]
    s = " ".join(toks)
    s = re.sub(r"\b(\d+)(st|nd|rd|th)\b", r"\1", s)      # 3rd -> 3 (after abbrev pass)
    return re.sub(r"\s+", " ", s).strip()


def house_number(s: str | None) -> str:
    m = re.match(r"\s*(\d+[a-z]?(?:-\d+)?)\b", _s(s).lower())
    return m.group(1) if m else ""


def norm_phone(s: str | None) -> str:
    d = re.sub(r"\D", "", _s(s))
    if len(d) == 11 and d.startswith("1"):
        d = d[1:]
    return f"+1{d}" if len(d) == 10 else ""


SOCIAL_HOSTS = ("instagram.com", "facebook.com", "twitter.com", "x.com", "tiktok.com",
                "linktr.ee", "bandcamp.com", "soundcloud.com", "youtube.com", "spotify.com")
TICKET_HOSTS = ("dice.fm", "eventbrite.com", "ticketmaster.com", "ticketweb.com", "seetickets.us",
                "tixr.com", "songkick.com", "bandsintown.com", "ra.co", "donyc.com", "axs.com",
                "venuepilot.co", "ohmyrockness.com", "google.com", "yelp.com")


def domain(url: str | None) -> str:
    url = _s(url)
    if not url:
        return ""
    if "://" not in url:
        url = "http://" + url
    host = urlsplit(url).netloc.lower().split(":")[0]
    host = re.sub(r"^(www\d?|m)\.", "", host)
    if host.endswith(".gov") or host.endswith(".gov.uk") or any(host.endswith(h) for h in SOCIAL_HOSTS + TICKET_HOSTS):
        return ""  # not a venue-owned domain
    return host
