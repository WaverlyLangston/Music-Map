"""Shared extraction core: intermediate event dicts (from any tier) -> contract observations.

Adapters return *raw items*: plain dicts with any of
  title, start (ISO datetime, aware or naive-local), date (ISO date or text), time_text, doors_text, end,
  event_url, ticket_url, source_event_id, price_text | price_min/price_max/price_advance/price_door/free,
  performers [{name, role?, links?, bio?}] (in listed order), performers_text, description, status_text,
  age_text, room, source_url, url_role, extras
`build()` normalises them per docs/venuesites/data-contract.md.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from dateutil import parser as dp

from ..events import price as PR
from ..events.schema import excerpt, text_hash, clean_text
from .. import window
from .settings import NIGHT_CUTOFF_HOUR, TZ, WINDOW_END, WINDOW_START

CONTRACT_VERSION = 1.2
NY = ZoneInfo(TZ)
OBS_COLS = ["obs_id", "run_id", "fetched_at", "venue_id", "room", "source_url", "url_role", "tier", "adapter",
            "adapter_version", "config_version", "source_event_id", "event_url", "ticket_url", "ticket_platform",
            "date", "start_local", "doors_local", "end_local", "date_raw", "time_raw",
            "price_min", "price_max", "price_advance", "price_door", "free", "currency", "price_raw",
            "performers", "performers_raw", "title", "title_raw", "event_name", "event_type", "event_type_raw",
            "purchase_minimum", "purchase_minimum_parsed", "description_len", "description_hash", "description_excerpt",
            "performer_text_n", "age_restriction", "age_raw", "status", "status_raw", "in_window", "extras",
            "contract_version"]

TIME_RX = re.compile(r"(\d{1,2})(?::(\d{2}))?\s*([ap])\.?\s*m\.?\b|\b(\d{1,2}):(\d{2})\b|\b(noon|midnight)\b", re.I)
# schema.org's EventRescheduled marks the entry for the new date, which is the date we store: the show is on as listed.
# (Irving Plaza, Jan 15 2027.) The words "postponed" and "rescheduled" typed by a venue still mean postponed.
STATUS_MAP = [("eventrescheduled", "scheduled"), ("cancel", "cancelled"), ("postpon", "postponed"), ("sold out", "sold_out"), ("soldout", "sold_out"),
              ("rescheduled", "postponed"), ("moved", "moved"), ("eventscheduled", "scheduled")]
AGE_RX = re.compile(r"(?<![$\d.])\b(all ages|\d{1,2}\s?\+|(?:16|18|21) (?:and|&) (?:over|up))", re.I)


# --- contract v1.2: event type, purchase minimum, clean event name ----------------------------------------------
# event_type evidence comes only from the site's own words (title, series label, description), first match wins.
EVENT_TYPES = [
    ("jam_session", re.compile(r"\bjam\s*sessions?\b|\bopen\s+jams?\b|\bjam\s+night\b|\bjams?\s+(?:hosted|led)\b|"
                               r"\bw/\s*jam\b|^\s*jam\b|\bmusic\s+jam\b|\bjam\s*$", re.I)),
    ("album_release", re.compile(r"\b(?:album|record|ep|lp|cd|single|vinyl)\s+release\b|\b(?<!video )(?<!merch )(?<!book )release\s+(?:show|party|"
                                 r"concert|celebration)\b", re.I)),
    ("happy_hour", re.compile(r"\bhappy\s*hour\b", re.I)),
    ("holiday_show", re.compile(r"\b(?:christmas|xmas|hanukk?ah|chanukah|kwanzaa|holiday|new\s+year'?s(?:\s+eve)?|nye|"
                                r"solstice|festivus|yule(?:tide)?|holigay|holidaze|mistletoe|santa|xmas)\b", re.I)),
    ("residency", re.compile(r"\bresidency\b|\bin\s+residence\b|\bevery\s+(?:mon|tue|wed|thu|fri|sat|sun)[a-z]*\b|"
                             r"\bweekly\b", re.I)),
]
MIN_RX = re.compile(r"(?:\$\s?\d+(?:\.\d\d)?\s+(?:drink(?:\s*(?:and|&|or|/)\s*)+food|food(?:\s*(?:and|&|or|/)\s*)+drink)\s+minimum|(?:\$\s?\d+(?:\.\d\d)?|one|two|three|1|2|3)\s*(?:-|\s)?\s*(?:drink|item|beverage|food(?:\s*(?:/|&|and|or)"
                    r"\s*drink)?|food\s*or\s*beverage)s?\s*(?:/\s*\w+\s*)?minimum(?:\s+per\s+(?:person|set|guest))?|"
                    r"(?:drink|food|food\s*(?:/|&|and|or)\s*(?:drink|beverage)|bar|table)\s*minimum\s*(?:of\s*)?"
                    r"(?:\$\s?\d+(?:\.\d\d)?|one|two|1|2)?(?:\s*(?:drinks?|items?))?(?:\s+per\s+(?:person|set|guest))?|"
                    r"(?<![\w$])(?:\$\s?\d+(?:\.\d\d)?)\s*minimum(?:\s+per\s+(?:person|set|guest))?|"
                    r"\$\s?\d+(?:\.\d\d)?\s*(?:pp|per\s+person)\s+minimum(?:\s+(?:order|spend|purchase))?|"
                    r"minimum\s+(?:order|spend|purchase)\s+of\s+\$\s?\d+(?:\.\d\d)?(?:\s+spend)?(?:\s+per\s+(?:person|guest))?|"
                    r"\$\s?\d+(?:\.\d\d)?\s+(?:drink(?:\s*(?:and|&|or|/)\s*)+food|food(?:\s*(?:and|&|or|/)\s*)+drink)\s+minimum)", re.I)
WORDNUM = {"one": 1, "two": 2, "three": 3, "1": 1, "2": 2, "3": 3}


DESC_TYPES = ("jam_session", "album_release")     # the only types read from a description (titles carry the rest)


def event_type_of(*texts, explicit: str | None = None, description: str | None = None) -> tuple[str | None, str | None]:
    """-> (event_type, the site's words that show it). Only the site's own text counts; no guessing from names.
    Titles / series labels are read for every type; a description only for jam sessions and releases."""
    if explicit:
        return explicit, None
    for t, kinds in [*((t, None) for t in texts), (description, DESC_TYPES)]:
        if not isinstance(t, str) or not t:
            continue
        for k, rx in EVENT_TYPES:
            if kinds and k not in kinds:
                continue
            m = rx.search(t)
            if m:
                return k, m.group(0)
    return None, None


def purchase_minimum_of(*texts) -> tuple[str | None, dict | None]:
    """'one drink minimum, tips encouraged' -> ('one drink minimum', {'kind': 'drink', 'count': 1})."""
    for t in texts:
        if not isinstance(t, str) or not t:
            continue
        m = MIN_RX.search(t)
        if not m:
            continue
        raw = re.sub(r"\s+", " ", m.group(0)).strip()
        low = raw.lower()
        kind = ("food_drink" if re.search(r"food|item", low) and re.search(r"drink|beverage", low) else
                "food" if "food" in low else "drink" if re.search(r"drink|beverage|bar", low) else
                "table" if "table" in low else "purchase")
        parsed = {"kind": kind}
        a = re.search(r"\$\s?(\d+(?:\.\d\d)?)", low)
        if a:
            parsed["amount"] = float(a.group(1))
        else:
            n = re.search(r"\b(one|two|three|1|2|3)\b", low)
            if n:
                parsed["count"] = WORDNUM[n.group(1)]
        per = re.search(r"per\s+(person|set|guest)", low)
        if per:
            parsed["per"] = per.group(1)
        return raw, parsed if len(parsed) > 1 or kind != "purchase" else None
    return None, None


DAY_PREFIX = re.compile(
    r"^\s*(?:(?:mon|tue|wed|thu|fri|sat|sun)[a-z]*\.?,?\s*)?(?:(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*"
    r"\.?\s*\d{1,2}(?:st|nd|rd|th)?,?\s*)?(?:\d{1,2}/\d{1,2}(?:/\d{2,4})?\s*)?"
    r"(?:(?:@|at)\s*)?(?:\d{1,2}(?::\d{2})?\s*(?:[ap]\.?m\.?)?\s*(?:&|and|\+|,|/|-)\s*)*\d{1,2}(?::\d{2})?\s*(?:[ap]\.?m\.?)?\s*"
    r"(?:sets?\s*)?[-–—:|]\s+", re.I)


def clean_event_name(title: str | None) -> str | None:
    """Strip a leading day/date/set-time prefix ('SAT 8 & 9:30 - Name' -> 'Name'); the published title stays in
    title_raw. Only strips when a separator follows the times, so names that start with a number are kept."""
    if not title:
        return title
    t = clean_text(title)
    m = DAY_PREFIX.match(t)
    if m and re.search(r"\d", m.group(0)) and len(t) > m.end() + 1:
        t = t[m.end():].strip()
    return t.rstrip(" :;,") or t


def clean_name_with(title: str | None, spec: dict | None) -> str | None:
    """Generic prefix cleaning, then the venue's own `prefix` regex (config `title_performers.prefix`)."""
    t = clean_event_name(title)
    if t and spec and spec.get("prefix"):
        t2 = re.sub(spec["prefix"], "", t, count=1, flags=re.I).strip()
        t = t2 or t
    if t and spec and spec.get("strip"):
        t = re.sub(spec["strip"], "", t, flags=re.I).strip()
    return t


def title_split(title: str | None, spec: dict | None) -> list[dict]:
    """Per-venue, checker-verified patterns that list performers inside a title (the only exception to 'never split
    names from titles alone'). spec: {patterns: [regex with named groups host / headliner / support], sep: regex,
    drop: regex removed from each name}. First matching pattern wins; none -> no performers."""
    if not title or not spec:
        return []
    pats = spec.get("patterns") or ([spec["pattern"]] if spec.get("pattern") else [])
    m = next((m for m in (re.search(p, title, re.I) for p in pats) if m), None)
    if not m:
        return []
    sep = spec.get("sep", r"\s*(?:,|&|\band\b|\+)\s*")
    if spec.get("slash_wins") and "/" in title:      # 'A / Thank You, B / C + The D': only the slashes separate acts
        sep = r"\s*/\s*"
    out = []
    for role in ("host", "headliner", "support"):
        g = m.groupdict().get(role)
        if not g:
            continue
        if spec.get("drop"):
            g = re.sub(spec["drop"], " ", g, flags=re.I)
        for n in re.split(sep, g):
            n = re.sub(r"\s+", " ", n).strip(" -–—:;,.\"'*")
            if n and not re.fullmatch(r"(?:tba|tbd|special guests?|guests?|more)", n, re.I):
                out.append({"name": n, "role": "headliner" if role == "host" else role,
                            **({"host": True} if role == "host" else {}), "name_basis": "title_pattern"})
    return out


def name_in(name: str | None, text: str | None) -> bool:
    """Lineup name appears in a title, allowing a middle name or a short form ('Elé Salif Howell' ~ 'Elé Howell',
    'Will Shore' ~ 'William Shore', 'Richard' ~ 'Richie'): exact substring, or the last name as a word plus a first name that matches a word
    of the text or is a prefix of one (>= 3 letters)."""
    if not name or not text:
        return False
    n, t = name.lower().strip(), text.lower()
    if n in t:
        return True
    toks = re.findall(r"[\w'’.-]+", n)
    words = re.findall(r"[\w'’.-]+", t)
    if len(toks) < 2 or toks[-1] not in words:
        return False
    f = toks[0]
    # the last name must match exactly; the first name may be a short form sharing its first three letters
    return any(w == f or (len(f) >= 3 and len(w) >= 3 and w[:3] == f[:3]) for w in words)


GUEST_RX = re.compile(r"\b(?:with|w/|feat(?:uring|\.)?|ft\.?|special guests?|plus)(?=\W|$)", re.I)


def lead_roles(perfs: list[dict], title: str | None) -> list[dict]:
    """Roles of a printed lineup from the title's structure (2026-12-16): players named before 'with' / 'featuring' /
    'special guest' lead, all of them when several do ('A / B / C'); everyone else is band. When nobody is named there,
    the first player listed leads if the title names them anywhere; otherwise no role is claimed."""
    t = title or ""
    heads = [i for i, p in enumerate(perfs) if name_in(p["name"], GUEST_RX.split(t)[0])]
    if not heads and perfs and (name_in(perfs[0]["name"], t) or perfs[0]["name"].split()[-1].lower() in t.lower()):
        heads = [0]
    return [{**p, "role": ("headliner" if i in heads else "band") if heads else "unknown"} for i, p in enumerate(perfs)]


CLOSED_RX = re.compile(r"^\W*(?:closed|venue closed)\b", re.I)


def _h(*p) -> str:
    return hashlib.sha1("|".join(str(x) for x in p).encode()).hexdigest()[:20]


def times_in(text: str | None) -> list[str]:
    """'8:30 & 10:30 PM' -> ['20:30', '22:30']; a bare 'h:mm' borrows a following am/pm marker."""
    if not text:
        return []
    out = []
    t = text.lower().replace("–", "-")
    marks = [m for m in TIME_RX.finditer(t)]
    trailing = re.findall(r"([ap])\.?\s*m\b", t)
    last_ampm = trailing[-1] if trailing else None
    for m in marks:
        if m.group(6):
            out.append("12:00" if m.group(6) == "noon" else "00:00")
            continue
        if m.group(1):
            h, mi, ap = int(m.group(1)), int(m.group(2) or 0), m.group(3)
        else:
            h, mi, ap = int(m.group(4)), int(m.group(5)), None
            if h > 12:
                out.append(f"{h:02d}:{mi:02d}")
                continue
            ap = last_ampm or ("p" if 1 <= h <= 11 else None)   # venue sets: '8:30, 10:30' are evening
        if h > 12 or mi > 59:
            continue
        if ap == "p" and h != 12:
            h += 12
        if ap == "a" and h == 12:
            h = 0
        out.append(f"{h:02d}:{mi:02d}")
    return list(dict.fromkeys(out))


def night_of(d: date, hhmm: str | None) -> date:
    """A start before 06:00 belongs to the previous night."""
    if hhmm and int(hhmm[:2]) < NIGHT_CUTOFF_HOUR:
        return d - timedelta(days=1)
    return d


def parse_start(v, default_year: int | None = None) -> tuple[date | None, str | None]:
    """ISO datetime (aware -> converted to New York; naive -> taken as local) or date text -> (date, 'HH:MM'|None)."""
    if v is None or v == "":
        return None, None
    if isinstance(v, (int, float)):
        d = datetime.fromtimestamp(v / 1000 if v > 1e12 else v, tz=ZoneInfo("UTC")).astimezone(NY)
        return d.date(), d.strftime("%H:%M")
    s = str(v).strip()
    has_time = bool(re.search(r"\d{1,2}:\d{2}|T\d{2}|\d\s*[ap]\.?m", s, re.I))
    try:
        d = dp.parse(s, default=datetime(default_year or WINDOW_START.year, 1, 1), fuzzy=True)
        if default_year is None and dp.parse(s, default=datetime(WINDOW_START.year - 4, 1, 1), fuzzy=True).year != d.year:
            # no year printed: the window can span New Year, so take the year that fits it (window.year_for)
            wd = re.search(r"\b(mon|tue|wed|thu|fri|sat|sun)[a-z]*\b", s, re.I)
            d = d.replace(year=window.year_for(d.month, d.day, wd.group(1) if wd else None))
    except (ValueError, OverflowError):
        return None, None
    if d.tzinfo is not None:
        d = d.astimezone(NY)
    if not has_time:
        return d.date(), None
    hhmm = d.strftime("%H:%M")
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}T00:00(:00)?(\.0+)?(Z|[+-]00:?00)?", s):   # date-only in disguise
        return d.date(), None
    return d.date(), hhmm


