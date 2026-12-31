"""Draft event sources for multi-venue coverage leads (coverage-collectors, 2026-12-31). NOT VETTED.

Registered only when this module is imported (sidework/coverage/run_events.py); `python -m musicmap.events` and the
events workflow never load it. Each collector writes the events pipeline's own observation tables through EvCtx.add,
so the drafts can be compared with what we hold before anyone decides to bring them in.

  jazzreport   jazz.report open JSON API (one request for the window). Terms: none published; the API page says
               "Free, read-only JSON ... Please be gentle". Waverly decides before it goes live.
  keyedup      KEYED UP! (Jazz Generation) calendar: Squarespace summary list (one week ahead) + each event page.
  fmsny        Folk Music Society of NY monthly newsletter PDF: dated NYC listings + the repeating NYC sessions.
"""
from __future__ import annotations

import json
import re
from datetime import date, datetime, timedelta, timezone
from urllib.parse import parse_qs, unquote, urljoin, urlsplit
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup

from musicmap import window
from musicmap.events.registry import source
from musicmap.events.util import Blocked, EvCtx, is_blocked

from sidework.coverage.fmsny import fmsny_rows

NY = ZoneInfo("America/New_York")
DRAFTS: list[str] = ["jazzreport", "keyedup", "fmsny"]


def _window() -> tuple[date, date]:
    today = datetime.now(NY).date()
    return max(window.START, today), window.END


def night_of(start_utc: str | None) -> tuple[str | None, str | None]:
    """UTC ISO start -> (night date, local ISO start). A start before 06:00 belongs to the previous night
    (venue-site data contract; the event pipeline's night rule)."""
    if not start_utc:
        return None, None
    d = datetime.fromisoformat(start_utc.replace("Z", "+00:00")).astimezone(NY)
    night = (d - timedelta(days=1)).date() if d.hour < 6 else d.date()
    return night.isoformat(), d.strftime("%Y-%m-%dT%H:%M:%S")


def _hhmm(t: str | None) -> tuple[int, str] | None:
    m24 = re.fullmatch(r"\s*([01]?\d|2[0-3]):([0-5]\d)\s*", t or "")
    if m24:                                     # Squarespace's 24-hour time element ('21:00')
        return int(m24.group(1)), m24.group(2)
    m = re.match(r"\s*(\d{1,2})(?::(\d\d))?\s*([ap])", (t or "").replace(".", ""), re.I)
    if not m:
        return None
    return int(m.group(1)) % 12 + (12 if m.group(3).lower() == "p" else 0), m.group(2) or "00"


# ======================================================================== jazz.report ==
JR_API = "https://jazz.report/api/shows"
JR_SKIP_SOURCES = {"nycjr", "residencies"}
# nycjr: copy of the NYC Jazz Record calendar, which we read directly (not a 2nd source).
# residencies: generic nightly listings that name no act (Bemelmans, Tomi Jazz, Five Spot, Cellar Dog, Bill's Place);
# they go to the repeat-nights system (branch repeat-nights), not to this event draft (Waverly 2026-12-31).
JR_NOT_SHOW = re.compile(r"^\s*(?:closed\b|private (?:event|party)\b|no (?:music|show)\b)", re.I)
JR_LEAD = re.compile(r"^\s*(?:featuring|feat\.?|ft\.?|with)\s+", re.I)
JR_NOT_NAME = re.compile(r"^(?:sponsored\b|a program of\b|presented by\b)|keyed up", re.I)


GROUP_WORD = r"(?:Trio|Quartet|Quintet|Sextet|Septet|Octet|Nonet|Duo|Band|Big Band|Orchestra|Ensemble|Group|Project|Solo)"


def jr_leader(title: str) -> str | None:
    """'Hendrik Meurkens Quintet' -> 'Hendrik Meurkens'; 'Ms. Lisa Fischer featuring ...' -> 'Lisa Fischer'."""
    t = re.split(r"\s+(?:featuring|feat\.?|ft\.?|with|&|\+|plus)\s+|\s*[:(|]", title or "", maxsplit=1, flags=re.I)[0]
    t = re.sub(r"^(?:Ms\.|Mr\.|Dr\.)\s+", "", t.strip())
    m = re.match(rf"^((?:[A-Z][\w.'’-]*\s+){{1,3}}?[A-Z][\w.'’-]*)(?:['’]s)?\s+{GROUP_WORD}\b", t)
    return m.group(1).strip() if m else None


