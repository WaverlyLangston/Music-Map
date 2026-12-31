"""Folk Music Society of NY newsletter PDF -> event rows (draft, coverage-collectors 2026-12-31, NOT VETTED).

Two parts of the monthly newsletter are read, NYC only:
  * "LIVE EVENTS - NEW YORK CITY - <MONTH>": dated listings ("5 Sa Charlie King and Tret Fure: Peoples Voice Cafe").
  * "LIVE EVENTS - NY CITY - REPEATING": standing sessions under day headers, some with an ordinal
    ("(1st & 3rd)", "(last Wed)"). These are expanded to dates in the window, but only from the newest issue, and
    every row says it comes from a standing list that the venue itself did not confirm (extras.recurrence_basis).
Long Island, upstate, New Jersey, Connecticut and virtual listings are skipped. Multi-day festivals ("++26-31") are
skipped. A blank beats a wrong value: venue names are taken only where the line names one; the address where the
line gives a street number; times only where a clock time is printed.

SEASONAL holds sessions known to stop for part of the year that the newsletter still lists (research 2026-12-31):
those dates are dropped, with the reason in the stats.
"""
from __future__ import annotations

import re
from datetime import date, timedelta

DOW = {"mo": 0, "tu": 1, "we": 2, "th": 3, "fr": 4, "sa": 5, "su": 6}
DAY_HEADER = re.compile(r"^(Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)days\s*[:;]\s*(.*)$")
DAY_IDX = {"Mon": 0, "Tues": 1, "Wednes": 2, "Thurs": 3, "Fri": 4, "Satur": 5, "Sun": 6}
MONTHS = {m: i for i, m in enumerate(["JANUARY", "FEBRUARY", "MARCH", "APRIL", "MAY", "JUNE", "JULY", "AUGUST",
                                       "SEPTEMBER", "OCTOBER", "NOVEMBER", "DECEMBER"], 1)}
DASH = re.compile(r"[\u2010\u2011\u2012\u2013\u2014\u00ad\u2212]")
ORD_RX = re.compile(r"^\((?P<o>(?:\d(?:st|nd|rd|th)|first|second|third|fourth|last)[^)]*)\)\s*:?\s*", re.I)
ORD_WORDS = {"1st": 1, "first": 1, "2nd": 2, "second": 2, "3rd": 3, "third": 3, "4th": 4, "fourth": 4, "5th": 5,
             "last": -1}
STREET_START = re.compile(r"^(?:St\.?|Street|Ave\.?|Av\.?|Avenue|Pl\.?|Place|Blvd|Rd\.?|Road)\b[,.]?", re.I)
PLACE_END = re.compile(r"(?:Bklyn|Brooklyn|Manhattan|Mnhttn|Queens|Astoria|Bronx|Woodside|Staten Is(?:land|\.)?)\W*$", re.I)
CONT_END = re.compile(r"(?:[,;:&/(-]|\b(?:of|at|the|a|an|and|in|on|to|by|for|with|bet\.?|betw\.?|between)|\d)\s*$", re.I)
TIME_ANY = re.compile(r"\b\d{1,2}(?::\d\d)?\s*(?:[ap]\.?m\.?|[ap])\b", re.I)
ADDR_ALT = re.compile(r"\b(\d{1,5}\s+(?:Ave(?:nue)?\.?\s+[A-D]|Bowery|Broadway)\b)", re.I)
ADDR_RX = re.compile(r"\b(\d{1,5}(?:-\d{1,3})?\s+(?:[NSEW]\.?\s+|West\s+|East\s+)?(?:\d{1,3}(?:st|nd|rd|th)?|[A-Z][a-z]+)"
                     r"(?:\s+[A-Z][a-z]+)?\s+(?:St|Street|Ave|Av|Avenue|Pl|Place|Blvd|Rd|Road|Terrace)\b\.?"
                     r"(?:\s+[A-Z]\b)?)", re.I)
