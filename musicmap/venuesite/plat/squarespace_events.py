"""Squarespace events (tier 2): server-rendered event lists and event pages, no JSON.

Squarespace's default robots.txt disallows `?format=json`, `?format=ical`, `?view=`, `?month=` and `/api/` for every
user agent, so the collection JSON and the calendar-block API are off limits. What is allowed and server-rendered:
  * the events collection page (`article.eventlist-event`: upcoming, then the latest past events): title, link,
    `time.event-date` (1 or 2 for multi-day), 12-hour start/end times, excerpt or description HTML;
  * summary blocks on other pages (`.summary-item-record-type-event`): title, link, date — no times (needs detail);
  * each event page (`.eventitem-meta`, `.eventitem-column-content`): the same times plus the full body (lineup,
    per-set ticket buttons, price lines).

Config (source options):
  list_urls: [collection page urls]          # article.eventlist-event lists (upcoming + past)
  summary_urls: [page urls]                  # pages with event summary blocks (detail pages always fetched)
  detail: false|true|missing_lineup          # fetch in-window event pages (all, or only where the list has no lineup)
  sets_from: [title, excerpt, body]          # where "8 & 9:30" / "Sets at 7pm + 9pm" / "TWO SETS: 9PM & 10:15PM"
  lineup_from: [excerpt, body]               # structured lineups only ("Name -instrument", "FEATURING: a, b (Bass)")
  price_from: [excerpt, body]                # first price-like line ($, cover, donation, free)
  price_default: "No cover"                  # page-wide price statement, used when an event states none
  max_pages: 1                               # follow the list's "older" pagination this many extra times
  exclude_address: regex                     # v17: drop list items whose address line matches (off-site shows)
  one_night_under_hours: 24                  # v18: a two-date listing shorter than this is one night
Items: one per night (multi-day events expand) and per set when the page lists two or more set times.
"""
from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup, NavigableString

from ..extract import parse_start, times_in
from ..settings import WINDOW_END, WINDOW_START

VERSION = 19   # v19 (2026-12-30): opt-in lineup_comma, sets_words (Bar LunAtico)

TICKET_HOSTS = {"ovationtix": "ovationtix", "eventbrite": "eventbrite", "dice.fm": "dice", "tixr": "tixr",
                "ticketweb": "ticketweb", "etix": "etix", "seetickets": "seetickets", "ticketmaster": "ticketmaster",
                "axs.com": "axs", "opendate": "opendate", "showclix": "showclix", "ticketleap": "ticketleap",
                "universe.com": "universe", "prekindle": "prekindle", "tickettailor": "tickettailor",
                "humanitix": "humanitix", "simpletix": "simpletix", "brownpapertickets": "brownpapertickets",
                "venuepilot": "venuepilot", "squadup": "squadup", "freshtix": "freshtix",
                "partiful.com/e/": "partiful", "checkout.square.site": "square", "pools.events/event/": "pools", "posh.vip/e/": "posh", "eventim.us/event": "eventim", "ra.co/events/": "resident_advisor",
                "tickeri.com": "tickeri", "eventcartel.com": "eventcartel"}
NOT_TICKET_RX = re.compile(r"livestream|stream|sponsor|donat|gift|member|merch|subscri", re.I)
INSTR = (r"piano|keys|keyboards?|bass|drums?|percussion|guitars?|vocals?|voice|sax(?:ophones?)?|saxes|alto|tenor|"
         r"baritone|soprano|trumpet|trombone|clarinet|flute|vibes|vibraphone|marimba|organ|violin|viola|cello|oud|"
         r"zither|kanun|qanun|uke|ukulele|harp|accordion|tuba|congas?|synths?|electronics|banjo|mandolin|harmonica|"
         r"compositions?|composer|bandoneon|horn|cornet|steel pan|tabla|sitar|cuatro|tres|timbales|bongos|"
         r"n['’]?goni|kora|zabumba|talking drum|guembri|qu?ar[kq][ae]bs?|turntables|reeds|winds|strings|cajon|melodica|euphonium|bassoon|oboe|fiddle|lap steel|pedal steel|gt|"
         r"flugelhorn|rhodes|wurlitzer|moog|sampler|mc|dj|spoken word|poetry|tap|dance|conductor|director")
INSTR_RX = re.compile(rf"\b(?:{INSTR})\b", re.I)
GROUP_HEADER_RX = re.compile(rf"^(?:featuring|feat\.?|with|w/|vocalists?|singers?|composers?|special guests?|"
                             rf"rhythm section|line-?up|personnel|band|horns|(?:{INSTR})s?)$", re.I)
PLACEHOLDER_RX = re.compile(r"^(?:tba|tbd|tbc|special guests?|guests?|and friends|friends|more|others)$", re.I)
NAME_TOKEN = r"[“\"]?[A-ZÀ-ÖØ-Þ][\w'’.\-À-ÿ]*[”\"]?"
NAME_RX = re.compile(rf"^(?:{NAME_TOKEN}|de|da|del|della|di|van|von|der|la|le|du|dos|das|y|e|bin|ibn|al|el|"
                     rf"[A-Z]\.)(?:\s+(?:{NAME_TOKEN}|de|da|del|della|di|van|von|der|la|le|du|dos|das|y|bin|al|el|"
                     rf"[A-Z]\.|Jr\.?|Sr\.?|III|II|IV)){{0,4}}$")
LINEUP_RX = re.compile(r"^(?P<name>.{2,48}?)\s*(?:\s[~–—-]\s*|[~–—]\s*|-\s+|\s+-(?=[a-z]))(?P<inst>[A-Za-z].{0,60})$")
PAREN_RX = re.compile(r"^(?P<name>.{2,48}?)\s*\((?P<inst>[^)]{1,40})\)\s*(?:for\s+.+)?$")
PRICE_LINE_RX = re.compile(r"\$\s?\d|\bno cover\b|\bcover(?!\s+(?:bands?|show|collective|songs?|night|set))\b(?!\s+[A-Z])|\bsuggested donation\b|\bfree\b|\bno music charge\b|"
                           r"\bno charge\b|\badmission\b", re.I)
