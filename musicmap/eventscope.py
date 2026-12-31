"""What counts as a "music event" for the map: the rules in one place.

The human-readable list, with history and open questions, is docs/events/music-scope.md. Rule ids (M1…)
match that page; code that applies a rule cites its id. Change a rule here and on that page together.

Where each rule is applied:
  collection   musicmap/events/schema.py  build(): only M7 (New York) and the date window; everything else is tagged
  filter stage musicmap/eventdisplay/filters.py  sets listings aside by their tags (FT rules)
  map fit      musicmap/eventdisplay/fit.py  score_event(): hard rules on top of the fitted model
"""
from __future__ import annotations

import re

RULES = {
    "M1": "In: an event whose draw is music performed live, any genre or size (open mics, jams, recitals included).",
    "M2": "Out always: karaoke, dueling pianos, trivia — even with live music (when the title or category says so).",
    "M3": "Out: comedy and stand-up. A comedy listing with live-band wording is at most borderline.",
    "M4": "Out: theatre — Broadway, plays, musicals, theatre-district venues.",
    "M5": "DJs: only vinyl or composer DJs count. Any other DJ event is out unless it also has live music "
          "(live wording, a performer with a music-platform link, or a page typed MusicEvent).",
    "M6": "Out: non-music listings — classes, talks, podcasts, screenings, tours, markets, networking, fitness.",
    "M7": "Five boroughs only: events elsewhere are dropped at collection and out at map fit.",
    "M8": "Grey areas are borderline (kept, not displayed): Nutcracker/ballet, opera, Lessons & Carols, "
          "drag or cabaret with singing, piano-bar singalongs. A jazz/band take on the Nutcracker is a concert.",
    "M9": "Collection keeps every listing in New York and in the window, with tags; one later stage filters (FT1).",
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


# ---------------------------------------------------------------- FT: filter tags --
# Collection keeps every listing that is in New York and in the window (rule FT1) and writes down what a filter might
# want to know as tags. The one place that filters is musicmap/eventdisplay/filters.py. A tag says which rule it
# belongs to, the word that matched and where it stood: a word in the title or category says what the event is, a word
# in the description may be about anything ("karaoke after the set").
TAG_RX = {
    "karaoke": ("M2", re.compile(r"\bkaraoke\b", re.I)),
    "trivia": ("M2", re.compile(r"\b(trivia|quiz night|pub quiz)\b", re.I)),
    "dueling_pianos": ("M2", re.compile(r"\bduel(l)?ing pianos?\b", re.I)),
    "comedy": ("M3", re.compile(r"\b(comedy|stand[- ]?up|comedian|(?<!jazz )(?<!free )improv)\b", re.I)),
    # "plays" alone is what musicians do ("Sam Lee plays two sets"), so only theatre's own phrases count
    "theatre": ("M4", re.compile(r"\b(broadway|off-broadway|theat(?:er|re)|musical theat\w*|drama|playwright|"
                                 r"(?:a|the|new|short|stage|one-act|full-length) plays?(?! ?list| date|ing))\b", re.I)),
    "drag": ("M8", re.compile(r"\bdrag (show|brunch)\b", re.I)),
}
AT_THEATRE_RX = re.compile(r"(?:\bat|@)\s+(?:the\s+)?[^,|@]{0,40}?\btheat(?:er|re)\b", re.I)   # a place, not a kind of show


def text_tags(title=None, category=None, description=None, venue=None) -> list[dict]:
    """[{rule, tag, where, match}] for one listing; `where` = title / category / description (the strongest place only)."""
    title = AT_THEATRE_RX.sub(" ", title or "")
    if venue and len(venue) >= 4:
        title = re.sub(re.escape(venue), " ", title, flags=re.I)
        description = re.sub(re.escape(venue), " ", description or "", flags=re.I)
    out = []
    for tag, (rule, rx) in TAG_RX.items():
        for where, txt in (("title", title), ("category", category), ("description", description)):
            m = rx.search(txt or "")
            if m:
                out.append({"rule": rule, "tag": tag, "where": where, "match": m.group(0).lower()})
                break
    return out
