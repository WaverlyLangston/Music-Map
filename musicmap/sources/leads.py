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
        out.append({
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
def src_songkick(f: Fetcher, pages=40):
    base = "https://www.songkick.com/metro-areas/7644-us-new-york-nyc"
    return events_from_pages(f, (f"{base}?page={i}" for i in range(1, pages + 1)), "songkick")


def src_eventbrite(f: Fetcher, pages=30):
    base = "https://www.eventbrite.com/d/ny--new-york/music--events/"
    return events_from_pages(f, (f"{base}?page={i}" for i in range(1, pages + 1)), "eventbrite")


def src_donyc(f: Fetcher, days=14):
    urls = []
    for i in range(days):
        d = date.today() + timedelta(days=i)
        urls += [f"https://donyc.com/events/{d:%Y/%m/%d}?page={p}" for p in range(1, 6)]
    leads, events = [], []
    for u in urls:  # pages per day; don't stop early across days
        l, e = events_from_pages(f, [u], "donyc")
        leads += l; events += e
    # DoNYC also has venue pages with addresses; HTML fallback on listing cards
    return leads, events


def src_dice(f: Fetcher):
    return events_from_pages(f, ["https://dice.fm/browse/new_york"], "dice")


def src_ra(f: Fetcher):
    leads, events = events_from_pages(f, ["https://ra.co/events/us/newyork"], "resident_advisor")
    p = f.get("https://ra.co/clubs/us/newyork", max_age_h=24 * 7)
    if p.ok:
        nd = next_data(p.body) or {}
        for d in walk_dicts(nd):
            if d.get("__typename") == "Venue" and d.get("name"):
                leads.append({"source": "resident_advisor", "source_venue_id": f"ra:{d.get('id')}",
                              "name": d["name"], "address": d.get("address"), "street": d.get("address"),
                              "postal_code": _zip(d.get("address")), "lat": None, "lon": None,
                              "source_venue_url": urljoin("https://ra.co", d.get("contentUrl") or ""),
                              "website": d.get("website"), "phone": d.get("phone"), "event_url": None})
    return leads, events


def src_ohmyrockness(f: Fetcher):
    """Venue directory: name list, then each venue page for its address (HTML)."""
    leads, events = events_from_pages(f, ["https://www.ohmyrockness.com/shows"], "ohmyrockness")
    p = f.get("https://www.ohmyrockness.com/venues/all", max_age_h=24 * 7)
    if p.ok:
        soup = BeautifulSoup(p.body, "lxml")
        links = {urljoin(p.url, a["href"]) for a in soup.select("a[href^='/venues/']")
                 if a["href"].count("/") == 2 and "?" not in a["href"]}
        for u in sorted(links):
            vp = f.get(u, max_age_h=24 * 30)
            if not vp.ok:
                continue
            vs = BeautifulSoup(vp.body, "lxml")
            name = (vs.find("h1") or vs.find("title")).get_text(" ", strip=True)
            text = vs.get_text(" ", strip=True)
            m = re.search(r"(\d+[A-Za-z\-]*\s+[^,]{3,40}?,\s*(?:New York|Brooklyn|Queens|Bronx|Staten Island|Manhattan)[^\d]{0,15}\d{5})", text)
            leads.append({"source": "ohmyrockness", "source_venue_id": u, "name": name,
                          "address": m.group(1) if m else None, "street": None,
                          "postal_code": _zip(m.group(1)) if m else None, "lat": None, "lon": None,
                          "source_venue_url": u, "website": None, "phone": None, "event_url": None})
            ev = jsonld_events(vp.body, u)
            for e in ev:
                e.update(source="ohmyrockness", fetched_at=vp.fetched_at)
            events += ev
    return leads, events


def src_bandsintown(f: Fetcher):
    return events_from_pages(f, ["https://www.bandsintown.com/c/new-york-ny?came_from=257&sort_by_filter=Number+of+RSVPs"], "bandsintown")


def src_ticketmaster(f: Fetcher):
    if config.TICKETMASTER_KEY:
        from .ticketmaster_api import pilot_events
        return pilot_events()
    return events_from_pages(f, ["https://www.ticketmaster.com/discover/concerts/new-york"], "ticketmaster")


def src_jazz(f: Fetcher):
    l1, e1 = events_from_pages(f, ["https://www.hothousejazz.com/"], "hothousejazz")
    l2, e2 = events_from_pages(f, ["https://nycjazzrecord.com/"], "nycjazzrecord")
    return l1 + l2, e1 + e2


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