PRICE_SKIP_RX = re.compile(r"sponsor|member|gift card|posted in|donations?\s*(?:page|link)|merch|parking", re.I)
WEEKDAYS = {"mon": 0, "tue": 1, "wed": 2, "thu": 3, "fri": 4, "sat": 5, "sun": 6}
WD_RX = re.compile(r"\b(mon|tue|wed|thu|fri|sat|sun)[a-z]*\.?", re.I)
# "8 & 9:30", "7pm + 9pm", "9PM & 10:15PM", "7:30, 9:30" (two or more times joined by &, +, and, ',')
T = r"\d{1,2}(?::\d{2})?\s*(?:[ap]\.?m\.?)?"
SETS_RX = re.compile(rf"(?<![\d:$])({T}(?:\s*(?:&|\+|and|,)\s*{T})+)(?![\d:])", re.I)


def _txt(el) -> str:
    return re.sub(r"\s+", " ", el.get_text(" ", strip=True)).strip() if el else ""


def html_lines(el) -> list[str]:
    """Text of an HTML fragment, one line per <p>/<br>/block (Squarespace rich text)."""
    if el is None:
        return []
    if isinstance(el, str):
        el = BeautifulSoup(el, "lxml")
    el = BeautifulSoup(str(el), "lxml")
    for x in el.select("style, script, noscript"):
        x.decompose()
    for br in el.find_all("br"):
        br.replace_with(NavigableString("\n"))
    for b in el.find_all(["p", "div", "li", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "figcaption"]):
        b.insert_after(NavigableString("\n"))
    out = []
    for ln in el.get_text("").split("\n"):
        ln = re.sub(r"[ \t\u00a0\u200b\u200c\u200d\u2060\ufeff]+", " ", ln).strip()
        if ln:
            out.append(ln)
    return out


# ------------------------------------------------------------------ parsing ---------
def _meta(scope) -> dict:
    """Dates and 12-hour times from an eventlist/eventitem meta block."""
    dates = [t.get("datetime") for t in scope.select("time.event-date") if t.get("datetime")]
    times = []
    for t in scope.select("time"):
        cls = " ".join(t.get("class") or [])
        if ("12hr" in cls or "localized" in cls) and re.search(r"[ap]\.?m", _txt(t), re.I):
            # older templates put the range in one element: '9:00pm – 11:30pm'
            times += re.findall(r"\d{1,2}(?::\d{2})?\s*[ap]\.?m\.?", _txt(t), re.I) or [_txt(t)]
    return {"dates": dates, "times": times}


def _ld_event(soup) -> dict | None:
    import json
    for s in soup.select('script[type="application/ld+json"]'):
        try:
            j = json.loads(s.string or "")
        except (json.JSONDecodeError, TypeError):
            continue
        for n in (j if isinstance(j, list) else [j]):
            if isinstance(n, dict) and n.get("@type") == "Event" and n.get("startDate"):
                return n
    return None


def _class_cats(el, sel: str) -> list[str]:
    """v10: tags/categories as the page marks them: linked labels, else 'tag-live-music' / 'category-dj' class tokens."""
    out = [_txt(c) for c in el.select(sel)] if hasattr(el, "select") else []
    cls = (el.get("class") or []) if hasattr(el, "get") else []
    out += [re.sub(r"^(?:tag|category)-", "", c).replace("-", " ") for c in cls if re.match(r"(?:tag|category)-.", c)]
    seen, res = set(), []
    for c in out:
        if c and c.lower() not in seen:
            seen.add(c.lower()); res.append(c)
    return res


def parse_list(html: str, page_url: str) -> list[dict]:
    """Collection page -> base events (one per article)."""
    soup = BeautifulSoup(html, "lxml")
    out = []
    for a in soup.select("article.eventlist-event"):
        link = a.select_one("a.eventlist-title-link[href]") or a.select_one("a[href]")
        cls = " ".join(a.get("class") or [])
        m = _meta(a.select_one(".eventlist-meta") or a)
        ex = a.select_one(".eventlist-excerpt") or a.select_one(".eventlist-description")
        out.append({"title": _txt(a.select_one(".eventlist-title")), "url": urljoin(page_url, link["href"]) if link else None,
                    "dates": m["dates"], "times": m["times"], "multiday": "multiday" in cls or len(set(m["dates"])) > 1,
                    "excerpt_html": str(ex) if ex else "", "past": "eventlist-event--past" in cls,
                    "categories": _class_cats(a, ".eventlist-cats a, .eventlist-tags a, .event-tags a") or None,
                    "status_text": _txt(a.select_one(".eventlist-datetag-status")) or None,
                    "address": _txt(a.select_one(".eventlist-meta-address")) or None,
                    "source_url": page_url})
    return out


def parse_summary(html: str, page_url: str) -> list[dict]:
    """Summary blocks -> event links with date (deduplicated by url)."""
    soup = BeautifulSoup(html, "lxml")
    out, seen = [], set()
    for s in soup.select(".summary-item-record-type-event"):
        link = s.select_one("a.summary-title-link[href]") or s.select_one("a[href]")
        if not link:
            continue
        u = urljoin(page_url, link["href"])
        d = _txt(s.select_one("time.summary-metadata-item--date"))
        key = (u, d)
        if key in seen:
            continue
        seen.add(key)
        out.append({"title": _txt(s.select_one(".summary-title")), "url": u, "date_text": d, "source_url": page_url})
    return out


def parse_event_page(html: str, page_url: str) -> dict:
    soup = BeautifulSoup(html, "lxml")
    item = soup.select_one("article.eventitem") or soup.select_one(".eventitem") or soup
    m = _meta(item.select_one(".eventitem-meta") or item)
    body = item.select_one(".eventitem-column-content") or item.select_one(".sqs-layout") or \
        item.select_one(".eventitem-content")      # v11: templates without the column wrapper
    cls = " ".join((item.get("class") or []) if hasattr(item, "get") else [])
    if not m["dates"]:          # older templates: no datetime attributes; the page's Event JSON-LD has them
        from ..extract import parse_start
        ld = _ld_event(soup)
        if ld:
            d0, t0 = parse_start(ld.get("startDate"))
            d1, t1 = parse_start(ld.get("endDate")) if ld.get("endDate") else (None, None)
            if d0:
                m["dates"] = [d0.isoformat()] + ([d1.isoformat()] if d1 and d1 != d0 else [])
                if not m["times"] and t0:
                    m["times"] = [t0] + ([t1] if t1 else [])
    return {"title": _txt(item.select_one(".eventitem-title")), "dates": m["dates"], "times": m["times"],
            "multiday": "multiday" in cls or len(set(m["dates"])) > 1, "body_html": str(body) if body else "",
            "categories": _class_cats(item, ".eventitem-meta-cats a, .eventitem-meta-tags a, .eventitem-cats a, "
                                            ".eventitem-tags a") or None,
            "url": page_url}


