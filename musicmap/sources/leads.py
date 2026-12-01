"""Venue lead discovery from event/listing sources.

Every source yields (a) venue leads and (b) listing-site events (lowest-priority
event tier, reused in Milestone 2). Parsers are per *platform*: JSON-LD first,
then embedded Next.js state, then light HTML fallbacks.
"""
from __future__ import annotations

import re
from datetime import date, timedelta
from typing import Callable, Iterable
from urllib.parse import urljoin, urlsplit

import pandas as pd
from bs4 import BeautifulSoup

from .. import config
from ..events.parsers import jsonld_events, next_data, walk_dicts
from ..fetch import Fetcher

ZIP_RX = re.compile(r"\b(1\d{4})\b")
NYC_RX = re.compile(r"\b(new york|manhattan|nyc|brooklyn|queens|bronx|staten island|ny\s*1\d{4})\b", re.I)


def _zip(s: str | None) -> str | None:
    m = ZIP_RX.search(s or "")
    return m.group(1) if m else None


def lead_from_event(source: str, ev: dict) -> dict:
    a = ev.get("venue_address") or {}
    return {
        "source": source,
        "source_venue_id": ev.get("venue_url") or f"{source}:{(ev.get('venue_name') or '').lower()}",
        "name": ev.get("venue_name"),
        "address": a.get("full") or a.get("street"),
        "street": a.get("street"),
        "postal_code": a.get("postal_code") or _zip(a.get("full")),
        "lat": a.get("lat"), "lon": a.get("lon"),
        "source_venue_url": ev.get("venue_url"),
        "website": None, "phone": None,
        "event_url": ev.get("event_url"),
    }


def events_from_pages(f: Fetcher, urls: Iterable[str], source: str, max_age_h=20) -> tuple[list, list]:
    leads, events = [], []
    for u in urls:
        p = f.get(u, max_age_h=max_age_h)
        if not p.ok:
            continue
        evs = jsonld_events(p.body, u)
        nd = next_data(p.body)
        if nd:
            evs += nextjs_events(nd, u)
        for e in evs:
            e.update(source=source, fetched_at=p.fetched_at)
            events.append(e)
            if e.get("venue_name"):
                leads.append(lead_from_event(source, e))
        if not evs:  # stop paginating when a page has nothing
            break
    return leads, events


def nextjs_events(nd: dict, page_url: str) -> list[dict]:
    """Generic walk over Next.js page state for event-like dicts with a venue (Dice/RA style)."""
    out = []
    for d in walk_dicts(nd):
        v = d.get("venue") or d.get("venues")
        if isinstance(v, list):
            v = v[0] if v else None
        if not (isinstance(v, dict) and (d.get("name") or d.get("title")) and
                (d.get("date") or d.get("startTime") or d.get("dates") or d.get("date_unix"))):
            continue
        loc = v.get("location") or {}
        addr = v.get("address")
        if isinstance(addr, dict):
            addr = ", ".join(str(x) for x in addr.values() if x)
        start = d.get("startTime") or d.get("date")
        if isinstance(d.get("dates"), dict):
            start = d["dates"].get("event_start_date") or start
        price = {}
        pr = d.get("price")
        if isinstance(pr, dict) and pr.get("currency", "USD") == "USD":
            amt = pr.get("amount") if pr.get("amount") is not None else pr.get("amount_from")
            if isinstance(amt, (int, float)):
                price = {"price_min": amt / 100, "is_free": amt == 0}
                if pr.get("amount_from") is not None and pr.get("amount") is None:
                    price["price_note"] = "from"
        out.append({**price,
            "parser": "nextjs", "title": d.get("name") or d.get("title"), "start": start,
            "end": d.get("endTime"), "doors": None, "status": d.get("status"),
            "artists": [a.get("name") for a in (d.get("artists") or d.get("lineup") or []) if isinstance(a, dict) and a.get("name")],
            "event_url": urljoin(page_url, d.get("perm_name") or d.get("contentUrl") or d.get("url") or ""),
            "venue_name": v.get("name"), "venue_url": urljoin(page_url, v.get("contentUrl") or v.get("url") or "") or None,
            "venue_address": {"full": addr, "postal_code": _zip(addr),
                              "lat": loc.get("lat") or loc.get("latitude"), "lon": loc.get("lng") or loc.get("longitude")},
            "source_url": page_url,
        })
    return out


