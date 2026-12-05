"""Address parsing for display.

The dedupe's `norm.UNIT_RX` has no word boundary after the unit keyword, so street names that start with a unit
word lose their name: "Steinway St" -> "st" ("ste" + "inway"), "Flatbush Ave" -> "ave" ("fl" + "atbush"),
"Stewart", "Sterling", "Flushing", "Florence", "Rmz"… The display stage re-parses every address with the
boundary fixed (and leaves the dedupe code and data untouched; see docs/venues/3-display/log.md).
"""
from __future__ import annotations

import re

from ..dedupe import norm as N

UNIT_FIX = re.compile(r"(?:\b(suite|ste|unit|apt|fl|floor|flr|rm|room|store|space|bsmt|basement|pmb|ph)\b\.?\s*"
                      r"(?:#\s*)?|#\s*)([a-z0-9][a-z0-9-]*)\b", re.I)
FLOOR_ORD = re.compile(r"\b\d{1,2}(st|nd|rd|th)?\s*(fl|floor|flr)\b\.?|\b(ground|lower|upper)\s+(fl|floor|level)\b", re.I)
BETWEEN = re.compile(r"\b(between|btwn|btw|from .* to|bet\.)\b", re.I)


def norm_street(s) -> str:
    s = N.fold(s)
    if not s:
        return ""
    s = s.replace("b'way", "broadway").replace("bway", "broadway")
    s = s.replace("avenue of the americas", "6 ave").replace("ave of the americas", "6 ave")
    s = FLOOR_ORD.sub(" ", s)
    s = UNIT_FIX.sub(" ", s)
    s = re.sub(r"[^a-z0-9 -]+", " ", s)
    s = re.sub(r"\b(\d+)(st|nd|rd|th)\b", r"\1", s)
    toks = [N.STREET_ABBR.get(t, t) for t in s.split()]
    return " ".join(t for t in toks if t)


STREET_TYPES = {"st", "ave", "blvd", "pl", "rd", "dr", "pkwy", "ln", "sq", "ter", "ct", "plz", "expy", "hwy", "tpke",
                "way", "loop", "aly", "slip", "walk", "row", "path", "oval", "crescent", "cres"}
TYPE_ONLY = {"st", "ave", "blvd", "pl", "rd", "dr", "pkwy", "ln", "sq", "ter", "ct", "plz", "w", "e", "n", "s", ""}


def parse(raw) -> tuple[str, str]:
    """'32-46, STEINWAY STREET' -> ('32-46', 'steinway st'); permit strings with 'between' -> ('', '')."""
    s = N.fold(raw)
    if not s or BETWEEN.search(s):
        return "", ""
    s = re.sub(r"^\s*(\d+[a-z]?(?:\s*-\s*\d+[a-z]?)?)\s*,\s*", r"\1 ", s)
    s = re.sub(r"^\s*(\d+)\s*-\s*(\d+)", r"\1-\2", s)
    m = re.match(r"\s*(\d+[a-z]?(?:-\d+[a-z]?)?)\s+(.*)$", s)
    if not m:
        return "", ""
    hn, rest = m.group(1), m.group(2).split(",")[0]
    rest = re.sub(r"\(.*?\)", " ", rest)
    rest = re.split(r"\b(at|near|corner of|nr|and)\b", rest)[0]
    st = norm_street(rest)
    toks = st.split()
    for i, t in enumerate(toks):                 # "roosevelt ave flushing" -> "roosevelt ave"
        if i > 0 and t in STREET_TYPES:
            keep = toks[:i + 1]
            if i + 1 < len(toks) and len(toks[i + 1]) == 1 and toks[i + 1].isalpha():
                keep.append(toks[i + 1])       # "ave a" style is type-first, but keep "e 4 st" intact
            st = " ".join(keep)
            break
    if st in TYPE_ONLY or not re.search(r"[a-z0-9]", st):
        return "", ""
    return hn, st


def hn_key(hn: str) -> str:
    return hn.replace("-", "")