# ------------------------------------------------------------------ fields ----------
def _norm_set_text(s: str) -> str:
    """Bare hours get ':00' so the shared time parser reads them ('8 & 9:30' -> '8:00 & 9:30')."""
    return re.sub(r"(?<![\d:])(\d{1,2})(?![\d:])(?!\s*[ap]\.?m)", r"\1:00", s, flags=re.I)


def find_sets(texts: list[str], need_word: bool) -> tuple[list[str], str | None]:
    """-> (['20:00', '21:30'], raw) when a text lists two or more set times."""
    for t in texts:
        if not t:
            continue
        if need_word and not re.search(r"\bsets?\b", t, re.I):
            continue
        if re.search(r"live\s*stream|stream(?:ing)?\b", t, re.I):     # livestream times are not the room's sets
            continue
        for m in SETS_RX.finditer(t):
            raw = m.group(1)
            # a range like '6-7:30' or '8-11pm' is one slot, not sets
            end = m.start(1) + len(raw.rstrip())
            pre, post = t[max(0, m.start() - 1):m.start()], t[end:end + 1]
            if pre in ("-", "–") or post in ("-", "–"):
                continue
            ts = times_in(_norm_set_text(raw))
            if len(ts) >= 2 and all(int(x[:2]) >= 12 or int(x[:2]) < 4 for x in ts):
                return ts, raw.strip()
    return [], None


def price_line(lines: list[str]) -> str | None:
    """First price-like line; v8: following lines that are also prices (tiers listed one per line) are joined."""
    for i, ln in enumerate(lines):
        if PRICE_LINE_RX.search(ln) and not PRICE_SKIP_RX.search(ln):
            out = []
            for l2 in lines[i:i + 5]:
                if not (PRICE_LINE_RX.search(l2) and not PRICE_SKIP_RX.search(l2)) or \
                        (out and not re.search(r"\$\s?\d", l2)):
                    break
                l2 = re.sub(r"\*{2,}", " ", l2).strip(" *")
                if len(l2) > 90:      # v6: a sentence of description -> only the clauses that state a price
                    parts = [c for c in re.split(r"(?<=[.!?;])\s+|\s+[-–|/]{1,2}\s+", l2) if PRICE_LINE_RX.search(c)]
                    l2 = (" / ".join(parts) if parts else l2)[:160].strip()
                out.append(l2)
            return " / ".join(out)[:200]
    return None


def _clean_name(n: str) -> str:
    n = re.sub(r"^(?:&|and)\s+", "", n.strip(" ,;&*"), flags=re.I).strip(" ,;&*:")
    return re.sub(r"\s+", " ", n)


def _is_name(n: str) -> bool:
    return bool(n) and len(n) <= 40 and not re.search(r"\d", n) and bool(NAME_RX.match(n)) and \
        not PLACEHOLDER_RX.match(n) and not INSTR_RX.fullmatch(n) and n[0] not in "“\"'" and \
        not n.rstrip("”\"'").endswith((".", "!", "?"))


def _lineup_entry(part: str):
    part = part.strip(" ,;")
    m = LINEUP_RX.match(part)
    if m and INSTR_RX.search(m.group("inst")):
        n = _clean_name(m.group("name"))
        return (n, m.group("inst").strip(" ,;")) if _is_name(n) or PLACEHOLDER_RX.match(n) else None
    m = PAREN_RX.match(part)
    if m and (INSTR_RX.search(m.group("inst")) or len(m.group("inst")) <= 4):
        n = _clean_name(m.group("name"))
        return (n, m.group("inst").strip()) if _is_name(n) or PLACEHOLDER_RX.match(n) else None
    return None


HANDLE_NAME = r"[A-Z0-9][\w'&.!-]*(?:\s+(?:[A-Z0-9][\w'&.!-]*|of|the|and|&|de|la|y))*"


LABEL_RX = re.compile(r"^\W*(?P<lab>hosts?|hosted by|starring|featuring|featured|(?:live\s+)?performances?\s+by|shows?(?:\s+by)?|"
                      r"music\s+by|sounds?\s+by|beats\s+by|(?:midnight\s+)?djs?|line-?\s?up)(?:\s*[:\-–—]\s*|(?<=by)\s+|(?<=starring)\s+|(?<=featuring)\s+)(?P<rest>.*)$", re.I)
LABEL_ROLE = [(re.compile(r"^host", re.I), "host"), (re.compile(r"music|sound|beats|dj", re.I), "support")]


