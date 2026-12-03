"""What counts as a "music event" for the map: the rules in one place.

The human-readable list, with history and open questions, is docs/playbook/events/music-scope.md. Rule ids (M1…)
match that page; code that applies a rule cites its id. Change a rule here and on that page together.

Where each rule is applied:
  collection   musicmap/events/schema.py  scope_tag() / build(): drop clearly-out listings, tag the rest
  map fit      musicmap/eventdisplay/fit.py  score_event(): hard rules on top of the fitted model
"""
from __future__ import annotations

import re

RULES = {
    "M1": "In: an event whose draw is music performed live, any genre or size (open mics, jams, recitals included).",
    "M2": "Out always: karaoke, dueling pianos, trivia — even with live music.",
    "M3": "Out: comedy and stand-up. A comedy listing with live-band wording is at most borderline.",
    "M4": "Out: theatre — Broadway, plays, musicals, theatre-district venues.",
    "M5": "DJs: only vinyl or composer DJs count. Any other DJ event is out unless it also has live music "
          "(live wording, a performer with a music-platform link, or a page typed MusicEvent).",
    "M6": "Out: non-music listings — classes, talks, podcasts, screenings, tours, markets, networking, fitness.",
    "M7": "Five boroughs only: events elsewhere are dropped at collection and out at map fit.",
    "M8": "Grey areas are borderline (kept, not displayed): Nutcracker/ballet, opera, Lessons & Carols, "
          "drag or cabaret with singing, piano-bar singalongs. A jazz/band take on the Nutcracker is a concert.",
    "M9": "Collection keeps borderline listings with their evidence; only clearly-out listings are dropped.",
    "M10": "The map shows only events classed fit or likely_fit (and with date, venue, name and performers shown).",
}

# ---------------------------------------------------------------- M7: geography --
NON_NYC_CITY = re.compile(r"\b(berlin|london|paris|moncalieri|torino|turin|milan|marseille|barcelona|madrid|amsterdam|"
                          r"montclair|newark|jersey city|hoboken|asbury park|atlantic city|red bank|morristown|"
                          r"westbury|uniondale|huntington|amagansett|pawling|port chester|yonkers|white plains|"
                          r"new haven|philadelphia|boston|wantagh|patchogue|bethel|tarrytown|peekskill|nyack|"
                          r"mount kisco|ridgefield|stamford|norwalk|englewood|hackensack|princeton|"
                          r"long beach|glen cove|garden city|mineola|hempstead|freeport|sayville|bay shore|"
                          r"woodstock|kingston|poughkeepsie|beacon|saugerties|hudson|catskill|bridgeport|hartford|"
                          r"washington|baltimore|toronto|montreal|miami|los angeles|chicago|mexico city)\b", re.I)
NYC_CITY = re.compile(r"^(new york( city)?|nyc|ny|manhattan|brooklyn|queens|bronx|the bronx|staten island|"
                      r"long island city|astoria|flushing|jamaica|ridgewood|bushwick|williamsburg|harlem|"
                      r"forest hills|jackson heights|sunnyside|woodside|elmhurst|corona|bayside|rockaway( park)?|"
                      r"far rockaway|greenpoint|park slope|red hook|dumbo|gowanus|crown heights|bed-?stuy|"
                      r"maspeth|glendale|middle village|college point|whitestone|kew gardens|rego park|"
                      r"howard beach|ozone park|richmond hill|st\.? george|new york, ny|washington heights|"
                      r"hudson (yards|square)|inwood|chelsea|soho|tribeca|east village|west village)$", re.I)
NYC_BOX = (40.49, 40.92, -74.27, -73.69)
DONYC_CITY_RX = re.compile(r" in ([A-Za-z][A-Za-z .'-]{1,30}?), (?:Mon|Tue|Wed|Thu|Fri|Sat|Sun|Dec|Jan)\b")


def nyc_name(c: str) -> bool:
    from rapidfuzz import fuzz
    c = c.strip().lower()
    if NYC_CITY.match(c):
        return True
    return any(fuzz.ratio(c, x) >= 85 for x in ("brooklyn", "manhattan", "queens", "new york", "bronx",
                                                  "staten island", "long island city", "ridgewood", "astoria"))


def away_from_nyc(city=None, lat=None, lon=None, text=None, source=None) -> str | None:
    """M7 for one sighting: the place it is held if that is clearly outside the five boroughs, else None.

    Evidence: a non-NYC city name, coordinates well outside NYC, or DoNYC's 'at X in City, Day' line (DoNYC's
    calendar covers the tri-state area under NYC venue names)."""
    if source == "donyc" and isinstance(text, str) and text:
        hits = DONYC_CITY_RX.findall(text)
        if hits:
            c = hits[-1].strip()
            if " at " not in c and not nyc_name(c):
                return c
    if isinstance(city, str) and city.strip():
        c = city.strip()
        if not nyc_name(c) and NON_NYC_CITY.search(c):
            return c
    try:
        la, lo = float(lat), float(lon)
    except (TypeError, ValueError):
        return None
    if la != la or lo != lo or (abs(la) < 1 and abs(lo) < 1):
        return None
    if not (NYC_BOX[0] <= la <= NYC_BOX[1] and NYC_BOX[2] <= lo <= NYC_BOX[3]):
        if abs(la - 40.7) > 0.35 or abs(lo + 73.95) > 0.45:
            return f"coordinates {la:.2f},{lo:.2f}"
    return None


# ---------------------------------------------------------------- M8: grey areas --
GREY_RX = re.compile(r"\b(nutcracker|ballet|opera(?!\s+(house|bar|hall|lounge))|lessons\s*(and|&)\s*carols|"
                     r"carol (service|sing|singalong|sing-along)|cabaret|drag (show|brunch|queen|king|bingo|night)|"
                     r"piano bar|sing-?along|singalong)\b", re.I)


# a jazz or band take on the Nutcracker (Ellington's suite, a holiday trio set) is a concert, not the ballet
CONCERT_TAKE_RX = re.compile(r"\b(jazz|trio|quartet|quintet|big band|band|swing|suite)\b", re.I)


def grey_area(text: str | None) -> str | None:
    """M8: the grey-area wording found in a title, or None."""
    m = GREY_RX.search(text or "")
    if not m:
        return None
    w = m.group(0).lower()
    if w in ("nutcracker", "ballet") and CONCERT_TAKE_RX.search(text or ""):
        return None
    return w