# ------------------------------------------------------------------ sources --
NEAR_PILOT_HOODS = re.compile(r"(east village|lower east side|alphabet|gramercy|union square|noho|bowery|chinatown|"
                              r"nolita|little italy|two bridges|stuyvesant town|stuy town|kips bay|greenwich|soho|lower manhattan|flatiron)", re.I)


def pilot_names() -> list[str]:
    """Names of places already known to sit in the pilot ZCTAs (reference data) -> targeted directory lookups."""
    from ..match.normalize import norm_name
    from shapely.geometry import Point, shape
    import json as _j
    polys = [shape(f["geometry"]) for f in _j.loads((config.REF / "pilot_zctas.geojson").read_text())["features"]]
    names = set()
    def inside(lat, lon):
        try:
            return any(p.contains(Point(float(lon), float(lat))) for p in polys)
        except (TypeError, ValueError):
            return False
    for fn, latc, lonc, namec in (("osm_pois.parquet", "lat", "lon", "name"), ("overture_places.parquet", "lat", "lon", "name"),
                                 ("dohmh_places.parquet", "latitude", "longitude", "dba")):
        p = config.REF / fn
        if p.exists():
            D = pd.read_parquet(p)
            names |= {norm_name(n) for n, a, b in zip(D[namec], D[latc], D[lonc]) if isinstance(n, str) and inside(a, b)}
    p = config.REF / "sla_licenses.parquet"
    if p.exists():
        S = pd.read_parquet(p)
        for c in S.columns:
            if "dba" in c or "premise_name" in c or "legal" in c:
                names |= {norm_name(n) for n in S[c].dropna()}
    return sorted(n for n in names if len(n) >= 4)


def _fuzzy_pick(candidates: dict[str, str], names: list[str], cutoff=92) -> list[str]:
    from rapidfuzz import fuzz, process
    from ..match.normalize import norm_name
    out = []
    for label, url in candidates.items():
        nn = norm_name(label)
        if len(nn) < 4:
            continue
        hit = process.extractOne(nn, names, scorer=fuzz.ratio, score_cutoff=cutoff)
        if hit:
            out.append(url)
    return out


def src_songkick(f: Fetcher, pages=40):
    base = "https://www.songkick.com/metro-areas/7644-us-new-york-nyc"
    leads, events = events_from_pages(f, (f"{base}?page={i}" for i in range(1, pages + 1)), "songkick")
    # pilot venues: fetch their full calendars (JSON-LD)
    vurls = {l["source_venue_url"] for l in leads if l.get("postal_code") in config.PILOT_ZCTAS and l.get("source_venue_url")}
    l2, e2 = [], []
    for u in sorted(vurls):
        a, b = events_from_pages(f, [u.rstrip("/") + "/calendar"], "songkick")
        l2 += a; e2 += b
    return leads + l2, events + e2