def label_lineup(lines: list[str]) -> list[dict]:
    """v14 (config lineup_labels; 3 Dollar Bill): a lineup under labels: 'Hosts: A, B', 'FEATURING:' then one name a
    line, 'Music by: @dj', 'Shows by: …'. Hosts get the host flag; music / sounds / beats / DJs are support; the acts
    under starring / featuring / performances / shows are headliners. Handles keep their text without the '@'."""
    out, lab = [], None

    def add(chunk: str, lab: str):
        for n in re.split(r"\s*(?:,|&|\+|•|\||/|\band\b)\s*", chunk):
            n = n.strip(" .!-–—*")
            if "@" in chunk and not n.startswith("@") and n[:1].islower():
                continue                     # a list of handles: lowercase words after it are prose ('come early')
            if n.startswith("@"):            # a handle: the handle alone ('@thequeerghoul at midnight!')
                n = re.match(r"@([\w.]*\w)", n).group(1) if re.match(r"@[\w.]*\w", n) else ""
            n = re.sub(r"\s+(?:with|and|&|\+)(?:\s+live)?$", "", n, flags=re.I)   # 'nickyonyc with live
            n = re.sub(r"\s*\(@[\w.]+\)$", "", n)
            n = re.sub(r"[^\w.)!]+$", "", n).strip()
            if not n or len(n) > 40 or len(n.split()) > 5 or re.search(r"[.?!]\s|\b(?:tba|more|special guests?)\b", n, re.I):
                continue
            role = next((r for rx, r in LABEL_ROLE if rx.search(lab)), "headliner")
            if n.lower() not in [x["name"].lower() for x in out]:
                out.append({"name": n, "role": "headliner" if role == "host" else role, "instrument": None,
                            "name_basis": "labeled_lineup", **({"host": True} if role == "host" else {})})

    split = []
    for ln in lines:      # 'xyz 🎶 sounds by @a, @b & @c 🎤 hosted by @d': each label starts its own line
        split += [x for x in re.split(r"(?<=\S)\s*(?=\b(?:sounds?|music|beats|hosted|performances?|shows?)\s+by\b)", ln, flags=re.I) if x.strip()]
    for ln in split:
        ln = ln.strip()
        m = LABEL_RX.match(ln)
        if m:
            lab = m.group("lab")
            rest = m.group("rest")
            # 'Hosted by @a with live performances by B, C': each label keeps its own names
            pieces = re.split(r"\s+(?:with|and|\+)\s+(?=(?:live\s+)?(?:performances?|music|sounds?|beats|shows?)\s+by\b)", rest, flags=re.I)
            if rest:
                add(pieces[0], lab)
            for pc in pieces[1:]:
                m2 = LABEL_RX.match(pc)
                if m2:
                    lab = m2.group("lab")
                    add(m2.group("rest"), lab)
            continue
        stop = re.search(r"[.?!]\s|\d{1,2}\s*[ap]m|\$\d|:|\btickets?\b|\.com\b|\b3 dollar bill\b|\bon sale\b|"
                         r"\b(?:mon|tues?|wednes|thurs?|fri|satur|sun)(?:day)?\b|\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+\d",
                         ln, re.I)
        if lab and ln and len(ln) <= 60 and not stop:
            add(ln, lab)                  # names one a line under a label
        else:
            lab = None
    return out


LOOSE_WORDS = rf"(?:{INSTR}|slide|lead|electric|acoustic|upright|double|hammond|backing|musical|pianist|guitarist|bassist|drummer|vocalist|band ?leader|leader|\s|&|,|and|/|\||\.)+"


def comma_lineup(lines: list[str]) -> list[dict]:
    """Config lineup_comma (Bar LunAtico): lines of a name and nothing but instruments after any separator — 'Hermon
    Mehari, trumpet', 'Xiomara Laugart-Vocals', 'Brian Richburg Jr. - drums', '“Moist” Paula Henderson ~ baritone sax'.
    At least 3 such lines counting placeholders ('TBD, saxophone'), which are left out. Else []."""
    got = []
    for ln in lines:
        ln = re.sub(r"\s+", " ", ln).strip(" *•")
        for m in re.finditer(r"\s*(?:[~–—:,(]|-)\s*", ln):          # the first separator with only instruments after it
            n, inst = ln[:m.start()].strip(), ln[m.end():].strip(" )")
            if inst and INSTR_RX.search(inst) and re.fullmatch(LOOSE_WORDS, inst, re.I):
                if PLACEHOLDER_RX.match(n) or (2 <= len(n) <= 45 and 1 < len(n.split()) <= 5 and not re.search(r"\d|[?!$]", n)
                                               and all(w[0].isupper() or w[0] in "“”„‘’\"'" or w in ("de", "da", "del", "van", "von", "la", "le", "dos", "y") for w in n.split())):
                    got.append((n, inst))
                break
        fm = re.match(r"^(?:&\s*)?feat(?:uring|\.)?\s+[^:|]{2,40}:\s*([^|]+(?:\|[^|]+)+)$", ln, re.I)     # '& feat. The Gentle Reminders: A | B'
        if fm and got:
            got += [(_clean_name(x), None) for x in fm.group(1).split("|") if _is_name(_clean_name(x))]
    out = []
    for n, i in got:
        if not PLACEHOLDER_RX.match(n) and n.lower() not in [x["name"].lower() for x in out]:
            out.append({"name": n, "instrument": i})
    return out if len(got) >= 3 else []


def find_shows(lines: list[str]) -> tuple[list[str], str | None]:
    """Config sets_words (Bar LunAtico): 'TWO SHOWS' / 'TWO SEPARATE PERFORMANCES' and its times on the same or the
    next line. A doors line ('7PM & 10PM DOORS') is never read as set times."""
    L = [x.strip(" *") for x in lines if x.strip(" *")]
    for i, ln in enumerate(L):
        if re.search(r"\btwo\s+(?:separate\s+)?(?:shows?|performances?|sets?)\b", ln, re.I):
            for t in (ln, L[i + 1] if i + 1 < len(L) else ""):
                if re.search(r"\bdoors?\b", t, re.I):
                    t = re.split(r"[(,;]\s*(?=[^(,;]*\bdoors?\b)", t, flags=re.I)[0]
                    if re.search(r"\bdoors?\b", t, re.I):
                        continue
                got = find_sets([t], need_word=False)
                if got[0]:
                    return got
    own = [m.group(1) for m in (re.search(r"\b(\d{1,2}(?::\d\d)?\s*pm)\s+show\b", x, re.I) for x in L) if m]      # '8PM SHOW (7PM DOORS)'
    ts = sorted({t for x in own for t in times_in(x)})
    return (ts, " & ".join(own)) if len(ts) == 2 else ([], None)


def handle_lineup(lines: list[str]) -> list[dict]:
    """v12 (config lineup_handles): a lineup written as lines of 'Band Name @handle' (Starr Bar). Each name is
    Title Case and directly followed by its @handle; a line may hold several. At least 3 names, else []."""
    out = []
    for ln in lines:
        ln = re.sub(r"^[^\w@]*:\s*", "", ln.strip())          # '🎶🎤: Blair Mountain @…'
        if not re.match(HANDLE_NAME + r"\s+@[\w.]+", ln):
            continue
        for m in re.finditer(r"(?:^|(?<=\s))(" + HANDLE_NAME + r")\s+@[\w.]+", ln):
            n = re.sub(r"^(?:With|Featuring|Feat\.?|Plus|And)\s+(?=\w)", "", m.group(1).strip())     # 'With DORIS @…' (Wonderville)
            if n and not re.search(r"\b(?:by|photos?|flyer|poster)\s*:?\s*$", ln[:m.start(1)], re.I) and n.lower() not in [x["name"].lower() for x in out]:
                out.append({"name": n, "instrument": None})
    return out if len(out) >= 3 else []


PROFILE_RX = re.compile(r"(?:https?://)?(?:www\.)?(?:instagram\.com|open\.spotify\.com/artist|[\w-]+\.bandcamp\.com|soundcloud\.com)/?\S*", re.I)