def jr_described_lineup(desc: str | None) -> list[str]:
    """Birdland descriptions open 'with: Scott Robinson (saxes, trumpet) Helen Sung (piano) ...'."""
    m = re.match(r"\s*with:\s*(.+)", desc or "", re.I | re.S)
    if not m:
        return []
    names = []
    for nm in re.finditer(r"([A-Z][\w.'’-]*(?:\s+[A-Z][\w.'’-]*){0,3})\s*\(([^)]{1,40})\)", m.group(1)[:600]):
        if nm.start() > 0 and not re.fullmatch(r"[\s,;&]*", m.group(1)[: nm.start()][-3:] or " ") and len(names) and \
                m.group(1)[: nm.start()].rstrip()[-1:] not in ")":
            break                       # the lineup has ended and the bio prose begins
        names.append(nm.group(1).strip())
    return names


def jr_performers(s: dict) -> list[dict]:
    out = []
    for p in s.get("lineup") or []:
        n = JR_LEAD.sub("", str(p.get("name") or "")).strip()
        if not n or JR_NOT_NAME.search(n):
            continue
        row = {"name": n, "name_basis": "lineup_field"}
        if (p.get("role") or "").lower() == "leader":
            row["role_stated"] = "headliner"
        if p.get("instrument"):
            row["external_ids"] = {"instrument": p["instrument"]}
        out.append(row)
    if not out:
        for n in jr_described_lineup(s.get("description")):
            out.append({"name": n, "name_basis": "description lineup ('with: Name (instrument)')"})
    if not out:
        for n in s.get("artists") or []:
            n = JR_LEAD.sub("", str(n or "")).strip()
            if n and not JR_NOT_NAME.search(n) and n.lower() != (s.get("title") or "").strip().lower():
                out.append({"name": n, "name_basis": "artists_field"})
    lead = jr_leader(s.get("title") or "")
    if out and lead:          # the leader named in the title comes first (django lists the drummer first for 'Richard Baratta Quintet')
        i = next((k for k, p in enumerate(out) if p["name"].lower() == lead.lower()), None)
        if i:
            out.insert(0, out.pop(i))
        if i is not None:
            out[0]["role_stated"] = "headliner"
    return out


def jr_price(s: dict) -> tuple[float | None, float | None]:
    """'$35.46–$45.76' -> (35.46, 45.76); '$20' -> (20, 20); else the API's price_min alone."""
    nums = [float(x) for x in re.findall(r"\$\s?(\d+(?:\.\d\d)?)", s.get("price") or "")]
    if nums:
        return min(nums), max(nums)
    pm = s.get("price_min")
    return (pm, pm) if isinstance(pm, (int, float)) else (None, None)


def jr_rows(shows: list[dict], skip_sources=JR_SKIP_SOURCES):
    """API shows -> (ev, performers, venue) triples, as handed to EvCtx.add."""
    for s in shows:
        src = s.get("source") or ""
        if src in skip_sources:
            continue
        if JR_NOT_SHOW.search(s.get("title") or ""):
            continue                            # 'Closed', 'Private event': a venue calendar's note, not a show
        night, start = night_of(s.get("start_at"))
        end = night_of(s.get("end_at"))[1] if s.get("end_at") else None
        v = s.get("venue") or {}
        kind = "residency_pattern" if src == "residencies" else "listing"
        ev = {"source_event_id": s.get("id"), "source_url": s.get("url") or JR_API, "fetch_method": "api",
              "title": (s.get("title") or "").strip(), "date": night, "start": start, "end": end,
              "status": s.get("status"), "description": s.get("description"),
              "ticket_url": s.get("ticket_url"), "price_text": s.get("price"),
              "price_min": jr_price(s)[0], "price_max": jr_price(s)[1], "category": "jazz listing",
              "extras": {"jr_source": src, "jr_kind": kind, "jr_short_code": s.get("short_code"),
                         "jr_created_at": s.get("created_at"), "jr_updated_at": s.get("updated_at"),
                         "jr_venue_id": v.get("id"), "via": "jazz.report"}}
        if kind == "residency_pattern":
            ev["recurrence"] = "residency (generic nightly listing, no named act)"
        addr = ", ".join(x for x in (v.get("address"), v.get("borough"), "NY") if x)
        venue = {"id": v.get("id"), "name": v.get("name"), "address_raw": addr if v.get("address") else None,
                 "street": v.get("address"), "borough": v.get("borough"), "city": "New York",
                 "website": v.get("url")}
        yield ev, jr_performers(s), venue