BOROUGH_HINT = [(re.compile(r"\b(?:bklyn|brooklyn|bay ridge|williamsburg|gowanus|red hook)\b", re.I), "Brooklyn"),
                (re.compile(r"\b(?:queens|astoria|woodside|long island city|lic|bayside|sunnyside)\b", re.I), "Queens"),
                (re.compile(r"\b(?:staten is(?:land|\.)?)\b", re.I), "Staten Island"),
                (re.compile(r"\b(?:bronx)\b", re.I), "Bronx"),
                (re.compile(r"\b(?:manhattan|mnhttn|nyc)\b", re.I), "Manhattan")]
# Places the newsletter names elsewhere in the same issue (its details pages and location list), for listings that
# point there ("see p. 3"). key: regex on the listing text -> venue fields.
PLACES = [
    (re.compile(r"seaport", re.I), {"name": "South Street Seaport Museum", "street": "213 Water St", "borough": "Manhattan"}),
    (re.compile(r"park slope brooklyn song", re.I), {"name": "Brooklyn Society for Ethical Culture", "street": "269 4th Ave", "borough": "Brooklyn"}),
    (re.compile(r"staten island\.?\s+shanty", re.I), {"name": "Noble Maritime Collection, Snug Harbor Cultural Center", "street": "1000 Richmond Terrace", "borough": "Staten Island"}),
    (re.compile(r"st\.? george library song", re.I), {"name": "St. George Library Center", "street": "5 Central Ave", "borough": "Staten Island"}),
    (re.compile(r"\bwassail\b", re.I), {"name": "Church of St. Paul & St. Andrew", "street": "263 W 86th St", "borough": "Manhattan"}),
    (re.compile(r"sunnyside singers", re.I), {"name": "Woodside Cafe", "street": "60-06 Woodside Ave", "borough": "Queens"}),
    (re.compile(r"peoples'? voice cafe", re.I), {"name": "Peoples' Voice Cafe at Judson Memorial Church", "street": "239 Thompson St", "borough": "Manhattan"}),
    (re.compile(r"cowgirl sea.?horse", re.I), {"name": "Cowgirl Sea-Horse", "street": "259 Front St", "borough": "Manhattan"}),
    (re.compile(r"new york irish center|\bnyic\b", re.I), {"name": "New York Irish Center", "street": "10-40 Jackson Ave", "borough": "Queens"}),
    (re.compile(r"voices in the heights", re.I), {"name": "First Unitarian Congregational Society", "street": "119 Pierrepont St", "borough": "Brooklyn"}),
]
SEASONAL = [(re.compile(r"gowanus dredgers", re.I), (4, 10),
             "Gowanus Dredgers sessions run April to October (gowanusdredgers.org; Brooklyn CB6 calendar)")]


def _norm(t: str) -> str:
    t = DASH.sub("-", t or "")
    t = t.replace("\ufb00", "ff").replace("\ufb01", "fi").replace("\ufb02", "fl").replace("\ufb03", "ffi").replace("\ufb04", "ffl")
    return t


def times_of(text: str) -> tuple[str | None, str | None, str | None]:
    """'7-10pm' -> ('19:00', '22:00', '7-10pm'); '9p-12a' -> ('21:00', '00:00'); '6:30p' -> ('18:30', None)."""
    t = _norm(text)
    m = re.search(r"\b(\d{1,2})(?::(\d\d))?\s*([ap])?\.?m?\.?\s*-\s*(\d{1,2})(?::(\d\d))?\s*\+?\s*-?\s*([ap])\.?m?\b", t, re.I)
    if m:
        h1, m1, a1, h2, m2, a2 = m.groups()
        a2 = a2.lower()
        if not a1:
            a1 = a2
            if a2 == "p" and int(h1) % 12 > int(h2) % 12 and int(h2) != 12:
                a1 = "a"           # '11-1pm' would be am-pm; rare, keep the rule simple
        e = (int(h2) % 12 + (12 if a2 == "p" else 0)) % 24
        s = int(h1) % 12 + (12 if a1.lower() == "p" else 0)
        if a1.lower() == "p" and int(h1) == 12:
            s = 12
        return f"{s:02d}:{m1 or '00'}", f"{e:02d}:{m2 or '00'}", m.group(0)
    m = re.search(r"\b(\d{1,2})(?::(\d\d))?\s*([ap])\.?m?\b", t, re.I)
    if m:
        h = int(m.group(1)) % 12 + (12 if m.group(3).lower() == "p" else 0)
        return f"{h:02d}:{m.group(2) or '00'}", None, m.group(0)
    return None, None, None