def link_lineup(lines: list[str], title: str = "") -> list[dict]:
    """Config lineup_links (Wonderville): acts named next to their own profile link, 'Name - instagram.com/x' or a name
    line followed by the link; else names one a line under 'Lineup', each followed by its blurb; else a 'Label: A, B, C'
    title whose acts each open a body line ('A: what they play'). At least 2 names, else []."""
    L, out = [re.sub(r"[\s\xa0]+", " ", x).strip() for x in lines], []
    L = [x for x in L if x]
    short = lambda n: 2 <= len(n) <= 40 and len(n.split()) <= 6 and not re.search(r"[:?!]|\.$|https?|@|/", n)  # noqa: E731

    def add(n):
        if n.lower() not in [x["name"].lower() for x in out]:
            out.append({"name": n, "instrument": None})
    for i, ln in enumerate(L):
        m = re.match(r"^(.{2,40}?)\s+[–—-]\s+(\S+)$", ln)
        if m and PROFILE_RX.fullmatch(m.group(2)) and short(m.group(1)):
            add(m.group(1))
        elif i + 1 < len(L) and PROFILE_RX.fullmatch(L[i + 1]) and short(ln) and not PROFILE_RX.search(ln):
            add(ln)
    if len(out) < 2:
        out.clear()
        k = next((i for i, x in enumerate(L) if re.fullmatch(r"line-?\s?up:?", x, re.I)), None)
        for i in range(k + 1 if k is not None else len(L), len(L) - 1):
            if re.match(r"the details|tickets|when:", L[i], re.I):
                break
            if short(L[i]) and len(L[i + 1]) > 60:
                add(L[i])
    if len(out) < 2:
        out.clear()
        parts = [x.strip() for x in title.partition(": ")[2].split(",")]
        if len(parts) >= 2 and all(any(b.lower().startswith(x.lower() + ":") for b in L) for x in parts):
            for x in parts:
                add(x)
    return [{**x, "role": "headliner" if i == 0 else "support", "name_basis": "lineup"} for i, x in enumerate(out)] if len(out) >= 2 else []


def parse_lineup(lines: list[str]) -> list[dict]:
    """Structured lineups only: 'Name -instrument' / 'Name ~ Instrument' lines, '(instrument)' entries, group
    headers ('SAXOPHONE', 'Vocalists:') followed by name-only lines, and 'Header: a, b, c' lists. Placeholders
    ('special guest', 'tba') are skipped. Returns [] when nothing is structured."""
    out, header = [], None
    for ln in lines:
        ln = ln.strip().strip("*").strip()
        if not ln or len(ln) > 400:
            header = None
            continue
        if re.search(r"\b(sets?|tickets?|info|doors?|cover|donation|minimum|reservations?|\$)\b|https?://", ln, re.I) \
                and not LINEUP_RX.match(ln):
            header = None
            continue
        hm = re.match(r"^([^:]{2,48}):\s*(.*)$", ln)
        if hm and _is_name(_clean_name(hm.group(1))) and INSTR_RX.search(hm.group(2)) and \
                not GROUP_HEADER_RX.match(hm.group(1).strip()) and not INSTR_RX.search(hm.group(1)):
            out.append({"name": _clean_name(hm.group(1)), "instrument": hm.group(2).strip()})   # 'Name: trumpet, synth'
            continue
        hm = re.match(r"^([A-Za-z][A-Za-z /&.]{1,30}):\s*(.*)$", ln)
        if hm:
            head, rest = hm.group(1).strip(), hm.group(2).strip()
            if GROUP_HEADER_RX.match(head) or INSTR_RX.search(head):
                header = head
                if rest:
                    for part in re.split(r",\s*|\s+&\s+|\s+and\s+", rest):
                        e = _lineup_entry(part)
                        if e:
                            if not PLACEHOLDER_RX.match(e[0]):
                                out.append({"name": e[0], "instrument": e[1]})
                            continue
                        n = _clean_name(part)
                        if _is_name(n):
                            out.append({"name": n, "instrument": None if GROUP_HEADER_RX.match(head) and
                                        not INSTR_RX.search(head) else head})
                continue
        # several 'Name -inst' entries on one line, comma separated
        parts = re.split(rf",\s*(?={NAME_TOKEN}(?:\s+{NAME_TOKEN}){{0,3}}\s*(?:[~–—]|\s-|-\s|\())", ln)
        ents = [_lineup_entry(p) for p in parts]
        if ents and all(ents):
            out += [{"name": n, "instrument": i} for n, i in ents if not PLACEHOLDER_RX.match(n)]
            continue
        # header line on its own (SAXOPHONE, RHYTHM SECTION, Vocalists:)
        if (ln.isupper() and len(ln.split()) <= 3 and not re.search(r"\d", ln)) and \
                (GROUP_HEADER_RX.match(ln.rstrip(":")) or INSTR_RX.search(ln)):
            header = ln.rstrip(":").strip()
            continue
        n = _clean_name(ln)
        if header and _is_name(n):
            out.append({"name": n, "instrument": None if GROUP_HEADER_RX.match(header) and
                        not INSTR_RX.search(header) else header})
            continue
        header = None
    seen, res = set(), []
    for p in out:
        if p["name"].lower() not in seen:
            seen.add(p["name"].lower())
            res.append(p)
    return res


def ticket_links(html: str, page_url: str) -> list[tuple[str, str, str]]:
    """-> [(label, url, platform)] purchase links (not livestream / sponsorship / donation)."""
    if not html:
        return []
    soup = BeautifulSoup(html, "lxml")
    out = []
    for a in soup.select("a[href]"):
        u = urljoin(page_url, a["href"])
        h = urlsplit(u).netloc.lower() + urlsplit(u).path.lower()   # v7: keys may carry a path ('partiful.com/e/')
        plat = next((v for k, v in TICKET_HOSTS.items() if k in h), None)
        lab = _txt(a)
        if not plat and urlsplit(u).netloc.lower().removeprefix("www.") != urlsplit(page_url).netloc.lower().removeprefix("www.") \
                and re.search(r"/tickets?(?:/|$|\?)", urlsplit(u).path + ("?" if urlsplit(u).query else ""), re.I):
            plat = "other"      # v11: the promoter's own ticket page ('pickupline.dance/tickets?e=…')
        if not plat or NOT_TICKET_RX.search(lab) or re.search(r"/donations?/|giftcard|/store/", u, re.I):
            continue
        if u not in [x[1] for x in out]:
            out.append((lab, u, plat))
    return out