@source("jazzreport", "aggregator", url=JR_API, tier="1", found_how="coverage research 2026-12-31 (duet)",
        method="api (one GET /api/shows?date=<window>; venue scrapers, jazz-nyc.com copy, residencies)",
        terms="none published; API page: free read-only JSON, please be gentle; robots allows all")
def jazzreport(ctx: EvCtx):
    a, b = _window()
    p = ctx.get(JR_API, params={"date": f"{a.isoformat()}..{b.isoformat()}"}, max_age_h=6)
    if not p.ok:
        raise RuntimeError(f"{JR_API} -> {p.status}")
    shows = json.loads(p.body).get("shows") or []
    by: dict = {}
    for s in shows:
        by[s.get("source")] = by.get(s.get("source"), 0) + 1
    ctx.stats.update(api_rows=len(shows), api_capped=len(shows) >= 3000, api_rows_by_source=by,
                     skipped_nycjr_copy=by.get("nycjr", 0), skipped_residency_rows=by.get("residencies", 0))
    if len(shows) >= 3000:
        ctx.notes.append("API cap of 3,000 reached: split the window")
    for ev, perfs, venue in jr_rows(shows):
        ctx.add(ev, perfs, venue)


# ======================================================================== KEYED UP! ==
KU_CAL = "https://jazzgeneration.org/calendar"


def ku_summary(html: str, page_url: str) -> list[dict]:
    """Squarespace summary blocks on the KEYED UP! calendar -> one row per event link (title, venue, address)."""
    soup = BeautifulSoup(html or "", "lxml")
    out, seen = [], set()
    for s in soup.select(".summary-item-record-type-event"):
        link = s.select_one("a.summary-title-link[href]") or s.select_one("a[href]")
        if not link:
            continue
        u = urljoin(page_url, link["href"])
        if u in seen:
            continue
        seen.add(u)
        loc = s.select_one(".summary-metadata-item--location a[href]")
        addr = None
        if loc is not None:
            q = parse_qs(urlsplit(loc["href"]).query).get("q")
            addr = unquote(q[0]).strip() if q else None
        end = s.get("data-upcoming-event-end")
        out.append({"title": (link.get_text(" ", strip=True) or "").strip(), "url": u,
                    "venue": loc.get_text(" ", strip=True) if loc is not None else None, "address": addr,
                    "end_ms": int(end) if end and end.isdigit() else None})
    return out


def addr_parts(addr: str | None) -> dict:
    """'108 Greenwich St, New York, NY 10006 New York City United States' -> street, city, zip."""
    if not addr:
        return {}
    a = re.sub(r"\s+United States$", "", addr).strip()
    z = re.search(r"\b(\d{5})\b", a)
    street = a.split(",")[0].strip()
    m = re.search(r",\s*([A-Za-z .]+?),?\s+(?:NY|NJ|VT|CT|PA)\b", a)
    return {"address_raw": a, "street": street if re.match(r"\d", street) else None,
            "city": m.group(1).strip() if m else None, "zip": z.group(1) if z else None}


NYC_HINT = re.compile(r"\b(?:NY|New York|Brooklyn|Bklyn|BK|Queens|Bronx|Staten Island|Manhattan|Harlem|Astoria|Woodhaven|"
                      r"Ridgewood|Bushwick|Williamsburg|Bed-Stuy|Long Island City|Jackson Heights|Sunnyside|Flushing|"
                      r"Tribeca|Midtown|PLG|East Village|Morningside Heights)\b|\b1(?:0[0-4]|1[0-6])\d\d\b", re.I)
OTHER_STATE = re.compile(r"\b(?:NJ|New Jersey|VT|Vermont|CT|Connecticut|PA|Pennsylvania|MA)\b|,\s*(?:0[1-9]|[2-9])\d{4}\b")
KU_OWN_SITE = re.compile(r"lun[aà]tico", re.I)
KU_GENERIC = re.compile(r"^(?:live jazz|jazz|nightly show|music explorers|.*\bjam session\b|.*\bjazz brunch\b|.*block party|"
                        r"sunday nights|monday nights|tuesday nights|wednesday nights|thursday nights|friday night jazz|"
                        r"prospect park sessions|.*\bmonday night jazz)\b", re.I)