def borough_of(text: str) -> str | None:
    for rx, b in BOROUGH_HINT:
        if rx.search(text or ""):
            return b
    return None


def place_of(text: str) -> dict:
    for rx, v in PLACES:
        if rx.search(text):
            return {**v, "basis": "newsletter details/location pages"}
    return {}


def split_listing(text: str) -> tuple[str, dict]:
    """One listing's text -> (title, venue dict). Venue name only where the line names one."""
    t = re.sub(r"\s+", " ", _norm(text)).strip()
    t = re.sub(r"\bsee (?:p\.|page)\s*\d+\b", "", t, flags=re.I)
    t = re.sub(r"(\d)-\s+(\d)", r"\1-\2", t)          # '214- 33 40th Ave' (a line break in the PDF)
    venue: dict = {}
    m = ADDR_RX.search(t) or ADDR_ALT.search(t)
    if m:
        venue["street"] = m.group(1).strip(" ,.")
    title, rest = t, ""
    colon = re.search(r"(?<!https)(?<!http):(?!\d)", t)
    first_sep = re.search(r"[;,]", t)
    if colon and (not first_sep or colon.start() < first_sep.start()):
        title, rest = t[: colon.start()], t[colon.end():]
    else:
        parts = re.split(r"\s*[;,]\s*", t)
        title, rest = parts[0], ", ".join(parts[1:])
    am = re.search(r"\s+at\s+(?:the\s+)?([A-Z0-9][^,;]+)$", title)
    if am and not TIME_ANY.match(am.group(1)):
        title, rest = title[: am.start()], am.group(0).strip()[3:] + (", " + rest if rest else "")
    title = re.sub(r"\s+at\s+\d{1,2}(?::\d\d)?\s*[ap]\.?m\.?\b.*$", "", title, flags=re.I)
    segs = [s.strip(" .") for s in re.split(r"\s*[;,]\s*", rest) if s.strip(" .")]
    for s in segs:
        if re.match(r"^(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\.?\s*\d", s) or re.search(r"\b(?:\d(?:st|nd|rd|th)|first|third|fourth|last)\s+(?:sun|mon|tue|wed|thu|fri|sat)", s, re.I):
            continue
        if TIME_ANY.search(s) or re.match(r"^\d", s) or re.search(r"www\.|https?:|@|\.(?:com|org|net)\b|\d{3}-\d{3}-\d{4}", s, re.I):
            continue
        if re.match(r"^(?:led by|hosted by|host|info|tix|free|hybrid|bet\.?|between|just north)\b", s, re.I):
            continue
        if PLACE_END.fullmatch(s) or borough_of(s) == s:
            continue
        if re.match(r"^(?:the\s+)?[A-Z0-9'’]", s) and len(s) <= 60:
            venue["name"] = re.sub(r"\s*\([^)]*\)\s*$", "", s).strip()
            break
    if venue.get("street"):
        title = title.replace(venue["street"], " ")
        if venue.get("name"):
            venue["name"] = re.sub(r"\s+", " ", venue["name"].replace(venue["street"], " ")).strip(" ,")
    title = re.sub(r"\b\d{1,2}(?::\d\d)?\s*[ap]?\.?m?\.?\s*-\s*\d{1,2}(?::\d\d)?\s*\+?\s*-?\s*[ap]\.?m?\b\.?", " ", title, flags=re.I)
    title = re.sub(r"\((?:bet|betw|between)\b[^)]*\)|\b(?:Bklyn|Mnhttn)\b\.?", " ", title, flags=re.I)
    title = re.sub(r"\s+", " ", title).strip(" ,;:-.")
    b = borough_of(t.replace(title, " ", 1) if title else t)   # the place part only, never a word in the title
    if b:
        venue["borough"] = b
    return title, venue