def _link_times(lab: str, u: str) -> list[str]:
    """Times in a ticket link's label, else in its URL slug ('…-8pm-early-show')."""
    if re.search(r"\d", lab or ""):
        t = times_in(_norm_set_text(lab))
        if t:
            return t
    slug = urlsplit(u).path.rsplit("/", 1)[-1]
    m = re.findall(r"(?<!\d)(\d{1,2})(?:-(\d\d))?(am|pm)\b", slug, re.I)
    return times_in(" ".join(f"{h}:{mm or '00'}{ap}" for h, mm, ap in m)) if m else []


MONTHS3 = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]


def match_ticket(links, night: date, hhmm: str | None, n_nights: int, n_slots: int, title: str = ""):
    if not links:
        return None, None
    cands = []
    for lab, u, plat in links:
        lt = _link_times(lab, u)
        wd = WD_RX.search(lab)
        wdi = WEEKDAYS.get(wd.group(1).lower()[:3]) if wd else None
        cands.append((lt, wdi, u, plat))
    # v9 (round 2): Dice-style slugs carry the date ('…-18th-dec-…'): a link dated another night is not this
    # event's (site-wide 'TICKETS' buttons left from an old show); one link dated this night wins
    def _slug_day(u):
        m = re.search(r"-(\d{1,2})(?:st|nd|rd|th)-(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*-", u, re.I)
        return (int(m.group(1)), MONTHS3.index(m.group(2).lower()[:3]) + 1) if m else None
    dated = [(c, _slug_day(c[2])) for c in cands]
    if any(d for _, d in dated):
        same = [c for c, d in dated if d == (night.day, night.month)]
        cands = [c for c, d in dated if d is None or d == (night.day, night.month)]
        if len(same) == 1 and n_slots == 1:
            return same[0][2], same[0][3]
        if len(same) > 1 and n_slots == 1 and title:
            # several links dated this night (two rooms): the one whose slug carries a title word the others lack
            words = {w for w in re.findall(r"[a-z0-9]{4,}", title.lower())} - {"tickets", "york", "with", "presents"}
            def _sc(u):
                return len(words & set(re.findall(r"[a-z0-9]{4,}", urlsplit(u).path.lower())))
            sc = sorted(((_sc(c[2]), c) for c in same), key=lambda x: -x[0])
            if sc[0][0] > sc[1][0]:
                return sc[0][1][2], sc[0][1][3]
        if not cands:
            return None, None
    exact = [c for c in cands if hhmm in c[0] and (c[1] is None and n_nights == 1 or c[1] == night.weekday())]
    if exact:
        return exact[0][2], exact[0][3]
    timeless = [c for c in cands if not c[0] and c[1] is None]
    if len(cands) == 1 and timeless:
        return timeless[0][2], timeless[0][3]
    if n_slots == 1 and n_nights == 1 and len(cands) == 1:
        return cands[0][2], cands[0][3]
    return None, None


def _to_time(s: str) -> str | None:
    t = times_in(s)
    return t[0] if t else None