def ku_in_nyc(address: str | None, title: str) -> bool:
    """Keep NYC events: drop on another state; keep on a NYC zip, borough or neighborhood in the address or in the
    title's '(Neighborhood)' tag."""
    a = address or ""
    if OTHER_STATE.search(a) or re.search(r"\((?:[^)]*\b(?:NJ|VT|CT|PA)\b)[^)]*\)", title or ""):
        return False
    tag = " ".join(re.findall(r"\(([^)]*)\)", title or ""))
    return bool(NYC_HINT.search(a) or NYC_HINT.search(tag))


LEARN = re.compile(r"^(.+?)\s*\(learn more!?\)\s*$", re.I)
PNAME = r"[A-Z][\w.'’-]+(?:\s+(?:La|De|Van|de|van)?\s*[A-Z][\w.'’-]+){1,2}"


def ku_page_parts(lines: list[str]) -> dict:
    """Event page footer: 'Venue (learn more!)', its address lines, then each act as 'Act (learn more!)'.
    Also 'Name (host)' and 'Join Name and ...' in the text. Returns venue, address, acts."""
    out = {"venue": None, "address": None, "acts": []}
    learn = [(i, LEARN.match(x).group(1).strip()) for i, x in enumerate(lines) if LEARN.match(x)]
    if learn:
        i0, out["venue"] = learn[0]
        addr = []
        for x in lines[i0 + 1:]:
            if LEARN.match(x) or re.match(r"^(?:Website|Instagram|Facebook|Spotify|Bandcamp|YouTube)$", x, re.I):
                break
            addr.append(x)
        out["address"] = ", ".join(addr) or None
        out["acts"] = [n for _, n in learn[1:]]
    txt = " ".join(lines)
    for m in re.finditer(rf"({PNAME})\s*\(host\)", txt):
        out["acts"].append(m.group(1))
    for m in re.finditer(rf"\bJoin\s+({PNAME})\s+and\b", txt):
        out["acts"].append(m.group(1))
    seen, acts = set(), []
    for a in out["acts"]:
        if a.lower() not in seen and a != out["venue"]:
            seen.add(a.lower())
            acts.append(a)
    out["acts"] = acts
    return out


def ku_page_venue(soup) -> tuple[str, str] | None:
    """Event page location block ('Ix  43 Lincoln Rd, Brooklyn, NY 11225 (map)'): name and address."""
    for sel in (".eventitem-meta-address", ".event-meta-address", "address"):
        el = soup.select_one(sel)
        if el is None:
            continue
        parts = [x.get_text(" ", strip=True) for x in el.select(".eventitem-meta-address-line, .event-meta-address-line, span, li")] or [el.get_text(" ", strip=True)]
        parts = [p for p in parts if p and p.lower() != "(map)"]
        if parts and not re.match(r"\d", parts[0]):
            return parts[0], ", ".join(parts[1:]) or None
    return None


def ku_price(lines: list[str], page_txt: str) -> str | None:
    """'No cover' wins; a '$' line about food or drink deals is not a price; Jazz Generation's mission line is not one."""
    if re.search(r"\bno cover\b|\bfree (?:admission|entry|show)\b|\balways\s+[“\"]?free", page_txt, re.I):
        return "No cover"
    for ln in lines:
        if "$" in ln and not re.search(r"oyster|beer|wine|cocktail|happy hour|drink|food|menu|half price", ln, re.I):
            return ln.strip()
    return None


def ku_performers(title: str, venue_name: str | None) -> list[dict]:
    """The act named in the title: 'Tim Norton Trio at Diwine Bar', 'Patience Higgins Friday Jazz at ...',
    '... with Oscar Caucaly Quartet', 'Kazemde George @ Ruth on Flatbush'. Generic series names give none."""
    t = re.sub(r"\s*\([^)]*\)\s*$", "", title or "").strip(" -!")
    acts = []
    w = re.search(r"\bwith\s+(.+?)(?:\s+and\s+special guests?)?$", t, re.I)
    if w and not re.match(r"keyed up", w.group(1), re.I):
        acts.append(w.group(1))
    else:
        lead = re.split(r"\s+(?:at|@)\s+", t, maxsplit=1, flags=re.I)[0]
        lead = re.sub(r"\s+(?:Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day(?:s)?\s+(?:night\s+)?jazz$", "", lead, flags=re.I)
        if lead != t and not KU_GENERIC.match(lead) and not (venue_name and venue_name.lower()[:6] in lead.lower()):
            acts.append(lead)
    out = []
    for a in acts:
        a = a.strip()
        if a and len(a) <= 60 and not KU_GENERIC.match(a):
            out.append({"name": a.title() if a.isupper() else a, "name_basis": "title (act named in the listing title)"})
    return out