def _nth_weekdays(y: int, mo: int, wd: int) -> list[date]:
    d = date(y, mo, 1)
    d += timedelta(days=(wd - d.weekday()) % 7)
    out = []
    while d.month == mo:
        out.append(d)
        d += timedelta(days=7)
    return out


def expand(wd: int, ordinals: list[int] | None, a: date, b: date) -> list[date]:
    out = []
    y, mo = a.year, a.month
    while date(y, mo, 1) <= b:
        days = _nth_weekdays(y, mo, wd)
        pick = days if not ordinals else [days[o - 1] if o > 0 else days[-1] for o in ordinals if (o - 1) < len(days)]
        out += [d for d in pick if a <= d <= b]
        mo += 1
        if mo == 13:
            y, mo = y + 1, 1
    return sorted(set(out))


def ordinals_of(o: str) -> list[int]:
    return sorted({ORD_WORDS[w.lower()] for w in re.findall(r"\d(?:st|nd|rd|th)|first|second|third|fourth|last", o, re.I)
                   if w.lower() in ORD_WORDS})


def repeating_items(text: str) -> list[dict]:
    """The 'LIVE EVENTS - NY CITY - REPEATING' block -> [{weekday, ordinals, text}]."""
    t = _norm(text)
    i = re.search(r"LIVE EVENTS\s*-\s*NY CITY\s*-\s*REPEATING", t)
    if not i:
        return []
    j = re.search(r"LIVE\s*-\s*LONG ISLAND\s*-\s*REPEATING|LIVE EVENTS\s*-\s*NY STATE", t[i.end():])
    block = t[i.end(): i.end() + j.start()] if j else t[i.end():]
    items, cur, wd = [], None, None
    for raw in block.split("\n"):
        ln = raw.strip()
        if not ln:
            continue
        h = DAY_HEADER.match(ln)
        if h:
            wd = DAY_IDX[h.group(1)]
            ln = h.group(2).strip()
            if cur:
                items.append(cur)
            cur = None
            if not ln:
                continue
        if wd is None:
            continue
        o = ORD_RX.match(ln)
        prev = cur["lines"][-1] if cur else ""
        new = cur is None or bool(o)
        if not new and re.match(r"^[A-Z“\"]", ln) and not STREET_START.match(ln) and not CONT_END.search(prev):
            done = bool(TIME_ANY.search(" ".join(cur["lines"]))) or bool(PLACE_END.search(prev)) or \
                bool(re.search(r"(?:www\.|https?:|\.com|\.org|\.net|@)\S*\s*$|\d{3}-\d{3}-\d{4}\s*$", prev))
            dangling = bool(re.search(r"[,;]\s*[A-Z][\w'’]+\s*$", prev)) and not PLACE_END.search(prev)
            dangling = dangling or " ".join(cur["lines"]).count("(") > " ".join(cur["lines"]).count(")")
            name_line = bool(re.fullmatch(r"[A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2}", prev)) and len(cur["lines"]) > 1
            new = (done or name_line) and not dangling
        if new:
            if cur:
                items.append(cur)
            cur = {"weekday": wd, "ordinals": ordinals_of(o.group("o")) if o else [], "ord_text": o.group("o") if o else None,
                   "lines": [ln[o.end():] if o else ln]}
        else:
            cur["lines"].append(ln)
    if cur:
        items.append(cur)
    for it in items:
        it["text"] = re.sub(r"\s+", " ", " ".join(it["lines"])).strip()
    return items