# ------------------------------------------------------------------ assemble --------
def expand(ev: dict, cfg: dict, fetched_at: str | None) -> list[dict]:
    """A base event (list + optional detail) -> raw items, one per night and set."""
    if not ev.get("dates"):
        return []
    d0 = date.fromisoformat(ev["dates"][0][:10])
    d1 = date.fromisoformat(ev["dates"][-1][:10]) if ev.get("multiday") else d0
    last_t = _to_time(ev["times"][-1]) if ev.get("times") else None
    if (d1 - d0).days > 14 or d1 < d0 or ((d1 - d0).days == 1 and last_t and int(last_t[:2]) <= 8):
        d1 = d0          # ends after midnight: one night, not a run
    if d1 > d0 and cfg.get("one_night_under_hours") and ev.get("times"):
        # v18, opt-in: a listing whose end is less than N hours after its start is one night even when the end
        # time is mistyped ('10:30 PM – 2:00 PM' next day, The Wolfhound 2026-12-21)
        t0, t1 = _to_time(ev["times"][0]), last_t
        if t0 and t1:
            span = (d1 - d0).days * 24 + int(t1[:2]) - int(t0[:2])
            if span < float(cfg["one_night_under_hours"]):
                d1 = d0
    nights = [d0 + timedelta(days=i) for i in range((d1 - d0).days + 1)]
    ex_lines = html_lines(ev.get("excerpt_html"))
    body_lines = html_lines(ev.get("body_html"))
    src = {"title": [ev.get("title") or ""], "excerpt": ex_lines, "body": body_lines}
    sets, sets_raw = [], None
    for f in cfg.get("sets_from") or []:
        sets, sets_raw = find_sets(src.get(f, []), need_word=(f != "title"))
        if sets:
            break
    if not sets and cfg.get("sets_words"):
        sets, sets_raw = find_shows(body_lines or ex_lines)
    set_doors = []
    if cfg.get("sets_words"):
        L = body_lines or ex_lines
        if any(re.search(r"\b(?:tickets|shows?)\b[^.]*\bsold\s+out\b", x, re.I) and re.search(r"SOLD\s+OUT", x) for x in L):
            ev = {**ev, "status_text": ev.get("status_text") or "sold out"}
        set_doors = [t for x in L for m in re.finditer(r"\b(\d{1,2}(?::\d\d)?\s*pm)\s+doors\b", x, re.I) for t in times_in(m.group(1))]
        set_doors = set_doors if len(set_doors) == len(sets) > 1 and all(d < s for d, s in zip(set_doors, sets)) else []
    start = _to_time(ev["times"][0]) if ev.get("times") else None
    end = _to_time(ev["times"][-1]) if len(ev.get("times") or []) > 1 else None
    perfs = []
    for f in cfg.get("lineup_from") or []:
        perfs = parse_lineup(src.get(f, []))
        if perfs:
            break
    if not perfs and cfg.get("lineup_handles"):
        perfs = handle_lineup(body_lines or ex_lines)
    if cfg.get("lineup_comma"):
        loose = comma_lineup(body_lines or ex_lines)
        perfs = loose if len(loose) > len(perfs) else perfs
    labeled = False
    if not perfs and cfg.get("lineup_labels"):
        perfs = label_lineup(body_lines or ex_lines)
        labeled = bool(perfs)
    if not perfs and cfg.get("lineup_links"):
        perfs = link_lineup(body_lines or ex_lines, ev.get("title") or "") or (
            handle_lineup(body_lines or ex_lines) if cfg.get("lineup_handles_last") else [])
        labeled = bool(perfs)
    from ..extract import name_in
    # v5: the title's lead (before '|', ':', 'ft.', 'feat', 'with') names the headliner; names after ft./feat./with
    # are guests (support); names after '|' or ':' are the band ('Elé Howell Quintet ft. X | A | B')
    title = ev.get("title") or ""
    parts = re.split(r"\s+\|\s*|:\s+|\s+(?:ft\.?|feat\.?|featuring|with|w/)\s+", title, maxsplit=1, flags=re.I)
    lead = parts[0]
    guest_part = (re.search(r"\s(?:ft\.?|feat\.?|featuring|with|w/)\s+(.*?)(?:\s+\||$)", title, re.I) or [None, ""])[1]
    for p in ([] if labeled else perfs):
        p["role"] = "headliner" if name_in(p["name"], lead) else \
            "support" if guest_part and name_in(p["name"], guest_part) else "band"
    if perfs and not labeled and not any(p["role"] == "headliner" for p in perfs):
        perfs = [{**p, "role": "unknown"} for p in perfs]
    ptxt = None
    for f in cfg.get("price_from") or []:
        ptxt = price_line(src.get(f, []))
        if ptxt:
            break
    ptxt = ptxt or cfg.get("price_default")
    links = ticket_links(ev.get("body_html") or "", ev.get("url") or "") + \
        ticket_links(ev.get("excerpt_html") or "", ev.get("url") or "")
    links = [x for i, x in enumerate(links) if x[1] not in [y[1] for y in links[:i]]]   # v10: page + excerpt repeat links
    if not sets and len(links) >= 2:
        # v4 (round 2): separately ticketed shows ('…-8pm-early-show', '…-10pm-late-show'): one slot per ticket link
        lt = sorted({t for lab, u, _ in links for t in _link_times(lab, u)})
        if len(lt) >= 2 and all(int(x[:2]) >= 12 for x in lt):
            sets, sets_raw = lt, " / ".join(lab or u for lab, u, _ in links)
    # v6 (round 2): doors and the music start the event text states ('DOORS 8PM // MUSIC 9PM', '7:30PM Doors',
    # '8PM start'), used when the page lists one time and no sets; config times_from_text: true
    doors_t = None
    txt = " ".join(ex_lines + body_lines)
    dm = re.search(r"\bdoors?\s*(?:open\s*)?(?:at\s*|@\s*|:\s*)?(\d{1,2}(?::\d\d)?\s*[ap]\.?m\.?)|"
                   r"(\d{1,2}(?::\d\d)?\s*[ap]\.?m\.?)\s*doors\b", txt, re.I)
    if not cfg.get("times_from_text"):
        dm = None
    if not dm and cfg.get("times_from_text"):
        # v15: '3pm: Doors Open/Pre-Show' (the time before the word)
        tm = re.search(r"\b(\d{1,2}(?::\d\d)?\s*[ap]\.?m\.?)\s*[:\-–—]?\s*doors?\b", txt, re.I)
        if tm:
            dm = re.match(r"(.*)", tm.group(1))
        # v9: 'Doors at 6!' (bare hour after 'doors at/@'): evening pm
        bm = re.search(r"\bdoors?\s*(?:open\s*)?(?:at|@)\s*(\d{1,2}(?::\d\d)?)(?![\d:]|\s*[ap]\.?m)", txt, re.I)
        if bm and 1 <= int(bm.group(1).split(":")[0]) <= 11:
            dm = re.match(r"(.*)", bm.group(1) + "pm")
    if dm and not sets:
        doors_t = times_in(dm.group(1) or dm.group(2))[:1]
        doors_t = doors_t[0] if doors_t else None
    # v12: 'MUSIC 8PM' wins over '8PM music'; and the time after 'Doors' is never the start ('Doors 7PM Music 8PM')
    mm = re.search(r"\b(?:music|show|showtime|bands?|start)s?(?:\s+starts?)?\s*(?:at\s*|@\s*|:\s*)?(\d{1,2}(?::\d\d)?\s*[ap]\.?m\.?)", txt, re.I) or \
        next((m for m in re.finditer(r"(\d{1,2}(?::\d\d)?\s*[ap]\.?m\.?)\s*(?:start|show|music)\b", txt, re.I)
              if not (doors_t and (times_in(m.group(1)) or [None])[0] == doors_t)), None)
    if not mm and cfg.get("times_from_text"):
        # v11: 'Show starts at 7!' (bare hour): evening pm
        bm = re.search(r"\b(?:show|music|bands?)\s+starts?\s+(?:at|@)\s*(\d{1,2}(?::\d\d)?)(?![\d:]|\s*[ap]\.?m)", txt, re.I)
        if bm and 1 <= int(bm.group(1).split(":")[0]) <= 11:
            mm = re.match(r"(.*)", bm.group(1) + "pm")
    if mm and not sets and cfg.get("times_from_text"):
        mt = times_in(mm.group(1) or mm.group(2))[:1]
        if mt and mt[0] != start:
            start = mt[0]
    if doors_t and start and doors_t > start:
        doors_t = None        # doors after the listed start: the page contradicts itself; keep its schedule (doors = start is kept)
    slots = sets or [start]
    eid = urlsplit(ev.get("url") or "").path.rstrip("/").rsplit("/", 1)[-1] or None
    items = []
    for night in nights:
        for i, t in enumerate(slots):
            tk, plat = match_ticket(links, night, t, len(nights), len(slots), ev.get("title") or "")
            cal = (night + timedelta(days=1)) if t and int(t[:2]) < 6 else night
            single = len(nights) == 1 and len(slots) == 1
            sfx = (f"@{night.isoformat()}" if len(nights) > 1 else "") + (f"#set{i + 1}" if len(slots) > 1 else "")
            items.append({
                "title": ev.get("title"), "date": night.isoformat(),
                "start": f"{cal.isoformat()}T{t}:00" if t else None,
                "doors": f"{cal.isoformat()}T{doors_t}:00" if doors_t and single else
                f"{cal.isoformat()}T{set_doors[i]}:00" if set_doors else None,
                "end": (f"{d1.isoformat()}T{end}:00" if end and single and int(end[:2]) >= 6 else None),
                "time_text": sets_raw or (" – ".join(ev.get("times") or []) or None),
                "date_raw": " – ".join(ev.get("dates") or []) or ev.get("date_text"),
                "event_url": ev.get("url"), "source_event_id": (eid + sfx) if eid else None,
                "ticket_url": tk, "ticket_platform": plat,
                "price_text": ptxt, "performers": [dict(p) for p in perfs], "billing_rule": False,
                "performers_text": "; ".join(f"{p['name']} / {p['instrument']}" if p.get("instrument") else p["name"]
                                             for p in perfs) or None,
                "status_text": ev.get("status_text"), "source_url": ev.get("source_url"),
                "fetched_at": ev.get("fetched_at") or fetched_at,
                "description": "\n".join(body_lines or ex_lines) or None,
                "html_for_links": str(ev.get("body_html") or ev.get("excerpt_html") or "") or None,
                "extras": {k: v for k, v in {"categories": ev.get("categories"), "sets": len(slots) if len(slots) > 1
                                             else None, "set": i + 1 if len(slots) > 1 else None,
                                             "nights": len(nights) if len(nights) > 1 else None,
                                             "listed_times": ev.get("times") or None}.items() if v},
            })
    return items


