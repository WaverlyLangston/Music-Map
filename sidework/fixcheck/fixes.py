"""The five collector fixes proposed in the title review (Dec 18), written as plain functions over one saved event page.

Side work (vet-venue-map-work): a trial, not wired into the pipeline. Each function takes what a collector already has
when it reads an event page (the page text, its JSON-LD, the record it stored) and returns what the fix would store.

  F1  names in the full description, DICE's Lineup block and the page's structured performer list
  F2  performers read from the title: the main project's title_acts() plus extra series words, gated as proposed
  F3  show time over doors time; price from DoNYC's "Tickets:" line, "free" and "suggested donation"
  F4  the Eventbrite event address kept as the ticket link; a structured performer equal to the venue ignored
  F5  each night of a run kept as its own event (checked against the stored events; no page needed)

A page is a dict: {"url", "final", "text", "jsonld": [str], "meta": str}. Everything read from a page is data.
"""
from __future__ import annotations

import html
import json
import re

from musicmap.eventdisplay import title_rules as TR
from musicmap.eventdisplay.text import key

# ------------------------------------------------------------------ pages ----


def read_page(path) -> dict:
    s = open(path, encoding="utf-8", errors="replace").read()

    def sec(a, b):
        if f"===== {a} =====" not in s:
            return ""
        return s.split(f"===== {a} =====", 1)[1].split(f"===== {b}", 1)[0]
    return {"text": sec("TEXT", "LINKS").strip(), "jsonld": [x for x in sec("JSON-LD", "IMAGES").strip().split("\n") if x.strip()],
            "meta": sec("META", "JSON-LD").strip(),
            "links": s.split("===== LINKS (text -> href) =====", 1)[1] if "===== LINKS (text -> href) =====" in s else ""}


def ld_events(page) -> list[dict]:
    out = []

    def walk(x):
        if isinstance(x, list):
            for y in x:
                walk(y)
        elif isinstance(x, dict):
            t = x.get("@type")
            t = t if isinstance(t, list) else [t]
            if any(isinstance(z, str) and "Event" in z for z in t):
                out.append(x)
            for k in ("@graph", "itemListElement", "item", "mainEntity"):
                if k in x:
                    walk(x[k])
    for s in page.get("jsonld", []):
        try:
            walk(json.loads(s))
        except Exception:
            pass
    return out


def platform(url: str) -> str:
    u = (url or "").lower()
    for k in ("dice.fm", "eventbrite", "donyc", "viewcy", "nyc-noise", "songkick", "ohmyrockness", "allevents",
              "jazz.org", "juilliard", "ticketweb", "venuepilot", "ra.co", "pools.events"):
        if k in u:
            return k
    return "other"


# ---------------------------------------------------------- name helpers ----
NAME_W = r"(?:[A-ZÀ-ÖØ-Þ][\w'’.\-À-ÿ]*|[A-Z]{2,}|\d+/\d+)"
NAME_RX = re.compile(rf"{NAME_W}(?:\s+(?:{NAME_W}|de|da|del|la|le|van|von|y|&|and|the|of))*")
GENERIC = re.compile(r"^(?:performance|doors?(?: open)?|dj set|live|live set|support|special guests?|tba|tbd|more|"
                     r"and more|friends|guests?|headliner|opener|venue|lineup|line-up|about|presented by.*|"
                     r"follow|open in maps|get tickets|tickets?|music|show|the|a|an|new york|nyc|brooklyn|doors close|vocals?|piano|bass|"
                     r"drums|guitar|sax(?:ophone)?|trumpet|dancers?|singers?|choir|chorus|.*-based|.*'s|.*’s|ical|gcal|map|share|tix)$", re.I)
ROLE_RX = re.compile(r"\s*[\(,–-]\s*(?:on\s+)?(?:piano|keys|keyboards?|bass|upright bass|double bass|drums|guitar|vocals?|"
                     r"voice|sax(?:ophone)?|alto sax|tenor sax|bari(?:tone)? sax|trumpet|trombone|violin|viola|cello|"
                     r"percussion|organ|clarinet|flute|harp|accordion|tabla|horns?|soprano|tenor|baritone|mezzo|"
                     r"conductor|music director|dj)\)?\s*$", re.I)


def clean_name(s: str) -> str | None:
    s = html.unescape(s).strip(" \t-–—:|,.;•*!\"“”")
    s = ROLE_RX.sub("", s).strip(" -–—:|,.;")
    s = re.sub(r"^(?:and|with|plus|feat\.?|ft\.?|featuring|special guests?:?|w/)\s+", "", s, flags=re.I)
    if not s or len(key(s)) < 2 or GENERIC.match(s) or len(s.split()) > 7:
        return None
    if TR.NOT_A_NAME_RX.search(s):
        return None
    return s