def src_donyc(f: Fetcher, days=14, max_pages=12):
    leads, events, venue_pages = [], [], {}
    for i in range(days):
        d = date.today() + timedelta(days=i)
        for pg in range(1, max_pages + 1):
            u = f"https://donyc.com/events/music/{d.year}/{d.month}/{d.day}" + (f"?page={pg}" if pg > 1 else "")
            p = f.get(u, max_age_h=20)
            if not p.ok:
                break
            cards = BeautifulSoup(p.body, "lxml").select(".standard-card[data-card-kind=event]")
            if not cards:
                break
            for c in cards:
                a = c.select_one("a.card-link")
                dp = c.select_one(".details p.date")
                others = [x.get_text(" ", strip=True) for x in c.select(".details p")
                          if "date" not in x.get("class", []) and "enrichment" not in x.get("class", [])]
                if not a or dp is None or not others:
                    continue
                dtxt = dp.get_text(" ", strip=True)
                when = dtxt.split("|")[-1].strip() if "|" in dtxt else ""
                others = [o for o in others if not re.search(r"\bpresent(s|ed)?\b", o, re.I)] or others
                venue = others[-1]
                enrich = (c.select_one(".details p.enrichment").get_text(" ", strip=True) if c.select_one(".details p.enrichment") else "")
                hood = re.split(r"\s*(?:•|â¢)\s*", enrich)[1] if len(re.split(r"\s*(?:•|â¢)\s*", enrich)) > 1 else ""
                m = re.search(r"/events/(\d{4})/(\d{1,2})/(\d{1,2})/", a["href"])
                day = f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}" if m else str(d)
                ev = {"parser": "donyc_card", "title": c.select_one("h3").get_text(" ", strip=True) if c.select_one("h3") else None,
                      "start": f"{day} {when}".strip(), "artists": [], "venue_name": venue, "neighborhood": hood,
                      "event_url": urljoin(p.url, a["href"]), "source_url": p.url, "source": "donyc",
                      "fetched_at": p.fetched_at, "venue_url": None, "venue_address": {}}
                if NEAR_PILOT_HOODS.search(hood) and not re.search(r"bed(ford)?-?stuy", hood, re.I):
                    venue_pages.setdefault(venue, None)
                    events.append(ev)
    # venue pages for address + phone (slug = slugified venue name)
    for venue in venue_pages:
        slug = re.sub(r"[^a-z0-9]+", "-", venue.lower().replace("'", "")).strip("-")
        u = f"https://donyc.com/venues/{slug}"
        p = f.get(u, max_age_h=24 * 30)
        addr = phone = None
        if p.ok:
            txt = BeautifulSoup(p.body, "lxml").get_text(" | ", strip=True)
            m = re.search(r"\|\s*(\d+[\w\-]*\s[^|]{2,40}?\b(?:st|street|ave|avenue|av|pl|place|blvd|bowery|broadway|rd|road|sq|square|way|ln|lane|dr)\b\.?[^|]{0,15}?)\s*\|\s*([A-Za-z /&\.]+)\s*\|\s*(\d{3}[.\-\s]\d{3}[.\-\s]\d{4})?", txt, re.I)
            if m:
                addr, phone = m.group(1).strip(), m.group(3)
        venue_pages[venue] = u if p.ok else None
        leads.append({"source": "donyc", "source_venue_id": u if p.ok else f"donyc:{venue.lower()}", "name": venue,
                      "address": f"{addr}, New York, NY" if addr else None, "street": addr, "postal_code": None,
                      "lat": None, "lon": None, "source_venue_url": u if p.ok else None,
                      "website": None, "phone": phone, "event_url": None})
    for e in events:
        e["venue_url"] = venue_pages.get(e["venue_name"])
    l2, e2 = donyc_venue_sweep(f, done={(u or "").rsplit("/", 1)[-1] for u in venue_pages.values()})
    return leads + l2, events + e2


DONYC_ADDR = re.compile(r"\|\s*(\d+[\w\-]*\s[^|]{2,40}?\b(?:st|street|ave|avenue|av|pl|place|blvd|bowery|broadway|rd|road|sq|square|way|ln|lane|dr)\b\.?[^|]{0,15}?)\s*\|(?:\s*([A-Za-z /&\.]+?)\s*\|)?(?:\s*(\d{3}[.\-\s]\d{3}[.\-\s]\d{4})\s*\|)?", re.I)
SWEEP_OSM = {"bar", "pub", "nightclub", "theatre", "arts_centre", "music_venue", "events_venue", "community_centre", "biergarten"}
SWEEP_SLA = re.compile(r"club|additional bar|theater|food & beverage", re.I)