def dated_items(text: str, issue_year: int, issue_month: int) -> list[dict]:
    """'LIVE EVENTS - NEW YORK CITY - <MONTH>' sections -> [{date, text, mark}]."""
    t = _norm(text)
    out = []
    for m in re.finditer(r"LIVE EVENTS\s*-\s*NEW YORK CITY\s*-\s*([A-Z]+)", t):
        mon = MONTHS.get(m.group(1))
        if not mon:
            continue
        y = issue_year + (1 if mon < issue_month else 0)
        nxt = re.search(r"LIVE EVENTS\s*-|VIRTUAL EVENTS|Repeating Events Listings", t[m.end():])
        block = t[m.end(): m.end() + (nxt.start() if nxt else len(t) - m.end())]
        cur = None
        for raw in block.split("\n"):
            ln = raw.strip()
            if not ln or re.fullmatch(r"-?\s*\d+\s*-?", ln) or re.match(r"(?:continued|- \d+ -)", ln, re.I):
                continue
            e = re.match(r"^(\d{1,2})\s+(Mo|Tu|We|Th|Fr|Sa|Su)([#+*]*)\s+(.*)$", ln)
            if re.match(r"^\+\+", ln) or re.match(r"^\d{1,2}\s*(?:-|&)\s*\d{1,2}\b", ln):
                if cur:
                    out.append(cur)
                cur = None          # multi-day festivals and '1 & 2' runs: skipped
                continue
            if e:
                if cur:
                    out.append(cur)
                try:
                    d = date(y, mon, int(e.group(1)))
                except ValueError:
                    cur = None
                    continue
                if d.weekday() != DOW[e.group(2).lower()]:
                    cur = {"date": d, "mark": e.group(3), "lines": [e.group(4)], "weekday_mismatch": True}
                else:
                    cur = {"date": d, "mark": e.group(3), "lines": [e.group(4)]}
            elif cur:
                cur["lines"].append(ln)
        if cur:
            out.append(cur)
    for it in out:
        it["text"] = re.sub(r"\s+", " ", " ".join(it["lines"])).strip()
    return out


MON3 = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6, "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11,
        "dec": 12}
NOT_NYC = re.compile(r"\bLITMA\b|\bLI\b|Smithtown|Long Island|Voorheesville|Zoom", re.I)


def society_items(text: str, issue_year: int, issue_month: int) -> list[dict]:
    """'Listing of Society Events and Supported Events' (the society's own page): concerts with a leading date
    ('Sat, Jan, 9 FMSNY Wassail ...') and sings with their dates spelled out ('(Dec. 6, Jan. 3, Feb. 7, etc)')."""
    t = _norm(text)
    i = t.find("Listing of Society Events")
    j = t.find("Business Meetings", i)
    if i < 0:
        return []
    lines, out = [], []
    for raw in t[i:j if j > 0 else None].split("\n")[2:]:
        ln = raw.strip()
        if not ln or ln in ("Concerts, Workshops & etc.", "Sings and Informal Jams", "Co-listed Contra Dances"):
            continue
        if lines and lines[-1].count("(") > lines[-1].count(")"):
            lines[-1] += " " + ln
        else:
            lines.append(ln)
    for ln in lines:
        if NOT_NYC.search(ln) or re.search(r"\btba\b", ln, re.I):
            continue
        ds = []
        lead = re.match(r"^(?:Mon|Tue|Tues|Wed|Thur|Thu|Fri|Sat|Sun)\w*,\s*([A-Z][a-z]{2}),?\s*(\d{1,2})\b:?\s*", ln)
        body = ln[lead.end():] if lead else ln
        if lead:
            ds.append((lead.group(1), lead.group(2)))
        for par in re.findall(r"\(([^)]*)\)", ln):
            ds += re.findall(r"\b([A-Z][a-z]{2})\.?,?\s*(\d{1,2})\b", par)
        dates = []
        for mo, dd in ds:
            m = MON3.get(mo.lower())
            if not m:
                continue
            y = issue_year + (1 if m < issue_month else 0)
            try:
                dates.append(date(y, m, int(dd)))
            except ValueError:
                pass
        if dates:
            out.append({"dates": sorted(set(dates)), "text": re.sub(r"\s+", " ", body).strip(" †")})
    return out