def is_venue(name: str, venue: str) -> bool:
    """Exactly the venue's name ("Barbès"), not a house band named after it ("The Birdland Big Band")."""
    strip = lambda s: key(re.sub(r"^the\s+", "", str(s), flags=re.I))
    return bool(strip(name)) and strip(name) == strip(venue)


def same_name(a: str, b: str) -> bool:
    ka, kb = key(TR.GROUP_RX.sub("", a)), key(TR.GROUP_RX.sub("", b))
    return bool(ka and kb) and (ka == kb or (min(len(ka), len(kb)) >= 5 and (ka in kb or kb in ka)))


# -------------------------------------------------------------------- F1 ----
def dice_lineup(text: str) -> list[str]:
    """DICE's Lineup block: names between 'Lineup' and 'Venue', with set times dropped."""
    m = re.search(r"\nLineup\n(.*?)\nVenue\n", "\n" + text, re.S)
    if not m:
        return []
    out = []
    for ln in m.group(1).split("\n"):
        ln = ln.strip()
        if not ln or re.fullmatch(r"\d{1,2}:\d{2}\s*[AP]M", ln, re.I):
            continue
        n = clean_name(ln)
        if n:
            out.append(n)
    return out


def ld_performers(page, venue: str, title: str) -> list[str]:
    out = []
    for e in ld_events(page)[:1]:
        p = e.get("performer") or e.get("performers") or []
        p = p if isinstance(p, list) else [p]
        for x in p:
            n = x.get("name") if isinstance(x, dict) else x if isinstance(x, str) else None
            if not n:
                continue
            n = clean_name(n)
            # F4b: a structured performer that is the venue (Viewcy puts "Barbès" there) or repeats the event title
            kt, kn = key(title), key(n or "")
            if not n or is_venue(n, venue) or kn == kt or (len(kt) >= 8 and (kt in kn or kn in kt)):
                continue
            out.append(n)
    return out


def own_block(page, title: str) -> str:
    """On a listing page (nycnoise saves the whole month), only the block of this event: from its title to the next blank line run."""
    t = page.get("text", "")
    if "#event-" not in (page.get("final") or ""):
        return t
    head = re.sub(r"\s+", " ", title).strip()[:25]
    for w in [head] + [w for w in re.findall(r"[^\W\d_]{4,}", title)][:3]:
        m = re.search(re.escape(w).replace("\\ ", r"\s+"), t, re.I)
        if m:
            # nycnoise: one bullet line per event ("• 8pm: title @ venue ..."), ending at the next bullet or day
            return re.split(r"\n\s*•|\[go to top\]|\ntix\n", t[m.start():m.start() + 900], maxsplit=1)[0]
    return ""


def description(page) -> str:
    """The event's own text: JSON-LD description if long, else the visible text after 'About'/'Overview'."""
    best = ""
    for e in ld_events(page)[:1]:
        d = e.get("description")
        if isinstance(d, str) and len(d) > len(best):
            best = html.unescape(re.sub(r"<[^>]+>", "\n", d))
    t = page.get("text", "")
    m = re.search(r"\n(?:About|Overview|About this event|Event Details|Description)\n(.*)", "\n" + t, re.S)
    body = m.group(1) if m else t
    body = re.split(r"\n(?:Lineup\n|Venue\n|Location\n|Refund Policy|Tags\n|Organized by|Report this event|"
                    r"Featured\nCities|More events|You might also like)", body)[0]
    return body if len(body) > len(best) else best


# "joined by" (sidemen) and "starring" (film or stage cast) are left out: they name people who are not the billed act
CUE_RX = re.compile(r"(?:\bfeaturing|\bfeat\.|\bft\.|\bspecial guests?:?|\bwith special guests?|"
                    r"\bw/|\bsupport from|\bopening(?: act)?s?:?|\bline-?up:?|\bperformers?:|\bhosted by)\s+", re.I)
TIMED_RX = re.compile(r"^\s*(?:\d{1,2}(?::\d{2})?\s*(?:am|pm)\s*[-–—:|]?\s*(?P<a>.+)|(?P<b>.+?)\s*[-–—:|@]\s*\d{1,2}(?::\d{2})?\s*(?:am|pm))\s*$",
                      re.I)
HANDLE_RX = re.compile(r"(?<![\w.])@([A-Za-z0-9_.]{3,30})(?![\w])")


def names_after_cue(seg: str) -> list[str]:
    seg = re.split(r"(?<!\b[A-Z])(?<!\b(?:St|Dr|Jr|Mr|Ms|Sr))[.!?](?=\s|$)|\n|\s[-–—]\s|\bon (?:piano|bass|drums|sax)\b", seg)[0]
    out = []
    for part in re.split(r",\s*|\s+(?:and|&)\s+(?=[A-Z])|\s*\+\s*", seg):
        m = NAME_RX.match(part.strip())
        if m:
            n = clean_name(m.group(0))
            if n and not re.search(r"\b(?:special|guest|band|music|night|show|tickets?)$", n, re.I):
                out.append(n)
    return out[:8]