def _slug(name: str) -> str:
    n = re.sub(r"\s*\(.*?\)", "", name).lower().replace("'", "").replace("’", "").replace("&", "and")
    return re.sub(r"[^a-z0-9]+", "-", n).strip("-")


def donyc_venue_sweep(f: Fetcher, done: set, cap: int = 900):
    """Targeted discovery: DoNYC venue pages (/venues/<slug>) for bar/club/theatre-type places already known
    to sit in the pilot (OSM + SLA). A page that exists = a place DoNYC lists events for."""
    names = []
    p = config.REF / "osm_pois.parquet"
    if p.exists():
        O = pd.read_parquet(p)
        names += O.loc[O["amenity"].isin(SWEEP_OSM) | (O["live_music"] == "yes"), "name"].dropna().tolist()
    p = config.REF / "sla_licenses.parquet"
    if p.exists():
        S = pd.read_parquet(p)
        S = S[S["description"].astype(str).str.contains(SWEEP_SLA)]
        names += S["dba"].dropna().tolist()
    slugs = []
    for n in names:
        sl = _slug(n)
        if len(sl) >= 3 and sl not in done and sl not in slugs:
            slugs.append(sl)
    leads, events = [], []
    for sl in slugs[:cap]:
        u = f"https://donyc.com/venues/{sl}"
        pg = f.get(u, max_age_h=24 * 30)
        if not pg.ok:
            continue
        soup = BeautifulSoup(pg.body, "lxml")
        txt = soup.get_text(" | ", strip=True)
        m = DONYC_ADDR.search(txt)
        h1 = soup.find("h1")
        name = h1.get_text(" ", strip=True) if h1 else sl.replace("-", " ").title()
        leads.append({"source": "donyc", "source_venue_id": u, "name": name,
                      "address": f"{m.group(1).strip()}, New York, NY" if m else None, "street": m.group(1).strip() if m else None,
                      "postal_code": None, "lat": None, "lon": None, "source_venue_url": u, "website": None,
                      "phone": m.group(3) if m else None, "event_url": None})
        for c in soup.select(".standard-card[data-card-kind=event]"):
            a = c.select_one("a.card-link")
            dp = c.select_one(".details p.date")
            mm = re.search(r"/events/(\d{4})/(\d{1,2})/(\d{1,2})/", a["href"]) if a else None
            if not (a and dp and mm):
                continue
            when = dp.get_text(" ", strip=True).split("|")[-1].strip()
            events.append({"parser": "donyc_venue_card", "title": c.select_one("h3").get_text(" ", strip=True) if c.select_one("h3") else None,
                           "start": f"{mm.group(1)}-{int(mm.group(2)):02d}-{int(mm.group(3)):02d} {when}", "artists": [],
                           "venue_name": name, "venue_url": u, "venue_address": {}, "event_url": urljoin(u, a["href"]),
                           "source_url": u, "source": "donyc", "fetched_at": pg.fetched_at})
    return leads, events


def src_dice(f: Fetcher):
    leads, events = events_from_pages(f, ["https://dice.fm/browse/new-york"], "dice")
    # targeted: venue sitemap entries whose names match a known pilot place
    names = pilot_names()
    idx = f.get("https://dice.fm/sitemaps/venues/sitemap.xml", max_age_h=24 * 7)
    subs = re.findall(r"<loc>([^<]+)</loc>", idx.body) if idx.ok else []
    cand = {}
    for sm in subs[:40]:
        p = f.get(sm, max_age_h=24 * 7)
        for u in re.findall(r"<loc>(https://dice\.fm/venue/[^<]+)</loc>", p.body if p.ok else ""):
            slug = u.rstrip("/").rsplit("/", 1)[-1]
            label = re.sub(r"-[a-z0-9]{4,6}$", "", slug).replace("-", " ")
            cand[label] = u
    for u in _fuzzy_pick(cand, names):
        a, b = events_from_pages(f, [u], "dice")
        leads += a; events += b
    return leads, events