HOST_RX = re.compile(r"(?:\b(?i:hosted by|led by|host:|join leader)\s+)([A-Z][\w.'’-]+(?:\s+(?:van\s+|de\s+)?[A-Z][\w.'’-]+){1,2})")


def hosts_of(text: str) -> list[dict]:
    """'hosted by Allison Kelly', 'led by Don Meade', 'Host: Matthew Christian', 'Join leader Arwen van Stigt'."""
    out, seen = [], set()
    for m in HOST_RX.finditer(re.sub(r"\s+", " ", _norm(text))):
        n = m.group(1).strip(" .,;")
        if n.lower() not in seen:
            seen.add(n.lower())
            out.append({"name": n, "name_basis": "listing text (host/leader)", "role_stated": "host"})
    return out


def glance_items(text: str, issue_year: int, issue_month: int) -> list[dict]:
    """Page 1 'Events at a Glance': 'Sat, 9: text' lines under a month header; a line that starts ': text' is a
    second event on the date above it. Lines with no day number ('Sun, :') are skipped."""
    t = _norm(text)
    head = t[: t.find("Table of Contents")] if "Table of Contents" in t else t[:4000]
    out, month, last = [], None, None
    for raw in head.split("\n"):
        ln = raw.strip()
        mm = re.fullmatch(r"(January|February|March|April|May|June|July|August|September|October|November|December)", ln)
        if mm:
            month = MONTHS[mm.group(1).upper()]
            last = None
            continue
        if not month:
            continue
        dm = re.match(r"^(?:Mon|Tue|Tues|Wed|Thur|Thu|Fri|Sat|Sun)\w*,\s*(\d{1,2})\s*:\s*(.+)$", ln)
        if dm:
            y = issue_year + (1 if month < issue_month else 0)
            try:
                last = date(y, month, int(dm.group(1)))
            except ValueError:
                last = None
                continue
            out.append({"date": last, "text": dm.group(2).strip(" †")})
        elif ln.startswith(":") and last:
            out.append({"date": last, "text": ln[1:].strip(" †")})
        elif re.match(r"^(?:Mon|Tue|Tues|Wed|Thur|Thu|Fri|Sat|Sun)\w*,\s*:", ln):
            last = None
    return [it for it in out if not NOT_NYC.search(it["text"]) and not re.search(r"board of directors|meeting", it["text"], re.I)]


def pvc_items(text: str, issue_year: int, issue_month: int) -> tuple[list[dict], str | None, str | None]:
    """The Peoples' Voice Cafe ad: 'Saturday at 8PM' and 'Jan. 9: J.M. Clifford + Lydia Sylvia Martin' lines."""
    t = _norm(text)
    i = t.find("Peoples’ Voice Cafe\nat Judson")
    if i < 0:
        i = t.find("Peoples' Voice Cafe\nat Judson")
    if i < 0:
        return [], None, None
    blk = t[i: i + 1500]
    tm = re.search(r"Saturday at (\d{1,2})\s*PM", blk, re.I)
    start = f"{int(tm.group(1)) % 12 + 12:02d}:00" if tm else None
    pm = re.search(r"Suggested\s+donation:\s*\$(\d+)", blk, re.I)
    lines, out = blk.split("\n"), []
    for k, ln in enumerate(lines):
        m = re.match(r"^\s*(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\.?\s*(\d{1,2})\s*:\s*(.+)$", ln)
        if not m:
            if re.match(r"\s*Suggested", ln):
                break
            continue
        body = m.group(3).strip()
        if body.endswith("+") or body.endswith("with"):
            body += " " + lines[k + 1].strip()
        mo = MON3[m.group(1).lower()]
        y = issue_year + (1 if mo < issue_month else 0)
        out.append({"date": date(y, mo, int(m.group(2))), "text": body})
    return out, start, (f"Suggested donation ${pm.group(1)}" if pm else None)