def desc_names(desc: str, venue: str, host_ok: bool = False) -> list[str]:
    names = []
    for m in CUE_RX.finditer(desc):
        cue = m.group(0).lower()
        if "hosted by" in cue and not host_ok:
            continue          # a host is not the act (open mics)
        names += names_after_cue(desc[m.end():m.end() + 160])
    for ln in desc.split("\n"):
        m = TIMED_RX.match(ln)
        if m:
            n = clean_name(m.group("a") or m.group("b") or "")
            if n and NAME_RX.fullmatch(n) and not re.search(r"\b(?:doors?|show|music|set|dinner|brunch|instruction)\b", n, re.I):
                names.append(n)
    hs = HANDLE_RX.findall(desc)
    if len(hs) >= 2:          # a list of acts given as Instagram handles
        names += ["@" + h for h in hs if not same_name(h, venue)]
    out = []
    for n in names:
        if not same_name(n, venue) and not any(same_name(n, o) for o in out):
            out.append(n)
    return out


def f1_names(page, venue: str, title: str, prose: bool = True) -> dict:
    """Names a collector could store from the page itself: Lineup block, structured performers, then the description."""
    if re.search(r"open[ -]?mic", title, re.I):
        return {"names": [], "where": []}      # hosts and house bands of an open mic are not its acts
    if "#event-" in (page.get("final") or ""):
        page = {**page, "text": own_block(page, title), "jsonld": []}
    t = page.get("text", "")
    got, where = [], []
    for label, ns in (("Lineup block", dice_lineup(t)), ("Page's performer field", ld_performers(page, venue, title)),
                      ("Description", desc_names(description(page), venue) if prose else [])):
        new = [n for n in ns if not any(same_name(n, o) for o in got)]
        if new:
            got += new
            where.append(label)
    return {"names": got, "where": where}


# -------------------------------------------------------------------- F2 ----
EXTRA_PRESENTS = re.compile(r"^(?:.{2,60}?\bpresents?\b\s*:?\s*(?:singer/songwriter\s+)?|where worlds collide\s*:\s*|"
                            r"concerts in the heights\s*[-–—]\s*vocal recital with\s+|amster yard sounds\.\s*\w+\s*:\s*)", re.I)
EXTRA_TAIL = re.compile(r"\s*(?:[-–—|:]\s*)?(?:&|and)\s+(?:his\s+)?band$|\s+&\s+friends$|\s+at\s+(?:bmk|the\s+\w+)$|"
                        r"\s+(?:jazz|live)$|\s+lp release show\b.*$|\s*:\s*the birthday jam$|\s+album release party\b.*$|"
                        r"\s*,?\s*day\s*#?\s*\d*(?:/\d+)?$", re.I)
STARRING_RX = re.compile(r"^.*?\bstarring\s+", re.I)
CONDUCTED_RX = re.compile(r"^(.+?)\s+(?:composers concert\s+)?conducted by\s+(.+)$", re.I)
PROGRAM_RX = re.compile(r"\b(?:recital|competition|winners'? concert|faculty|showcase|open mic|for kids|kids|young people'?s|"
                        r"choral|chorus|school of|tribute|celebrating|hall of fame|awards?|festival|fest\b|in concert$)", re.I)


def f2_title(title: str, venue: str) -> dict:
    """Main's title_acts(), with the extra series words from the review. Returns acts and whether they would show."""
    base = TR.title_acts(title, [venue])
    t = html.unescape(title)
    t = STARRING_RX.sub("", t) if re.search(r"\bstarring\b", t, re.I) else t
    m = CONDUCTED_RX.match(TR.NOTE_RX.sub(" ", t).strip())
    extra_acts = [m.group(1).strip(), m.group(2).strip()] if m else []
    t = re.sub(r",\s*(?:cello|piano|violin|viola|bass|guitar|voice|soprano|tenor|viola\s*&\s*composer|composer)\b", "", t, flags=re.I)
    t2 = EXTRA_PRESENTS.sub("", t)
    prev = None
    while prev != t2:
        prev, t2 = t2, EXTRA_TAIL.sub("", t2).strip()
    fixed = TR.title_acts(t2, [venue]) if not extra_acts else {"suspect": "likely", "acts": extra_acts, "why": "conducted by"}
    if base["suspect"] == "no" and fixed["suspect"] != "no" and TR.NO_ACT_RX.search(title):
        fixed = base          # main already rules the title out as a kind of event
    return {"base": base, "fixed": fixed}


def gate_main(acts: list[str]) -> list[str]:
    """ES12 on main: an act from the title shows only if it is already in our performer records."""
    return [a for a in acts if TR.match_known(a)]


