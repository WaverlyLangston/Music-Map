"""NYC street-sign style abbreviations: 'East 4th Street' -> 'E 4 St', 'Fourth Avenue' -> '4 Av'.

Shared by scripts/build_basemap_layers.py (tile `sign` attribute) and scripts/build_walk_graph.py (street-name
table). Rules, as on the city's green street signs:
- a leading East/West/North/South becomes E/W/N/S unless it is part of the name ('West Street', 'West End Avenue');
  a trailing one ('Central Park West') too;
- ordinals lose their suffix ('4th' -> '4', 'Fourth' -> '4', 'Twenty-Third' -> '23');
- the street type is abbreviated where it stands at the end (or start: 'Avenue A' -> 'Av A'): Avenue -> Av,
  Street -> St, Place -> Pl, Boulevard -> Blvd, Road -> Rd, Drive -> Dr, Parkway -> Pkwy, …;
- a leading 'Saint' becomes 'St' ('Saint Marks Place' -> 'St Marks Pl').
"""
from __future__ import annotations

import re

SUFFIX = {
    "avenue": "Av", "street": "St", "place": "Pl", "boulevard": "Blvd", "road": "Rd", "drive": "Dr",
    "parkway": "Pkwy", "lane": "Ln", "terrace": "Ter", "court": "Ct", "expressway": "Expy", "highway": "Hwy",
    "square": "Sq", "plaza": "Plz", "turnpike": "Tpke", "crescent": "Cres", "alley": "Aly", "bridge": "Br",
    "walk": "Walk", "loop": "Loop", "slip": "Slip", "concourse": "Concourse", "broadway": "Broadway",
}
DIRECTION = {"east": "E", "west": "W", "north": "N", "south": "S"}
# leading direction words that are part of the name rather than a direction
DIRECTION_KEEP = {("west", "end"), ("east", "end"), ("north", "end"), ("south", "end"), ("west", "side"),
                  ("east", "side")}

_UNITS = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6, "seventh": 7, "eighth": 8,
          "ninth": 9, "tenth": 10, "eleventh": 11, "twelfth": 12, "thirteenth": 13, "fourteenth": 14,
          "fifteenth": 15, "sixteenth": 16, "seventeenth": 17, "eighteenth": 18, "nineteenth": 19}
_TENS_ORD = {"twentieth": 20, "thirtieth": 30, "fortieth": 40, "fiftieth": 50, "sixtieth": 60, "seventieth": 70,
             "eightieth": 80, "ninetieth": 90, "hundredth": 100}
_TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80,
         "ninety": 90}
_ORD_RE = re.compile(r"^(\d+)(st|nd|rd|th)$", re.I)


def ordinal_number(tok: str) -> str | None:
    """'4th' -> '4', 'Fourth' -> '4', 'Twenty-Third' -> '23'; None if tok is not an ordinal."""
    m = _ORD_RE.match(tok)
    if m:
        return m.group(1)
    t = tok.lower()
    if t in _UNITS:
        return str(_UNITS[t])
    if t in _TENS_ORD:
        return str(_TENS_ORD[t])
    if "-" in t:
        a, _, b = t.partition("-")
        if a in _TENS and b in _UNITS and _UNITS[b] < 10:
            return str(_TENS[a] + _UNITS[b])
    return None


def sign(name: str | None) -> str | None:
    """NYC street-sign abbreviation of an OSM street name."""
    if not name:
        return name
    toks = name.split()
    if not toks:
        return name
    low = [t.lower() for t in toks]
    out = list(toks)
    n = len(toks)

    # street type at the end (possibly before a trailing direction), or a leading 'Avenue'
    end = n - 1
    if n >= 3 and low[end] in DIRECTION and low[end - 1] not in SUFFIX:
        out[end] = DIRECTION[low[end]]  # 'Central Park West' -> 'Central Park W'
    elif n >= 3 and low[end] in DIRECTION and low[end - 1] in SUFFIX:
        out[end] = DIRECTION[low[end]]
        end -= 1
    if n >= 2 and low[end] in SUFFIX:
        out[end] = SUFFIX[low[end]]
    if n >= 2 and low[0] == "avenue" and end != 0:
        out[0] = "Av"

    # ordinals (any position)
    for i, t in enumerate(toks):
        o = ordinal_number(t)
        if o is not None:
            out[i] = o

    # leading direction: only when something other than the street type follows, and not part of the name
    if n >= 2 and low[0] in DIRECTION:
        rest = low[1:]
        is_name = (low[0], low[1]) in DIRECTION_KEEP or (len(rest) == 1 and rest[0] in SUFFIX
                                                       and rest[0] not in ("broadway", "concourse"))
        if not is_name:
            out[0] = DIRECTION[low[0]]
    if n >= 3 and low[0] == "saint":
        out[0] = "St"
    return " ".join(out)