def _vout(v: dict) -> dict:
    """city 'New York' only with a known borough: the pipeline reads a bare 'New York' as Manhattan (a guess)."""
    return {**v, "city": "New York"} if v.get("borough") else dict(v)


def _similar(a: str, b: str) -> bool:
    w = lambda x: set(re.findall(r"[a-z]{4,}", (x or "").lower()))
    A, B = w(a), w(b)
    return bool(A and B) and len(A & B) / min(len(A), len(B)) >= 0.5


def fmsny_rows(text: str, pdf_url: str, a: date, b: date, repeating: bool = True, stats: dict | None = None):
    stats = stats if stats is not None else {}
    im = re.search(r"FMS(\d{4})-(\d{2})", pdf_url)
    iy, imo = int(im.group(1)), int(im.group(2))
    issue = f"{iy}-{imo:02d}"
    seen: set = set()
    titles: dict = {}

    def _key(d, venue, title):
        return (d, (venue.get("name") or re.sub(r"\W+", "", title.lower())[:18]).lower())

    for it in society_items(text, iy, imo):
        title, venue = split_listing(it["text"])
        pl = place_of(it["text"])
        if pl:
            venue = {**venue, **{k: v for k, v in pl.items() if k != "basis"}, "place_basis": pl["basis"]}
        s, e, ttxt = times_of(it["text"])
        for dd in it["dates"]:
            if not (a <= dd <= b):
                continue
            d = dd.isoformat()
            k = _key(d, venue, title)
            if k in seen:
                continue
            seen.add(k)
            ev = {"source_event_id": f"fmsny|{issue}|soc|{d}|{title}"[:200], "source_url": pdf_url, "fetch_method": "pdf",
                  "title": title, "date": d, "start": f"{d}T{s}:00" if s else None,
                  "end": f"{d}T{e}:00" if e and s and e > s else None, "description": it["text"],
                  "category": "folk society listing",
                  "extras": {"issue": issue, "listing_text": it["text"], "time_text": ttxt,
                             "place_basis": venue.get("place_basis"), "dates_basis": "dates printed in the listing",
                             "via": "folkmusicny.org newsletter"}}
            titles.setdefault(d, []).append(title)
            yield ev, hosts_of(it["text"]), _vout({k2: v for k2, v in venue.items() if k2 != "place_basis"})
    for it in dated_items(text, iy, imo):
        if not (a <= it["date"] <= b):
            continue
        title, venue = split_listing(it["text"])
        pl = place_of(it["text"])
        if pl and not venue.get("street"):
            venue = {**venue, **{k: v for k, v in pl.items() if k != "basis"}, "place_basis": pl["basis"]}
        s, e, ttxt = times_of(it["text"])
        d = it["date"].isoformat()
        k = _key(d, venue, title)
        if k in seen:
            continue
        seen.add(k)
        ev = {"source_event_id": f"fmsny|{issue}|{d}|{title}"[:200], "source_url": pdf_url, "fetch_method": "pdf",
              "title": title, "date": d, "start": f"{d}T{s}:00" if s else None,
              "end": f"{d}T{e}:00" if e and s and e > s else None, "description": it["text"],
              "category": "folk calendar listing",
              "extras": {"issue": issue, "listing_text": it["text"], "mark": it["mark"] or None,
                         "time_text": ttxt, "weekday_mismatch": it.get("weekday_mismatch"),
                         "place_basis": venue.pop("place_basis", None), "via": "folkmusicny.org newsletter"}}
        titles.setdefault(d, []).append(title)
        yield ev, hosts_of(it["text"]), _vout(venue)
    for it in glance_items(text, iy, imo):          # page 1 items the calendar pages leave out (Five Borough Fling)
        if not (a <= it["date"] <= b):
            continue
        d = it["date"].isoformat()
        title, venue = split_listing(it["text"])
        if any(_similar(title, t2) for t2 in titles.get(d, [])):
            continue
        pl = place_of(it["text"])
        if pl and not venue.get("street"):
            venue = {**venue, **{k: v for k, v in pl.items() if k != "basis"}}
        s, e, ttxt = times_of(it["text"])
        titles.setdefault(d, []).append(title)
        ev = {"source_event_id": f"fmsny|{issue}|glance|{d}|{title}"[:200], "source_url": pdf_url, "fetch_method": "pdf",
              "title": title, "date": d, "start": f"{d}T{s}:00" if s else None,
              "end": f"{d}T{e}:00" if e and s and e > s else None, "description": it["text"],
              "category": "folk calendar listing (events at a glance)",
              "extras": {"issue": issue, "listing_text": it["text"], "time_text": ttxt, "via": "folkmusicny.org newsletter"}}
        yield ev, hosts_of(it["text"]), _vout(venue)
    pv, pv_start, pv_price = pvc_items(text, iy, imo)
    for it in pv:                                   # the Peoples' Voice Cafe ad (its own season list, p. 12)
        if not (a <= it["date"] <= b):
            continue
        d = it["date"].isoformat()
        if any(_similar(it["text"], t2) for t2 in titles.get(d, [])):
            continue
        titles.setdefault(d, []).append(it["text"])
        perfs = [{"name": n.strip(), "name_basis": "ad lineup"} for n in re.split(r"\s*\+\s*|\s+&\s+", it["text"])
                 if n.strip() and not re.search(r"celebration|circle|friends", n, re.I)]
        ev = {"source_event_id": f"fmsny|{issue}|pvc|{d}"[:200], "source_url": pdf_url, "fetch_method": "pdf",
              "title": it["text"], "date": d, "start": f"{d}T{pv_start}:00" if pv_start else None,
              "description": "Peoples' Voice Cafe ad: " + it["text"], "price_text": pv_price,
              "category": "folk concert (venue ad in the newsletter)",
              "extras": {"issue": issue, "listing_text": it["text"], "via": "folkmusicny.org newsletter (Peoples' Voice Cafe ad)"}}
        yield ev, perfs, {"name": "Peoples' Voice Cafe at Judson Memorial Church", "street": "239 Thompson St",
                          "borough": "Manhattan", "zip": "10012", "city": "New York"}
    if not repeating:
        return
    for it in repeating_items(text):
        title, venue = split_listing(it["text"])
        pl = place_of(it["text"])
        if pl and not venue.get("street"):
            venue = {**venue, **{k: v for k, v in pl.items() if k != "basis"}, "place_basis": pl["basis"]}
        s, e, ttxt = times_of(it["text"])
        season = next(((rng, why) for rx, rng, why in SEASONAL if rx.search(it["text"])), None)
        for dd in expand(it["weekday"], it["ordinals"], a, b):
            if season and not (season[0][0] <= dd.month <= season[0][1]):
                stats["seasonal_dropped"] = stats.get("seasonal_dropped", 0) + 1
                continue
            d = dd.isoformat()
            k = _key(d, venue, title)
            if k in seen:
                continue
            seen.add(k)
            ev = {"source_event_id": f"fmsny|rep|{it['weekday']}|{it['ord_text'] or 'every'}|{title}|{d}"[:200],
                  "source_url": pdf_url, "fetch_method": "pdf", "title": title, "date": d,
                  "start": f"{d}T{s}:00" if s else None, "end": f"{d}T{e}:00" if e and s and e > s else None,
                  "description": it["text"], "category": "folk session (repeating listing)",
                  "recurrence": (it["ord_text"] or "every") + " " + ["Monday", "Tuesday", "Wednesday", "Thursday",
                                                                    "Friday", "Saturday", "Sunday"][it["weekday"]],
                  "extras": {"issue": issue, "listing_text": it["text"], "time_text": ttxt,
                             "recurrence_basis": "standing list in the FMSNY newsletter; venue did not confirm this date",
                             "place_basis": venue.get("place_basis"), "via": "folkmusicny.org newsletter"}}
            v = {k: x for k, x in venue.items() if k != "place_basis"}
            yield ev, hosts_of(it["text"]), _vout(v)