def _in_window(dates: list[str]) -> bool:
    if not dates:
        return True
    d0 = date.fromisoformat(dates[0][:10])
    d1 = date.fromisoformat(dates[-1][:10])
    return d1 >= WINDOW_START - timedelta(days=1) and d0 <= WINDOW_END + timedelta(days=1)


def _summary_date(s: str | None) -> date | None:
    try:
        return datetime.strptime((s or "").strip(), "%B %d, %Y").date()
    except ValueError:
        return None


def collect(ctx, cfg: dict) -> list[dict]:
    evs = []
    for url in cfg.get("list_urls") or []:
        page_url, n = url, 0
        while page_url and n <= int(cfg.get("max_pages", 0)):
            p = ctx.get(page_url)
            if not p.ok:
                break
            got = parse_list(p.body, p.url)
            if cfg.get("exclude_address"):      # v17, opt-in: listings the page places at another venue
                got = [g for g in got if not re.search(cfg["exclude_address"], g.get("address") or "", re.I)]
            for g in got:
                g["fetched_at"] = p.fetched_at
            evs += got
            nxt = BeautifulSoup(p.body, "lxml").select_one(".eventlist-pagination a[href*='offset'], "
                                                           "a.eventlist-pagination-older[href]")
            page_url = urljoin(p.url, nxt["href"]) if nxt else None
            n += 1
            if got and not any(_in_window(g["dates"]) or not g["past"] for g in got):
                break
    for url in cfg.get("summary_urls") or []:
        p = ctx.get(url)
        if not p.ok:
            continue
        for s in parse_summary(p.body, p.url):
            d = _summary_date(s.get("date_text"))
            if d and not (WINDOW_START - timedelta(days=1) <= d <= WINDOW_END + timedelta(days=1)):
                continue
            evs.append({**s, "dates": [], "times": [], "need_detail": True, "fetched_at": p.fetched_at})
    # round 2: the calendar block's month API (`/api/open/GetItemsByMonth`, disallowed by Squarespace's default
    # robots.txt; fetched with the robots_disallowed flag since 2026-12-10). One request per month gives every item of
    # the collection with its URL and start; event pages then give the body as for summary items.
    cid = cfg.get("month_api_collection")
    if cid:
        from ..adapters import months_in_window
        base_url = cfg.get("month_api_base") or "/".join((cfg.get("summary_urls") or cfg.get("list_urls"))[0]
                                                         .split("/")[:3])
        for y, mo in months_in_window():
            j, p = ctx.get_json(f"{base_url}/api/open/GetItemsByMonth", params={"month": f"{mo:02d}-{y}",
                                                                              "collectionId": cid})
            for it in j if isinstance(j, list) else []:
                st = (it.get("structuredContent") or {}).get("startDate") or it.get("startDate")
                if not st or not it.get("fullUrl"):
                    continue
                d, hhmm = parse_start(st)
                evs.append({"url": urljoin(base_url + "/", it["fullUrl"]), "title": it.get("title"),
                            "dates": [d.isoformat()], "times": [], "need_detail": True, "fetched_at": p.fetched_at,
                            "robots_disallowed": bool(p.robots_disallowed), "api_start": hhmm, "from_api": True})
    if cid:
        api_urls = {e["url"] for e in evs if e.get("from_api")}
        evs = [e for e in evs if not (e.get("need_detail") and not e.get("dates") and e.get("url") in api_urls)]
    # one base event per (url, first date); a list page may repeat items
    seen, base = set(), []
    for e in evs:
        k = (e.get("url"), (e.get("dates") or [e.get("date_text")])[0])
        if k in seen:
            continue
        seen.add(k)
        base.append(e)
    items = []
    for e in base:
        if e.get("dates") and not _in_window(e["dates"]):
            continue
        want = cfg.get("detail")
        if want == "missing_lineup":     # event page only when the list excerpt has no structured lineup
            want = not parse_lineup(html_lines(e.get("excerpt_html")))
        if (want or e.get("need_detail")) and e.get("url"):
            q = ctx.get(e["url"], max_age_h=12)
            if q.ok:
                d = parse_event_page(q.body, q.url)
                e = {**e, "body_html": d["body_html"], "fetched_at": q.fetched_at,
                     "title": e.get("title") or d["title"],
                     "categories": e.get("categories") or d.get("categories")}
                if d["dates"]:
                    e.update(dates=d["dates"], times=d["times"] or e.get("times"),
                             multiday=d["multiday"] or e.get("multiday"))
                if e.get("need_detail"):
                    e["title"] = d["title"] or e.get("title")
        if not e.get("dates"):
            sd = _summary_date(e.get("date_text"))
            if not sd:
                continue
            e["dates"] = [sd.isoformat()]
        if not _in_window(e["dates"]):
            continue
        got = expand(e, cfg, e.get("fetched_at"))
        if e.get("robots_disallowed"):
            for g in got:
                g["robots_disallowed"] = True
        items += got
    return items