def norm_status(*texts) -> tuple[str, str | None]:
    raw = " ".join(t for t in texts if isinstance(t, str) and t).strip() or None
    low = (raw or "").lower().replace("https://schema.org/", "").replace("http://schema.org/", "")
    for k, v in STATUS_MAP:
        if k in low:
            return v, raw
    return "scheduled", raw


def norm_price(item: dict) -> dict:
    out = {"price_min": item.get("price_min"), "price_max": item.get("price_max"),
           "price_advance": item.get("price_advance"), "price_door": item.get("price_door"),
           "free": item.get("free"), "currency": item.get("currency") or None, "price_raw": item.get("price_text")}
    txt = item.get("price_text")
    if txt and out["price_min"] is None:
        # round 2: URLs (dates inside Eventbrite subdomains) and purchase minimums are not prices
        clean = re.sub(r"https?://\S+|\b[\w.-]+\.(?:com|org|net|nyc)\b\S*", " ", txt)
        clean = MIN_RX.sub(" ", clean)
        clean = re.sub(r"\bfree[- ](?:jazz|form|improv\w*|style|range|spirit\w*|wifi|parking|food|drinks?|snacks?|pizza|popcorn|games?|of|roses?|gifts?|swag|merch|shots?|giveaways?|raffle|flowers?|candy|treats?|coffee|tea|beer|wine)\b",
                       " ", clean, flags=re.I)                     # 'free jazz trio' is a genre, not a price
        clean = re.sub(r"\b(?:kids|children|toddlers|babies|infants|under\s*\d+s?)\b[^.$]{0,25}\bfree\b", " ", clean,
                       flags=re.I)                                 # 'Kids under 1 are free': not the event's price
        clean = re.sub(r"(?:(?:grand\s+)?prizes?|winnings?|cash prize|pot)\b[^.$]{0,30}\$\s?\d[\d,]*(?:\.\d\d)?|"
                       r"\$\s?\d[\d,]*(?:\.\d\d)?\s*(?:grand\s+)?(?:prize|cash prize|in prizes)", " ", clean,
                       flags=re.I)                                 # '$3,000 grand prize': not a price
        clean = re.sub(r"\bwinners?\b[^.]{0,80}", " ", clean, flags=re.I)   # 'winners get … free entry & $50': a prize
        p = PR.parse(clean) if re.search(r"\d|free|cover|donation", clean, re.I) else None
        if (len(txt) > 60 or re.search(r"\bprizes?\b", txt, re.I)) and (not p or (p.get("min") is None and p.get("max") is None and not p.get("free"))):
            out["price_raw"] = None   # a sentence with no price in it is not a price (batch 1 checker)
        if p:
            out["price_min"], out["price_max"] = p.get("min"), p.get("max")
            out["free"] = out["free"] if out["free"] is not None else (True if p.get("free") else None)
            if p.get("adv") is not None:
                out["price_advance"] = p["adv"]
            if p.get("door") is not None:
                out["price_door"] = p["door"]
    if out["price_min"] is not None and out["price_max"] is None:
        out["price_max"] = out["price_min"]
    if out["price_min"] is not None and out["currency"] is None:
        out["currency"] = "USD"
    if out["price_min"] == 0 and out["price_max"] == 0 and out["free"] is None:
        out["free"] = True
    return out