def gate_proposed(fixed: dict, page_names: list[str], title: str) -> list[str]:
    """Proposed: the title fills performers when the page names nobody else, the title reads as a name, and it is not a
    program title. When the page names acts, the page wins (title acts that match one of them are kept first)."""
    acts = fixed["acts"] if fixed["suspect"] in ("likely", "possible") else []
    if page_names:
        keep = [a for a in acts if any(same_name(a, n) for n in page_names)]
        return keep + [n for n in page_names if not any(same_name(n, k) for k in keep)]
    if fixed["suspect"] != "likely" or TR.NO_ACT_RX.search(title):
        return []
    return [a for a in (EXTRA_TAIL.sub("", x).strip() for x in acts) if a and not PROGRAM_RX.search(a)]


# -------------------------------------------------------------------- F3 ----
CLOCK = r"(\d{1,2})(?::(\d{2}))?\s*(am|pm|a\.m\.|p\.m\.)"
SHOW_RX = re.compile(rf"\b(?:show(?:time)?|performance|music|first set|concert|starts?)\s*(?:at|:|begins at|starts at)?\s*{CLOCK}", re.I)
DOORS_RX = re.compile(rf"\bdoors?(?:\s+open)?\s*(?:at|:)?\s*{CLOCK}", re.I)


def _mins(h, m, ap) -> int:
    h = int(h) % 12 + (12 if ap.lower().startswith("p") else 0)
    return h * 60 + int(m or 0)


def hhmm(mins: int) -> str:
    return f"{mins // 60:02d}:{mins % 60:02d}"


def f3_time(page, start: str | None) -> dict:
    """If the page gives a show time later than the stored start, and the stored start is the doors time, use the show time."""
    t = page.get("text", "")
    lineup = re.search(r"\nLineup\n(.*?)\nVenue\n", "\n" + t, re.S)
    shows = []
    if lineup:
        blk = re.sub(r"doors? close\s*\n?\s*\d{1,2}:\d{2}\s*[AP]M", " ", lineup.group(1), flags=re.I)
        shows += [_mins(*re.match(r"(\d{1,2}):(\d{2})\s*([AP]M)", x, re.I).groups())
                  for x in re.findall(r"\d{1,2}:\d{2}\s*[AP]M", blk, re.I)]
    d = description(page)
    shows += [_mins(*m.groups()) for m in SHOW_RX.finditer(d)]
    doors = [_mins(*m.groups()) for m in DOORS_RX.finditer(t)]
    m2 = re.search(r"Doors open\s*(\d{1,2}):(\d{2})\s*([AP]M)", t, re.I)
    if m2:
        doors.append(_mins(*m2.groups()))
    s = None
    if isinstance(start, str) and re.match(r"\d{2}:\d{2}", start[-5:]):
        s = int(start[-5:-3]) * 60 + int(start[-2:])
    out = {"start": start[-5:] if s is not None else None, "doors": None, "changed": False, "why": ""}
    later = sorted(x for x in shows if s is not None and 0 < x - s <= 180)
    if later and (s in doors or not doors):
        out.update(start=hhmm(later[0]), doors=hhmm(s), changed=True,
                   why="page gives a later show time; stored start equals doors" if s in doors else "page gives a later show time")
    return out


PRICE_LINE = re.compile(r"Tickets:\s*([^\n]{1,80})")
MONEY = re.compile(r"\$\s?(\d+(?:\.\d{2})?)")


def f3_price(page, plat: str) -> dict:
    """DoNYC's 'Tickets:' line, or 'free' / 'suggested donation' in the event text."""
    t = page.get("text", "")
    if plat == "donyc":
        m = PRICE_LINE.search(t)
        if m:
            line = m.group(1)
            if re.search(r"\bfree\b", line, re.I) and not MONEY.search(line):
                return {"price": "Free", "why": "DoNYC Tickets: line"}
            v = [float(x) for x in MONEY.findall(line)]
            if v:
                return {"price": f"${min(v):g}" + (f"–${max(v):g}" if max(v) > min(v) else ""), "why": "DoNYC Tickets: line"}
    d = description(page)
    m = re.search(r"\$\s?(\d+(?:\.\d{2})?)\s*suggested donation|suggested donation (?:of )?\$\s?(\d+)", d, re.I)
    if m:
        return {"price": f"${m.group(1) or m.group(2)} suggested donation", "why": "suggested donation"}
    if "#event-" in (page.get("final") or ""):
        d = own_block(page, page.get("title", ""))
    if re.search(r"(?<!alcohol )(?<!alcohol-)(?<!smoke )(?<!drug )\b(?:free(?: and open to the public| admission| event|"
                 r", no tickets required)|admission is free|free w/ rsvp|free with rsvp)\b", d, re.I):
        return {"price": "Free", "why": "free in the event text"}
    return {"price": None, "why": ""}