def src_ohmyrockness(f: Fetcher):
    """OMR venue pages carry schema.org events with addresses; fetch only names matching pilot places."""
    p = f.get("https://www.ohmyrockness.com/venues/all", max_age_h=24 * 7)
    leads, events = [], []
    if not p.ok:
        return leads, events
    soup = BeautifulSoup(p.body, "lxml")
    cand = {a.get_text(" ", strip=True): urljoin(p.url, a["href"]) for a in soup.select("a[href^='/venues/']")
            if a["href"].count("/") == 2}
    for u in _fuzzy_pick(cand, pilot_names()):
        a, b = events_from_pages(f, [u], "ohmyrockness", max_age_h=20)
        leads += a; events += b
    return leads, events


def src_bandsintown(f: Fetcher):
    return events_from_pages(f, ["https://www.bandsintown.com/c/new-york-ny"], "bandsintown")


def src_eventbrite(f: Fetcher, pages=3):
    base = "https://www.eventbrite.com/d/ny--new-york/music--events/"
    return events_from_pages(f, (f"{base}?page={i}" for i in range(1, pages + 1)), "eventbrite")


def src_ra(f: Fetcher):
    return events_from_pages(f, ["https://ra.co/events/us/newyork"], "resident_advisor")


def src_ticketmaster(f: Fetcher):
    if config.TICKETMASTER_KEY:
        from .ticketmaster_api import pilot_events
        return pilot_events()
    return events_from_pages(f, ["https://www.ticketmaster.com/discover/concerts/new-york"], "ticketmaster")


def src_jazz(f: Fetcher):
    return events_from_pages(f, ["https://www.hothousejazz.com/calendar"], "hothousejazz")


SOURCES: dict[str, Callable] = {
    "songkick": src_songkick, "eventbrite": src_eventbrite, "donyc": src_donyc,
    "dice": src_dice, "resident_advisor": src_ra, "ohmyrockness": src_ohmyrockness,
    "bandsintown": src_bandsintown, "ticketmaster": src_ticketmaster, "jazz": src_jazz,
}


def run(only: list[str] | None = None) -> dict:
    coverage, all_leads, all_events = {}, [], []
    for name, fn in SOURCES.items():
        if only and name not in only:
            continue
        f = Fetcher(name)
        try:
            leads, events = fn(f)
            err = None
        except Exception as e:  # one broken source must not sink the run
            leads, events, err = [], [], f"{type(e).__name__}: {e}"
        df = pd.DataFrame(leads)
        in_pilot = int(df["postal_code"].isin(config.PILOT_ZCTAS).sum()) if len(df) else 0
        coverage[name] = {"events": len(events), "lead_rows": len(df),
                          "distinct_venues": int(df["name"].str.lower().nunique()) if len(df) else 0,
                          "venues_with_pilot_zip": int(df[df["postal_code"].isin(config.PILOT_ZCTAS)]["name"].str.lower().nunique()) if len(df) else 0,
                          "pilot_zip_rows": in_pilot, "fetch": f.stats, "error": err}
        print(name, coverage[name], flush=True)
        all_leads += leads
        all_events += events
    if all_leads:
        L = pd.DataFrame(all_leads)
        for c in ("lat", "lon"):
            L[c] = pd.to_numeric(L[c], errors="coerce")
        L.to_parquet(config.LEADS / "leads_raw.parquet", index=False)
    if all_events:
        E = pd.DataFrame(all_events)
        for c in E.columns:
            if E[c].map(lambda x: isinstance(x, (dict, list))).any():
                E[c] = E[c].map(lambda x: __import__("json").dumps(x) if isinstance(x, (dict, list)) else x)
        E.to_parquet(config.LEADS / "listing_events.parquet", index=False)
    pd.DataFrame(coverage).T.to_json(config.LEADS / "coverage.json", indent=1)
    return coverage