@source("keyedup", "listing", url=KU_CAL, tier="1", found_how="coverage research 2026-12-31 (duet)",
        method="html (Squarespace summary list, rolling week) + event pages (Squarespace eventitem meta)",
        terms="none found; robots blocks ?month=, ?view=, ?format=json and /api/ (not used)")
def keyedup(ctx: EvCtx):
    from musicmap.venuesite.plat.squarespace_events import html_lines, parse_event_page, price_line
    a, b = _window()
    p = ctx.get(KU_CAL, max_age_h=6)
    if not p.ok:
        raise RuntimeError(f"{KU_CAL} -> {p.status}")
    rows = ku_summary(p.body, p.url)
    ctx.stats["list_rows"] = len(rows)
    seen: set = set()
    for r in rows:
        if r["end_ms"]:     # only skip what has plainly ended; the event page's own date decides the rest
            end_d = datetime.fromtimestamp(r["end_ms"] / 1000, tz=timezone.utc).astimezone(NY).date()
            if end_d < a - timedelta(days=1):
                ctx.bump("outside_window_list")
                continue
        d = ctx.get(r["url"], raise_blocked=False, max_age_h=24)
        if not d.ok or is_blocked(d):
            ctx.bump("detail_fail")
            continue
        e = parse_event_page(d.body, d.url)
        soup = BeautifulSoup(d.body, "lxml")
        # this site's template: <time class="event-meta-heading">Sunday, January  3, 2027</time> and
        # <time class="event-time-12hr">9:00pm – 11:55pm</time> (no eventitem-meta block)
        dates = sorted(set(x[:10] for x in e["dates"]))
        if not dates:
            for t in soup.select("time.event-meta-heading, time.event-date"):
                try:
                    dates.append(datetime.strptime(re.sub(r"\s+", " ", t.get_text(" ", strip=True)), "%A, %B %d, %Y").date().isoformat())
                except ValueError:
                    continue
            dates = sorted(set(dates))
        times = e["times"] or re.findall(r"\d{1,2}(?::\d\d)?\s*[ap]\.?m", " ".join(
            t.get_text(" ", strip=True) for t in soup.select("time.event-time-12hr")), re.I)
        if not dates:
            ctx.bump("no_date")
            continue
        if dates[0] < a.isoformat() or dates[0] > b.isoformat():
            ctx.bump("outside_window_page")
            continue
        page_txt = re.sub(r"\s+", " ", soup.get_text(" ", strip=True))
        venue_name = r["venue"]
        address = r["address"]
        venue_basis = "calendar location"
        if venue_name and re.match(r"\d", venue_name):      # the calendar's location label is an address ('108 Patchen Ave')
            address = address or venue_name
            venue_name = None
        body = soup.select_one(".eventitem-column-content, .sqs-layout, .eventitem-content")
        lines = html_lines(body) if body is not None else []
        parts = ku_page_parts(lines)
        if not venue_name and parts["venue"]:
            venue_name, venue_basis = parts["venue"], "event page ('Venue (learn more!)')"
        if parts["address"] and re.search(r"\b\d{5}\b", parts["address"]) and not re.search(r"\b\d{5}\b", address or ""):
            address = parts["address"]          # the page's own address line has the ZIP the calendar label lacks
        if not venue_name:          # KEYED UP! titles read 'Act @ Venue (Neighborhood)'; used only for the venue name
            vm = re.search(r"\s@\s+(?:the\s+)?(.+?)(?:\s+(?:Mondays|Tuesdays|Wednesdays|Thursdays|Fridays|Saturdays|Sundays)!?)?\s*\(", e["title"] or r["title"], re.I)
            venue_name = vm.group(1).strip() if vm else None
            venue_basis = "title (Act @ Venue)" if vm else None
        if not address:
            am = re.search(r"\(map\)\s+(.+?)\s+United States", page_txt)
            address = am.group(1) if am else None
        if not ku_in_nyc(address, e["title"] or r["title"]):
            ctx.bump("dropped_outside_nyc_address")          # Burlington VT, New Jersey listings
            continue
        t0, t1 = _hhmm(times[0]) if times else None, _hhmm(times[1]) if len(times) > 1 else None
        start = f"{dates[0]}T{t0[0]:02d}:{t0[1]}:00" if t0 else None
        end = f"{dates[-1]}T{t1[0]:02d}:{t1[1]}:00" if t1 else None
        key = (dates[0], start, (venue_name or "").lower(), re.sub(r"\W+", "", (e["title"] or r["title"]).lower()))
        if key in seen:
            ctx.bump("dup_listing")           # the calendar repeats some weekly items under two links
            continue
        seen.add(key)
        ap = addr_parts(address)
        title = e["title"] or r["title"]
        ptxt = ku_price(lines, page_txt)
        ev = {"source_event_id": urlsplit(r["url"]).path, "source_url": r["url"], "fetch_method": "html+detail",
              "title": title, "date": dates[0], "start": start, "end": end,
              "description": "\n".join(lines), "price_text": ptxt,
              "category": "KEYED UP! jazz program listing", "organizer_name": "KEYED UP! (Jazz Generation)",
              "organizer_url": "https://jazzgeneration.org/keyed-up",
              "extras": {"list_page": p.url, "times_text": times, "dates_seen": dates, "via": "jazzgeneration.org",
                         "venue_text": r["venue"], "address_text": address,
                         "venue_basis": venue_basis}}
        venue = {"name": venue_name, "address_raw": ap.get("address_raw"), "street": ap.get("street"),
                 "city": ap.get("city"), "zip": ap.get("zip")}
        if venue_name and KU_OWN_SITE.search(venue_name):
            ctx.bump("skipped_venue_has_own_collector")      # Bar Lunatico: its own site (accepted collector) wins
            continue
        vkey = lambda x: re.sub(r"^the|[^a-z0-9]", "", (x or "").lower().replace("’", "'"))
        acts = [{"name": a, "name_basis": "event page (act line or host)"} for a in parts["acts"]
                if vkey(a) not in (vkey(venue_name), vkey(r["venue"]))]
        if not acts:
            acts = ku_performers(title, venue_name)
        ctx.add(ev, acts, venue)