def norm_performers(item: dict) -> list[dict]:
    ps = []
    for i, p in enumerate(item.get("performers") or []):
        if isinstance(p, str):
            p = {"name": p}
        n = clean_text(p.get("name"))
        if not n:
            continue
        ps.append({"name": n, "role": p.get("role") or "unknown", "order": i,
                   **({"instrument": p["instrument"]} if p.get("instrument") else {}),
                 **({"host": True} if p.get("host") else {}),
                 **({"group": True} if p.get("group") else {}),
                 **({"name_basis": p["name_basis"]} if p.get("name_basis") else {}),
                   "links": {k: v for k, v in (p.get("links") or {}).items() if v} or None})
    # stated roles win; otherwise first = headliner, rest support, last of >=3 opener (event pipeline billing rule)
    if ps and all(p["role"] == "unknown" for p in ps) and item.get("billing_rule", True):
        ps[0]["role"] = "headliner"
        for p in ps[1:]:
            p["role"] = "support"
        if len(ps) >= 3:
            ps[-1]["role"] = "opener"
    return ps


def build(items: list[dict], *, venue_id: str, run_id: str, fetched_at: str, tier: int, adapter: str,
          adapter_version: int, config_version: int, url_role: str, rooms: dict | None = None,
          time_rule: str = "first", title_performers: dict | None = None) -> tuple[list[dict], list[dict]]:
    """-> (public observations, private text rows). `rooms`: room name -> venue_id for umbrella sites."""
    obs, priv = [], []
    for it in items:
        d, hhmm = parse_start(it.get("start")) if it.get("start") else (None, None)
        date_raw = it.get("date_raw") or (str(it.get("start")) if it.get("start") else it.get("date"))
        if d is None and it.get("date"):
            d, hhmm2 = parse_start(it.get("date"))
            hhmm = hhmm or hhmm2
        tt = it.get("time_text")
        times = times_in(tt) if tt else []
        if hhmm is None and times:
            hhmm = times[0] if time_rule == "first" else None
        if d is None:
            continue
        night = night_of(d, hhmm)
        doors = (times_in(it.get("doors_text")) or [None])[0] if it.get("doors_text") else None
        if it.get("doors"):
            _, doors = parse_start(it["doors"])
        end = None
        if it.get("end"):
            _, end = parse_start(it["end"])
        desc = clean_text(it.get("description"))
        if title_performers and not it.get("event_name"):
            it = {**it, "event_name": clean_name_with(it.get("title"), title_performers)}
        if CLOSED_RX.search(it.get("title") or ""):
            continue                  # 'CLOSED FOR THE HOLIDAY' is a non-event (round 2)
        if not it.get("performers") and title_performers:
            tp = title_split(it.get("event_name") or it.get("title"), title_performers)
            if tp:
                it = {**it, "performers": tp, "billing_rule": False}
        elif title_performers and not any((p or {}).get("role") == "headliner" for p in it["performers"]
                                          if isinstance(p, dict)):
            # a lineup that names no headliner: the title's bill (checker-verified pattern) gives the roles.
            # Sidemen lineups (players with instruments, e.g. a FEATURING line without the leader) become the band;
            # act lineups (a platform's artist list) keep their entries and links, taking the title's role by name,
            # and acts the title names that the list lacks are added (round 2, batch 1 checker)
            tp = title_split(it.get("event_name") or it.get("title"), title_performers)
            heads = [h for h in tp if h["role"] == "headliner"]
            if heads:
                lp = [p for p in it["performers"] if isinstance(p, dict)]
                sidemen = not any(p.get("act_list") for p in lp)   # a platform's artist list marks its entries
                if sidemen:
                    names = {h["name"].lower() for h in heads}
                    rest = [{**p, "role": "band"} for p in lp if p.get("name", "").lower() not in names]
                    out = heads + rest
                else:
                    out, used = [], set()
                    for t in tp:
                        m = next((p for p in lp if id(p) not in used and (name_in(t["name"], p.get("name"))
                                                                          or name_in(p.get("name"), t["name"]))), None)
                        if m is not None:
                            used.add(id(m))
                            out.append({**m, "role": t["role"]})
                        else:
                            out.append(t)
                    out += [{**p, "role": "support"} for p in lp if id(p) not in used]
                it = {**it, "performers": out, "billing_rule": False}
        perfs = norm_performers(it)
        title_raw = clean_text(it.get("title_raw") or it.get("title"))
        ev_name = clean_text(it.get("event_name")) or clean_event_name(title_raw)
        etype, etype_raw = event_type_of(ev_name, (it.get("extras") or {}).get("series"), it.get("type_text"),
                                         explicit=it.get("event_type"), description=desc)
        pmin, pmin_p = (it.get("purchase_minimum"), it.get("purchase_minimum_parsed"))
        if not pmin:
            ex_txt = " | ".join(str(v) for v in (it.get("extras") or {}).values() if isinstance(v, str))
            pmin, pmin_p = purchase_minimum_of(it.get("minimum_text"), it.get("price_text"), ex_txt, desc)
        elif pmin_p is None:
            pmin_p = purchase_minimum_of(pmin)[1]
        status, status_raw = norm_status(it.get("status_text"), it.get("title") if re.search(
            r"\b(cancel+ed|postponed|sold out)\b", it.get("title") or "", re.I) else None)
        age_raw = it.get("age_text")
        m = AGE_RX.search(age_raw or "") or AGE_RX.search(re.sub(r"\b(?:of|for|to)\s+all\s+ages\b", " ", desc or "", flags=re.I))
        room = it.get("room")
        vid = (rooms or {}).get(room, venue_id) if room else venue_id
        # reservation links (Resy, OpenTable, Tock, SevenRooms) are not ticket links: kept in extras (contract v1.1)
        tk = it.get("ticket_url")
        if tk and re.search(r"(?:^|\.|//)(?:resy\.com|opentable\.com|exploretock\.com|tock\.com|sevenrooms\.com)",
                            tk, re.I):
            it = {**it, "ticket_url": None, "ticket_platform": None,
                  "extras": {**(it.get("extras") or {}), "reservation_url": tk}}
        key = it.get("source_event_id") or it.get("event_url") or it.get("title")
        oid = _h(vid, it.get("source_url"), key, night, hhmm)
        o = dict(obs_id=oid, run_id=run_id, fetched_at=it.get("fetched_at") or fetched_at, venue_id=vid, room=room,
                 source_url=it.get("source_url"), url_role=it.get("url_role") or url_role, tier=tier, adapter=adapter,
                 adapter_version=adapter_version, config_version=config_version,
                 source_event_id=str(it["source_event_id"]) if it.get("source_event_id") is not None else None,
                 event_url=it.get("event_url"), ticket_url=it.get("ticket_url"),
                 ticket_platform=it.get("ticket_platform"), date=night.isoformat(), start_local=hhmm,
                 doors_local=doors, end_local=end, date_raw=date_raw, time_raw=tt,
                 **norm_price(it), performers=json.dumps(perfs, ensure_ascii=False) if perfs else None,
                 performers_raw=it.get("performers_text"), title=ev_name, title_raw=title_raw, event_name=ev_name,
                 event_type=etype, event_type_raw=etype_raw, purchase_minimum=pmin,
                 purchase_minimum_parsed=json.dumps(pmin_p) if pmin_p else None,
                 description_len=len(desc) if desc else None, description_hash=text_hash(desc),
                 description_excerpt=excerpt(desc), performer_text_n=sum(1 for p in it.get("performers") or []
                                                                           if isinstance(p, dict) and p.get("bio")),
                 age_restriction=(m.group(1).lower().replace(" and over", "+").replace(" & over", "+")
                                  .replace(" and up", "+").replace(" ", "") if m else None),
                 age_raw=age_raw, status=status, status_raw=status_raw,
                 in_window=WINDOW_START <= night <= WINDOW_END,
                 extras=json.dumps(it.get("extras"), ensure_ascii=False, default=str) if it.get("extras") else None,
                 contract_version=CONTRACT_VERSION)
        obs.append(o)
        bios = [{"name": p.get("name"), "bio": clean_text(p.get("bio"))} for p in it.get("performers") or []
                if isinstance(p, dict) and p.get("bio")]
        if desc or bios:
            priv.append({"obs_id": oid, "venue_id": vid, "description": desc,
                         "performer_bios": json.dumps(bios, ensure_ascii=False) if bios else None})
    # one obs per id (a page listing a show twice keeps the first)
    seen, out = set(), []
    for o in obs:
        if o["obs_id"] not in seen:
            seen.add(o["obs_id"])
            out.append(o)
    return out, priv