# ======================================================================== Folk Music Society of NY ==
FMS_NEWS = "https://folkmusicny.org/newsletter/"
FMS_PDF_RX = re.compile(r'href="([^"]*?FMS(\d{4})-(\d{2})[^"]*?\.pdf)"', re.I)


@source("fmsny", "editorial", url=FMS_NEWS, tier="1", found_how="coverage research 2026-12-31 (duet)",
        method="pdf (newest monthly newsletter linked from /newsletter/): NYC dated listings + NYC repeating sessions",
        terms="no reuse terms; copyright footer only")
def fmsny(ctx: EvCtx):
    from io import BytesIO
    from pypdf import PdfReader
    p = ctx.get(FMS_NEWS, max_age_h=24)
    if not p.ok:
        raise RuntimeError(f"{FMS_NEWS} -> {p.status}")
    a, b = _window()
    found = {}
    for m in FMS_PDF_RX.finditer(p.body):
        y, mo = int(m.group(2)), int(m.group(3))
        if date(y, mo, 1) <= b:
            found[(y, mo)] = urljoin(p.url, m.group(1))
    issues = [found[k] for k in sorted(found)][-2:]      # the newest two issues (the newest wins on overlaps)
    if not issues:
        ctx.status = "empty"
        ctx.notes.append("no FMSyyyy-mm.pdf link on /newsletter/")
        return
    ctx.stats["issues"] = issues
    f = ctx.fetcher(persist=False)
    texts = []
    for u in issues:
        f._throttle(u)
        r = f.s.get(u, timeout=120)
        if r.status_code != 200:
            if r.status_code in (401, 403, 429):
                raise Blocked(f"http_{r.status_code} at {u}")
            ctx.notes.append(f"{u} -> {r.status_code}")
            continue
        texts.append((u, "\n".join((pg.extract_text() or "") for pg in PdfReader(BytesIO(r.content)).pages)))
    seen: set = set()
    newest = texts[-1][0] if texts else None
    for u, txt in reversed(texts):          # newest issue first; an older issue only adds its dated listings
        for ev, perfs, venue in fmsny_rows(txt, u, a, b, repeating=(u == newest)):
            key = (ev["date"], (venue.get("name") or "").lower(), ev["title"].lower())
            if key in seen:
                ctx.bump("dup_across_issues")
                continue
            seen.add(key)
            ctx.add(ev, perfs, venue)
