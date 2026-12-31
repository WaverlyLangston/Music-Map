"""Event collectors. Tier 1 = DIY/small listings, 2 = ticketing platforms, 3 = large ticketing / APIs.

Every collector: one observation per event per source (listing + detail page merged), all values as the source
gives them; scope/date/NYC filtering and billing roles happen in schema.build (via EvCtx.add).
"""
from __future__ import annotations

import json
import os
import re
import time
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urljoin, urlsplit, quote

from bs4 import BeautifulSoup

from .. import window
from . import ld, schema
from .registry import source
from .util import Blocked, EvCtx, is_blocked

DAYS = window.days()          # every day of the collection window (config/window.json)
MONTHS = window.months()
TODAY = date.today()
NYC_WORDS = re.compile(r"\b(new york|nyc|manhattan|brooklyn|queens|bronx|staten island)\b", re.I)


def _soup(html):
    return BeautifulSoup(html or "", "lxml")


def _txt(el):
    return el.get_text(" ", strip=True) if el is not None else None


def _with_detail(ctx: EvCtx, ev, perfs, venue, url, prefer_ld=True):
    """Fetch an event detail page and merge its JSON-LD (fills gaps; listing values kept when present)."""
    p = ctx.get(url, raise_blocked=False, max_age_h=48)
    if not p.ok or is_blocked(p):
        ctx.bump("detail_fail")
        return ev, perfs, venue, None
    ctx.bump("detail_ok")
    nodes = ld.events_in(p.body)
    if not nodes:
        return ev, perfs, venue, p
    e2, p2, v2 = ld.to_ev(nodes[0], url, fetch_method="jsonld")
    for k, v in e2.items():
        if k == "extras":
            ev["extras"] = {**(v or {}), **(ev.get("extras") or {})}
        elif v not in (None, "", [], {}) and (prefer_ld or ev.get(k) in (None, "", [], {})):
            if k in ("title", "source_url") and ev.get(k):
                continue
            ev[k] = v
    if p2 and (prefer_ld or not perfs):
        perfs = p2
    for k, v in v2.items():
        if v not in (None, "", [], {}) and not venue.get(k):
            venue[k] = v
    ev["fetch_method"] = (ev.get("fetch_method") or "html") + "+detail_jsonld"
    return ev, perfs, venue, p


def _ld_perfs_from_sameas(perfs):
    for p in perfs:
        if not p.get("url") and p.get("socials"):
            own = [s for s in p["socials"] if not re.search(r"instagram|facebook|twitter|x\.com|tiktok|youtube|spotify|bandcamp|soundcloud", s)]
            if own:
                p["url"] = own[0]
                p["socials"] = [s for s in p["socials"] if s != own[0]]
    return perfs


# =============================================================== TIER 1: DIY / small listings ===
# ---------------------------------------------------------------- DoNYC --
DONYC = "https://donyc.com"


@source("donyc", "listing", url="https://donyc.com/events/music", tier="1",
        method="html (daily music listing cards) + event detail pages (jsonld)")
def donyc(ctx: EvCtx):
    for d in DAYS:
        if d < TODAY - timedelta(days=1):
            continue  # past days are no longer listed
        key = f"day:{d}"
        if ctx.ckpt.done(key):
            continue
        cards = []
        for pg in range(1, 40):
            u = f"{DONYC}/events/music/{d.year}/{d.month}/{d.day}" + (f"?page={pg}" if pg > 1 else "")
            p = ctx.get(u, max_age_h=12)
            if not p.ok:
                break
            soup = _soup(p.body)
            got = 0
            for a in soup.select("a.card-link[href*='/events/']"):
                det = a.select_one("div.details") or a
                ps = det.find_all("p")
                eyebrow = det.select_one("p.eyebrow")
                datep = det.select_one("p.date")
                enr = det.select_one("p.enrichment")
                plain = [x for x in ps if not set(x.get("class") or []) & {"eyebrow", "date", "enrichment"}]
                parts = [x.strip() for x in re.split(r"\s*•\s*", _txt(enr) or "") if x.strip()]
                href = urljoin(u, a["href"]).split("#")[0]
                cards.append({"url": href, "title": _txt(det.find("h3")), "eyebrow": _txt(eyebrow), "when": _txt(datep),
                              "venue": _txt(plain[-1]) if plain else None, "kind": parts[0] if parts else None,
                              "hood": parts[1] if len(parts) > 1 else None, "genres": parts[2:], "page": u})
                got += 1
            if not got:
                break
        ctx.bump("listing_cards", len(cards))
        seen = set()
        for c in cards:
            if c["url"] in seen or ctx.out_of_time():
                continue
            seen.add(c["url"])
            m = re.search(r"/events/(\d{4})/(\d{1,2})/(\d{1,2})/([^/?#]+)", c["url"])
            if not m:
                continue
            ev_date = f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
            tm = re.search(r"\|\s*(\d{1,2}(?::\d\d)?\s*[ap]m)", c["when"] or "", re.I)
            start = None
            if tm:
                t = datetime.strptime(tm.group(1).replace(" ", "").upper().replace(":", "") if ":" not in tm.group(1) else tm.group(1).replace(" ", "").upper(),
                                      "%I%p" if ":" not in tm.group(1) else "%I:%M%p")
                start = f"{ev_date}T{t:%H:%M}:00"
            names, other = schema.split_lineup(c["title"])
            ev = {"source_event_id": "/".join(m.groups()), "source_url": c["url"], "fetch_method": "html",
                  "title": c["title"], "subtitle": c["eyebrow"], "date": ev_date, "start": start,
                  "category": c["kind"], "genres": c["genres"] or None,
                  "extras": {"listing_page": c["page"], "neighborhood": c["hood"], "when_text": c["when"],
                             "title_non_performer_bits": other or None, "presenter_eyebrow": c["eyebrow"]}}
            perfs = [{"name": n, "name_basis": "title_split"} for n in names]
            venue = {"name": c["venue"], "city": "New York"}
            ev, perfs2, venue, p = _with_detail(ctx, ev, perfs, venue, c["url"], prefer_ld=True)
            if perfs2 is not perfs:
                perfs = _ld_perfs_from_sameas(perfs2)
            if p is not None and p.ok:
                s = _soup(p.body)
                tix = s.find("a", href=re.compile(r"(dice\.fm|eventbrite|ticketweb|axs\.com|seetickets|eventim|ticketmaster|"
                                                  r"etix|venuepilot|opendate|tixr|showclix|prekindle|humanitix|posh\.vip|"
                                                  r"tickettailor|universe\.com|ra\.co|shotgun|songkick|seatgeek)", re.I))
                if tix and not ev.get("ticket_url"):
                    ev["ticket_url"] = tix["href"]
                vlink = s.find("a", href=re.compile(r"/venues/[^/]+$"))
                if vlink:
                    venue["url"] = urljoin(c["url"], vlink["href"])
                    venue["id"] = vlink["href"].rstrip("/").rsplit("/", 1)[-1]
                maps = s.find("a", href=re.compile(r"maps\.google\.com/\?q="))
                if maps and not venue.get("address_raw"):
                    from urllib.parse import unquote
                    venue["address_raw"] = unquote(maps["href"].split("q=", 1)[1]).replace("+", " ")
                # the event page's ticket heading: <h2 id="event-tickets">Tickets: $30 (children under 12 free)</h2> (fixcheck F3);
                # a note in brackets stays out of the price, so "$30 (children under 12 free)" is $30, not "Free-$30"
                th = re.match(r"\s*Tickets:\s*(.+)", _txt(s.select_one("#event-tickets")) or "", re.I)
                if th and not ev.get("price_text"):
                    main_part = re.split(r"\s*\(", th.group(1), maxsplit=1)[0].strip()
                    if re.search(r"\$\s?\d|\bfree\b", main_part, re.I):
                        ev["price_text"] = main_part
                        if main_part != th.group(1).strip():
                            ev.setdefault("extras", {})["price_note"] = th.group(1).strip()[:120]
                pr = re.search(r"(\$\s?\d[\d.,]*(?:\s*[-–]\s*\$?\s?\d[\d.,]*)?|\bfree\b)", _txt(s.select_one(".ds-ticket-info, .ticket-info, .price")) or "", re.I)
                if pr and not ev.get("price_text"):
                    ev["price_text"] = pr.group(1)
            ctx.add(ev, perfs, venue)
        ctx.ckpt.mark(key)
        ctx.flush()
        if ctx.out_of_time():
            return


# ---------------------------------------------------------------- Oh My Rockness --
OMR = "https://www.ohmyrockness.com"


@source("ohmyrockness", "listing", url="https://www.ohmyrockness.com/venues/all", tier="1",
        method="jsonld (every venue page in 'All NYC venues'; MusicEvent per show, lineup = event name)")
def ohmyrockness(ctx: EvCtx):
    p = ctx.get(f"{OMR}/venues/all", max_age_h=24)
    soup = _soup(p.body)
    venues = sorted({urljoin(OMR, a["href"]) for a in soup.select("div.entry a[href^='/venues/']")
                     if not a["href"].endswith("/all")})
    ctx.stats["venue_pages"] = len(venues)
    for vu in venues[ctx.shard_i::ctx.shard_n]:
        if ctx.ckpt.done(vu):
            continue
        if ctx.out_of_time():
            return
        pg = ctx.get(vu, max_age_h=24, raise_blocked=False)
        if pg.status == 429:
            raise Blocked("http_429 on venue pages")
        if pg.ok:
            vs = _soup(pg.body)
            vname = _txt(vs.find("h1"))
            for n in ld.events_in(pg.body):
                ev, perfs, venue = ld.to_ev(n, vu)
                ev["source_event_id"] = ev["source_url"] if ev["source_url"] != vu else f"{vu}|{ev.get('start')}|{ev.get('title')}"
                ev["extras"] = {**ev.get("extras", {}), "venue_page": vu}
                if not perfs:
                    names = [x.strip() for x in re.split(r",\s+", ev.get("title") or "") if x.strip()]
                    perfs = [{"name": x, "name_basis": "title_split"} for x in names]
                venue.setdefault("url", vu)
                venue["id"] = vu.rsplit("/", 1)[-1]
                venue["name"] = venue.get("name") or vname
                if venue.get("address_raw") and "\n" in venue["address_raw"]:
                    venue["street"] = venue["address_raw"].split("\n")[0].strip()
                ctx.add(ev, perfs, venue)
        ctx.ckpt.mark(vu)
        if ctx.stats.get("requests", 0) % 50 == 0:
            ctx.flush()


# ---------------------------------------------------------------- nyc noise --
@source("nycnoise", "listing", url="https://nyc-noise.com/", tier="1", found_how="web search (experimental/DIY calendar)",
        method="html (month page: one div.event per show: time, artists, venue, area, notes, access, ticket link)")
def nycnoise(ctx: EvCtx):
    divs = []
    for y, mo in MONTHS:
        u = f"https://nyc-noise.com/{y}-{mo:02d}"
        p = ctx.get(u, max_age_h=6, raise_blocked=False)
        if is_blocked(p):
            raise Blocked(f"{is_blocked(p)} at {u}")
        if not p.ok:
            ctx.notes.append(f"{u} -> {p.status}")        # a month not published yet
            continue
        divs += [(u, div) for div in _soup(p.body).select("div.event[id^=event-]")]
    for u, div in divs:
        eid = div["id"].split("-", 1)[1]
        dd = div.get("data-date") or ""  # MMDDYY
        if not re.fullmatch(r"\d{6}", dd):
            continue
        d = f"20{dd[4:6]}-{dd[0:2]}-{dd[2:4]}"
        tm = _txt(div.select_one(".event-time")) or ""
        tm = re.sub(r"[•\s]+", " ", tm).strip(" :")
        content = div.select_one(".event-content")
        if content is None:
            continue
        arts = content.select_one(".artists")
        a0 = content.find("a", href=True)
        venue_b = content.find("b")
        raw = _txt(content) or ""
        after_venue = ""
        if venue_b is not None:
            nxt = venue_b.next_sibling
            after_venue = (str(nxt) if nxt and isinstance(nxt, str) else "").strip()
        area = re.sub(r"^\s*\(([^)]*)\)\s*,?", "", after_venue).strip(" ,")
        age = re.search(r"\(([^)]*(?:\+|all ages)[^)]*)\)", after_venue, re.I)
        desc = _txt(content.select_one(".eventDescription"))
        access = _txt(content.select_one(".accessibility"))
        ticket = div.select_one("a.ticket[href]")
        mp = content.select_one("a.map[href]")
        start = None
        m = re.search(r"(\d{1,2})(?::(\d\d))?\s*([ap]m)", tm, re.I)
        if m:
            h = int(m.group(1)) % 12 + (12 if m.group(3).lower() == "pm" else 0)
            start = f"{d}T{h:02d}:{m.group(2) or '00'}:00"
        artists_txt = _txt(arts)
        names = [x.strip() for x in re.split(r",\s+|\s+/\s+|\s+\+\s+", artists_txt or "") if x.strip()]
        boro = None
        if re.search(r"bklyn|brooklyn", area, re.I):
            boro = "Brooklyn"
        elif re.search(r"\bqns\b|queens", area, re.I):
            boro = "Queens"
        elif re.search(r"\bmanh|manhattan|\bmnhtn\b", area, re.I):
            boro = "Manhattan"
        elif re.search(r"bronx|\bbx\b", area, re.I):
            boro = "Bronx"
        elif re.search(r"staten", area, re.I):
            boro = "Staten Island"
        ev = {"source_event_id": eid, "source_url": f"https://nyc-noise.com/event/{eid}", "fetch_method": "html",
              "title": artists_txt or raw[:120], "date": d, "start": start, "description": desc,
              "age": age.group(1) if age else None, "ticket_url": ticket["href"] if ticket else (a0["href"] if a0 and "nyc-noise" not in a0["href"] else None),
              "category": "nyc noise listing",
              "extras": {"time_text": tm or None, "area_text": area or None, "access": access, "ical": f"https://nyc-noise.com/event/{eid}/ics",
                         "map_url": mp["href"] if mp else None, "listing_page": u}}
        perfs = [{"name": n, "name_basis": "artists_field"} for n in names]
        venue = {"name": _txt(venue_b), "borough": boro, "city": None,
                 "withheld_note": area if re.search(r"(dm|ask|tba|secret|rsvp for (the )?address)", area + " " + (_txt(venue_b) or ""), re.I) else None}
        ctx.add(ev, perfs, venue)


# ---------------------------------------------------------------- Songkick metro calendar --
@source("songkick", "listing", url="https://www.songkick.com/metro-areas/7644-us-new-york-nyc", tier="1",
        method="jsonld (metro calendar filtered to one day at a time, 50 MusicEvents per page; NYC kept by address)")
def songkick(ctx: EvCtx):
    ctx.loc_required = True
    base = "https://www.songkick.com/metro-areas/7644-us-new-york-nyc"
    # the unfiltered calendar thins out (~300 shows for the whole month); a one-day date filter lists every show
    for d in DAYS:
        key = f"day:{d}"
        if ctx.ckpt.done(key) or d < TODAY - timedelta(days=1):
            continue
        md = f"{d.month:02d}%2F{d.day:02d}%2F{d.year}"
        for page in range(1, 40):
            if ctx.out_of_time():
                return
            u = f"{base}?filters%5BminDate%5D={md}&filters%5BmaxDate%5D={md}" + (f"&page={page}" if page > 1 else "")
            p = ctx.get(u, max_age_h=12, raise_blocked=False)
            if is_blocked(p):
                raise Blocked(f"{is_blocked(p)} {d} page {page}")
            nodes = ld.events_in(p.body) if p.ok else []
            for n in nodes:
                ev, perfs, venue = ld.to_ev(n, u)
                perfs = _ld_perfs_from_sameas(perfs)
                for q in perfs:
                    m = re.search(r"/artists/(\d+)", q.get("url") or "")
                    q["id"] = m.group(1) if m else q.get("id")
                m = re.search(r"/(concerts|festivals)/(\d+)", ev["source_url"])
                ev["source_event_id"] = m.group(2) if m else ev["source_url"]
                ev["organizer_name"] = None  # Songkick's organizer = headliner; not a promoter
                venue["website"] = venue.pop("url", None)
                ctx.add(ev, perfs, venue)
            ctx.bump("pages")
            if len(nodes) < 50:
                break
        ctx.ckpt.mark(key)
        ctx.flush()


# ---------------------------------------------------------------- JamBase --
JAMBASE_LISTS = ["concerts-in-new-york-city-area"]     # five boroughs plus nearby towns, dropped later by address
JAMBASE_MAX_PAGES = 90      # safety stop; the list had 77 pages in December 2026


@source("jambase", "listing", url="https://www.jambase.com/concerts/us/new-york/concerts-in-new-york-city-area", tier="1",
        method="jsonld (New York City area list, every page up to the window's end: /page/N; NYC kept by address)")
def jambase(ctx: EvCtx):
    """The list runs in date order, 40 shows a page. Later pages are /page/N (?page=N answers 404). A refusal (403,
    429) ends the run there: what was read is kept and nothing else on the site is tried."""
    ctx.loc_required = True
    end = str(schema.WINDOW[1])
    for slug in JAMBASE_LISTS:
        base = f"https://www.jambase.com/concerts/us/new-york/{slug}"
        prev, why = None, "page limit"
        n_pages = 0
        for page in range(1, JAMBASE_MAX_PAGES + 1):
            if ctx.out_of_time():
                why = "out of time"
                break
            u = base if page == 1 else f"{base}/page/{page}"
            p = ctx.get(u, max_age_h=12, raise_blocked=(page == 1))
            if not p.ok:
                why = f"page {page} -> {p.status}"
                ctx.status = "partial" if p.status in (401, 403, 429) else ctx.status
                break
            nodes = ld.events_in(p.body)
            keys = {ld._t(n.get("url")) or str(n.get("name")) for n in nodes}
            if not nodes or keys == prev:       # past the last page: nothing, or the last page again
                why = "last page"
                break
            prev = keys
            n_pages = page
            for n in nodes:
                ev, perfs, venue = ld.to_ev(n, u)
                ev["source_event_id"] = ev["source_url"]
                ev["extras"]["list_page"] = u
                ctx.add(ev, perfs, venue)
            days = [str(ld._t(n.get("startDate")) or "")[:10] for n in nodes]
            if min((d for d in days if d), default="") > end:      # every show on this page is after the window
                why = "window end"
                break
        ctx.notes.append(f"{slug}: {n_pages} pages, stopped at {why}")


# ---------------------------------------------------------------- Club Free Time --
CFT_LISTS = ["free-classical-music-jazz-blues-concerts", "free-rock-pop-hip-hop-concerts", "free-world-music-concerts",
             "free-cabaret", "free-music", "free-concerts", "free-dance-music-parties", "free-opera"]


@source("clubfreetime", "listing", url="https://www.clubfreetime.com/new-york-city-nyc/free-classical-music-jazz-blues-concerts",
        tier="1", found_how="web search", method="jsonld (free-event category pages)")
def clubfreetime(ctx: EvCtx):
    for slug in CFT_LISTS:
        u = f"https://www.clubfreetime.com/new-york-city-nyc/{slug}"
        p = ctx.get(u, max_age_h=12, raise_blocked=False)
        if not p.ok:
            ctx.notes.append(f"{slug} -> {p.status}")
            continue
        for n in ld.events_in(p.body):
            ev, perfs, venue = ld.to_ev(n, u)
            m = re.search(r"/event/(\d+)", ev.get("ticket_url") or "") or re.search(r"/event/(\d+)", ev["source_url"] or "")
            ev["source_event_id"] = m.group(1) if m else f"{ev.get('title')}|{n.get('startDate')}"
            if m:
                ev["source_url"] = ev["ticket_url"]
                ev["ticket_url"] = None
            ev["extras"]["start_raw"] = n.get("startDate")
            ev["extras"]["list"] = slug
            ev["free"] = True
            # performer = event title on this site; keep only if it is not the title itself
            perfs = [q for q in perfs if q.get("name") and q["name"] != ev.get("title")]
            if venue.get("name", "").startswith("New York City"):
                venue["name"] = None
            ctx.add(ev, perfs, venue)


# ---------------------------------------------------------------- Resident Advisor (GraphQL) --
RA_Q = """query GET_EVENT_LISTINGS($filters: FilterInputDtoInput, $pageSize: Int, $page: Int) {
 eventListings(filters: $filters, pageSize: $pageSize, page: $page) { data { id listingDate event {
  id title date startTime endTime contentUrl content cost minimumAge isTicketed isFestival attending lineup
  genres { id name } venue { id name address contentUrl area { id name } location { latitude longitude } }
  promoters { id name contentUrl } artists { id name contentUrl } pick { blurb } images { filename } } } totalResults } }"""


@source("resident_advisor", "listing", url="https://ra.co/graphql", tier="1",
        method="api (GraphQL endpoint the ra.co pages call; area 8 = New York; event pages themselves return 403)")
def resident_advisor(ctx: EvCtx):
    for d in DAYS:
        key = f"day:{d}"
        if ctx.ckpt.done(key) or d < TODAY - timedelta(days=1):
            continue
        page = 1
        while not ctx.out_of_time():
            body = {"operationName": "GET_EVENT_LISTINGS", "query": RA_Q,
                    "variables": {"filters": {"areas": {"eq": 8}, "listingDate": {"gte": str(d), "lte": str(d)}},
                                  "pageSize": 50, "page": page}}
            p = ctx.post("https://ra.co/graphql", body, headers={"Content-Type": "application/json"}, max_age_h=12)
            if not p.ok:
                ctx.notes.append(f"{d} p{page} -> {p.status}")
                break
            j = p.json()
            if j.get("errors"):
                ctx.notes.append("graphql errors: " + json.dumps(j["errors"])[:300])
                break
            data = ((j.get("data") or {}).get("eventListings") or {})
            rows = data.get("data") or []
            for r in rows:
                e = r.get("event") or {}
                v = e.get("venue") or {}
                loc = v.get("location") or {}
                url = urljoin("https://ra.co", e.get("contentUrl") or f"/events/{e.get('id')}")
                arts = e.get("artists") or []
                lineup = e.get("lineup") or ""
                ev = {"source_event_id": e.get("id"), "source_url": url, "fetch_method": "api",
                      "title": e.get("title"), "date": (e.get("date") or str(d))[:10], "start": e.get("startTime"),
                      "end": e.get("endTime"), "description": e.get("content"), "price_text": e.get("cost"),
                      "age": f"{e['minimumAge']}+" if e.get("minimumAge") else None,
                      "genres": [g.get("name") for g in e.get("genres") or [] if g.get("name")] or None,
                      "category": "festival" if e.get("isFestival") else "club event (RA)",
                      "ticket_url": url if e.get("isTicketed") else None, "ticket_platform": "resident_advisor" if e.get("isTicketed") else None,
                      "ticket_platform_event_id": e.get("id") if e.get("isTicketed") else None,
                      "organizer_name": ", ".join(x.get("name") for x in e.get("promoters") or [] if x.get("name")) or None,
                      "organizer_id": ",".join(str(x.get("id")) for x in e.get("promoters") or []) or None,
                      "organizer_url": urljoin("https://ra.co", (e.get("promoters") or [{}])[0].get("contentUrl") or "") if e.get("promoters") else None,
                      "lineup_text": lineup if not arts else None,
                      "extras": {"image_url": ((e.get("images") or [{}])[0] or {}).get("filename"), "attending": e.get("attending"), "lineup_text": schema.excerpt(re.sub(r"<[^>]+>", " ", lineup), 400),
                                 "ra_pick": schema.excerpt(((e.get("pick") or {}).get("blurb")), 200),
                                 "promoters": [{"id": x.get("id"), "name": x.get("name")} for x in e.get("promoters") or []]}}
                perfs = [{"name": a.get("name"), "id": a.get("id"), "url": urljoin("https://ra.co", a.get("contentUrl") or "")} for a in arts]
                venue = {"id": v.get("id"), "name": v.get("name"), "address_raw": v.get("address"),
                         "url": urljoin("https://ra.co", v.get("contentUrl") or "") if v.get("contentUrl") else None,
                         "lat": loc.get("latitude"), "lon": loc.get("longitude"), "city": (v.get("area") or {}).get("name")}
                if v.get("address") and re.search(r"\b(tba|tbc|secret|location sent|dm)\b", v["address"], re.I):
                    venue["withheld_note"] = v["address"]
                ctx.add(ev, perfs, venue)
            if page * 50 >= int(data.get("totalResults") or 0) or not rows:
                break
            page += 1
        ctx.ckpt.mark(key)
        ctx.flush()


# ---------------------------------------------------------------- NYC Jazz Record calendar PDF --
# One calendar line: ["Event name":] performers (comma-separated); act 2; ...  <venue>  <times> [price]
# Rules (docs/rules.md E-NJR1..3): acts separated by ';' are separate performances, paired with the times in order
# (first act, first time); one act with several times is one event with several sets; all performers on a line are
# equal (no headliner).
NJR_PRICE = r"(?:\s*(\$\d+(?:\.\d\d)?(?:\s*[-–]\s*\$?\d+(?:\.\d\d)?)?\s*\+?|free))?"
NJR_QUOTED = re.compile(r'^[“”"‘’\']\s*(.+?)\s*[”“"’\']\s*:?\s*(.*)$')


def njr_times(text: str) -> list[str]:
    """'6, 7:30, 9 pm' -> ['18:00','19:30','21:00']; '11:30 pm, 12:15 am' -> ['23:30','00:15'] (each time takes the
    next am/pm marker after it)."""
    out, pending = [], []
    for m in re.finditer(r"(\d{1,2})(?::(\d\d))?\s*(am|pm)?", text, re.I):
        pending.append((int(m.group(1)), m.group(2) or "00"))
        if m.group(3):
            ap = m.group(3).lower()
            for h, mm in pending:
                out.append(f"{h % 12 + (12 if ap == 'pm' else 0):02d}:{mm}")
            pending = []
    return out


def njr_performers(text: str) -> list[str]:
    """'A, B and C' / 'A with B, C' -> ['A','B','C'] (all equal)."""
    t = re.sub(r"\s+with\s+", ", ", text.strip(" ;,"))
    parts = [x.strip(" ,;") for x in re.split(r",\s+|\s+and\s+(?=[A-Z])", t)]
    return [x for x in parts if x and len(x) > 1]


def njr_items(who: str, times_text: str, price: str | None, date: str):
    """Calendar line -> [(item, performers)]; item = {act, ev: observation fields}."""
    acts = [x.strip() for x in re.split(r";\s*", who) if x.strip()]
    times = njr_times(times_text)
    if len(acts) == 1:
        plan = [(acts[0], times)]
        pairing = "single_act"
    elif len(acts) == len(times):
        plan = [(a, [t]) for a, t in zip(acts, times)]
        pairing = "paired_in_order"
    elif len(times) == 1:
        plan = [(a, times if i == 0 else []) for i, a in enumerate(acts)]   # the one time is the first act's
        pairing = "first_act_only"
    else:   # can't tell how the times split: the first act gets the first time, the others none (E-NJR1)
        plan = [(a, times[:1] if i == 0 else []) for i, a in enumerate(acts)]
        pairing = "unpaired"
    out = []
    for i, (act, ts) in enumerate(plan):
        m = NJR_QUOTED.match(act)
        title, ptext = (m.group(1), m.group(2) or "") if m else (act, act)
        if m:   # '"Event" with A, B': the "with" only joins the names to the event name (E-NJR3)
            ptext = re.sub(r"^with\s+", "", ptext, flags=re.I)
        names = njr_performers(ptext) if ptext else []
        start = None
        if ts:   # a first set after midnight is on the next calendar day (the listing date stays the night)
            from datetime import date as _d, timedelta
            day = (_d.fromisoformat(date) + timedelta(days=1)).isoformat() if ts[0] < "06:00" else date
            start = f"{day}T{ts[0]}:00"
        ev = {"title": title, "start": start, "price_text": price,
              "extras": {"times_text": times_text, "set_times": ts, "act_index": i, "acts_on_line": len(acts),
                         "time_pairing": pairing, "event_name_quoted": bool(m)}}
        perfs = [{"name": n, "name_basis": "calendar_line", "role_stated": "performer (equal billing)"} for n in names]
        out.append(({"act": act, "ev": ev}, perfs))
    return out


def _njr_date(weekday: str, month: str, day: str) -> str | None:
    """'Friday, January 1' -> '2027-01-01'. The calendar prints no year: take the year, near today, in which that date
    falls on that weekday."""
    for y in (TODAY.year, TODAY.year + 1, TODAY.year - 1):
        try:
            d = datetime.strptime(f"{day} {month} {y}", "%d %B %Y")
        except ValueError:
            continue
        if d.strftime("%A") == weekday:
            return d.date().isoformat()
    return None


@source("nycjazzrecord", "editorial", url="https://nycjazzrecord.com/", tier="1",
        method="pdf (monthly print 'Event Calendar' linked from the homepage menu; text parsed line by line)")
def nycjazzrecord(ctx: EvCtx):
    from io import BytesIO
    from pypdf import PdfReader
    home = ctx.get("https://nycjazzrecord.com/", max_age_h=24)
    s = _soup(home.body)
    cal = next((urljoin(home.url, a["href"]) for a in s.find_all("a", href=True)
                if re.search(r"event calendar", _txt(a) or "", re.I) and a["href"].lower().endswith(".pdf")), None)
    dirp = next((urljoin(home.url, a["href"]) for a in s.find_all("a", href=True)
                 if re.search(r"club directory", _txt(a) or "", re.I) and a["href"].lower().endswith(".pdf")), None)
    if not cal:
        ctx.status = "empty"
        ctx.notes.append("no Event Calendar PDF link on homepage")
        return
    f = ctx.fetcher(persist=False)
    import requests  # binary download through the fetcher's session (same UA, same host interval)
    f._throttle(cal)
    r = f.s.get(cal, timeout=120)
    if r.status_code != 200:
        raise Blocked(f"http_{r.status_code} at {cal}") if r.status_code in (401, 403, 429) else RuntimeError(f"{cal} -> {r.status_code}")
    reader = PdfReader(BytesIO(r.content))
    pages = [pg.extract_text() or "" for pg in reader.pages]
    try:  # layout mode keeps the gap between the act and venue columns (several spaces)
        layout = [pg.extract_text(extraction_mode="layout") or "" for pg in reader.pages]
    except Exception:  # noqa: BLE001
        layout = []
    gaps = {}
    for t in layout:
        for l in t.split("\n"):
            parts = [x.strip() for x in re.split(r"\s{3,}", l.strip()) if x.strip()]
            if len(parts) >= 2:
                gaps.setdefault(re.sub(r"\s+", " ", " ".join(parts)).lstrip("•ê● "), parts)
    venues = set()
    import glob
    import pandas as pd
    for fp in glob.glob(str(schema.config.DATA / "collect" / "observations" / "nycjazzrecord*.parquet")) + \
            glob.glob(str(schema.config.DATA / "collect" / "observations" / "bigapplejazz*.parquet")):
        venues |= {n for n in pd.read_parquet(fp, columns=["name"])["name"].dropna() if 3 <= len(n) <= 60}
    if dirp:
        f._throttle(dirp)
        r2 = f.s.get(dirp, timeout=120)
        if r2.status_code == 200:
            dtxt = " ".join((pg.extract_text() or "") for pg in PdfReader(BytesIO(r2.content)).pages)
            for m in re.finditer(r"(?:^|[•●•])\s*([A-Z0-9][^•●()\n]{2,60}?)\s+\d[\w\-]*\s", dtxt):
                venues.add(m.group(1).strip(" ,"))
    ctx.stats["calendar_pdf"] = cal
    ctx.stats["directory_venues"] = len(venues)
    month = None
    cur_date = None
    TIME = r"(\d{1,2}(?::\d\d)?(?:,\s*\d{1,2}(?::\d\d)?)*\s*(?:am|pm)(?:,\s*\d{1,2}(?::\d\d)?\s*(?:am|pm))*)"
    line_rx = re.compile(r"^(?P<who>.+?)\s{1,}(?P<venue>[A-Z0-9’'\"(][^$]*?)\s+" + TIME + r"(?:\s*(?P<price>\$[\d\-–]+(?:\s*\+)?|free))?\s*$", re.I)
    vlist = sorted(venues, key=len, reverse=True)
    buf = ""
    for txt in pages:
        lines = [l.rstrip() for l in txt.split("\n")]
        for ln in lines:
            dm = re.match(r"^\s*(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),\s+([A-Z][a-z]+)\s+(\d{1,2})\s*$", ln.strip())
            if dm and (njr_day := _njr_date(*dm.groups())):
                cur_date = njr_day
                buf = ""
                continue
            if cur_date is None:
                continue
            l2 = ln.strip()
            if not l2 or re.match(r"^\d+\s+[A-Z][a-z]+ 20\d\d \| THE NEW YORK CITY JAZZ RECORD", l2) or l2 == "CALENDAR":
                continue
            starts_item = l2[:1] in "•ê●•"
            if starts_item:
                buf = l2.lstrip("•ê●• \t")
            else:
                buf = (buf + " " + l2).strip()
            tm = re.search(TIME + NJR_PRICE + r"\s*$", buf, re.I)
            if not tm:
                continue
            body = buf[:tm.start()].strip()
            venue = next((v for v in vlist if body.lower().endswith(v.lower()) and len(body) > len(v) + 2), None)
            lay = gaps.get(re.sub(r"\s+", " ", buf).lstrip("•ê● ")) or gaps.get(re.sub(r"\s+", " ", l2).lstrip("•ê● "))
            if venue:
                who = body[: -len(venue)].strip(" ;,")
                venue = body[-len(venue):]
            elif lay and len(lay) >= 2:
                cols = [c for c in lay if not re.fullmatch(TIME + NJR_PRICE, c, re.I)]
                vcol = re.sub(TIME + r".*$", "", cols[-1], flags=re.I).strip() if cols else ""
                if vcol and body.endswith(vcol) and len(cols) >= 2:
                    venue, who = vcol, body[: -len(vcol)].strip(" ;,")
                else:
                    who, venue = body, None
            else:
                parts = re.split(r"\s{2,}|\t", body)
                who, venue = (" ".join(parts[:-1]).strip(), parts[-1].strip()) if len(parts) > 1 else (body, None)
            price = tm.group(2) if tm.lastindex and tm.lastindex >= 2 else None
            for i, (item, perfs) in enumerate(njr_items(who, tm.group(1), price, cur_date)):
                ev = {"source_event_id": f"{cur_date}|{venue}|{item['act']}"[:200], "source_url": cal,
                      "fetch_method": "pdf", "category": "jazz calendar listing", "date": cur_date, **item["ev"]}
                ctx.add(ev, perfs, {"name": venue, "city": "New York"})
            buf = ""
    ctx.stats["pdf_pages"] = len(pages)


# ---------------------------------------------------------------- Brooklyn Paper / amNY events (The Events Calendar API) --
def _tribe_by_day(ctx: EvCtx, base: str, name: str):
    """These two calendars repeat page 1 whatever page is asked for, so only the window's first day was ever read
    (QUEUE jf-5). One request per day reads the rest."""
    seen: set = set()
    for d in DAYS:
        if ctx.out_of_time():
            break
        _tribe(ctx, base, name, span=(d.isoformat(), d.isoformat()), seen_ids=seen)


def _tribe(ctx: EvCtx, base: str, name: str, extra: dict | None = None, music=False, span=None, seen_ids: set | None = None):
    ctx.source_is_music = music  # general events calendar: music evidence must come from the listing
    page = 1
    a, b = span or (window.START, window.END)
    seen_ids = set() if seen_ids is None else seen_ids
    while not ctx.out_of_time() and page <= 120:
        p = ctx.get(f"{base}/wp-json/tribe/events/v1/events", params={"per_page": 50, "page": page,
                    "start_date": f"{a} 00:00:00", "end_date": f"{b} 23:59:59", **(extra or {})}, max_age_h=12, raise_blocked=False)
        if not p.ok:
            if p.status not in (400, 404):
                ctx.notes.append(f"page {page} -> {p.status}")
            break
        j = p.json()
        ids = [e.get("id") for e in j.get("events", [])]
        if not ids or set(ids) <= seen_ids:
            break
        fresh = [e for e in j["events"] if e.get("id") not in seen_ids]
        seen_ids |= set(ids)
        for e in fresh:
            v = e.get("venue") or {}
            if isinstance(v, list):
                v = v[0] if v else {}
            if not isinstance(v, dict):
                v = {"venue": str(v)}
            org = e.get("organizer") or []
            org = org[0] if isinstance(org, list) and org else (org if isinstance(org, dict) else {})
            cats = [c.get("name") if isinstance(c, dict) else str(c) for c in e.get("categories") or []]
            tags = [t.get("name") if isinstance(t, dict) else str(t) for t in e.get("tags") or []]
            cats, tags = [c for c in cats if c], [t for t in tags if t]
            ev = {"source_event_id": e.get("id"), "source_url": e.get("url"), "fetch_method": "api",
                  "title": e.get("title"), "start": None if e.get("all_day") else e.get("start_date"),
                  "date": (e.get("start_date") or "")[:10], "end": None if e.get("all_day") else e.get("end_date"),
                  "description": e.get("description"), "price_text": e.get("cost") or None,
                  "ticket_url": e.get("website") or None, "category": ", ".join(cats) or None, "tags": tags or None,
                  "organizer_name": org.get("organizer"), "organizer_id": org.get("id"), "organizer_url": org.get("website") or org.get("url"),
                  "contacts": [c for c in ({"kind": "email", "value": org.get("email"), "label": "organizer"},
                                           {"kind": "phone", "value": org.get("phone"), "label": "organizer"}) if c["value"]],
                  "extras": {"all_day": e.get("all_day"), "cost_details": e.get("cost_details")}}
            venue = {"id": v.get("id"), "name": v.get("venue"), "url": v.get("url"), "street": v.get("address"),
                     "city": v.get("city"), "zip": v.get("zip"), "website": v.get("website"),
                     "address_raw": ", ".join(x for x in (v.get("address"), v.get("city"), v.get("state") or v.get("province"), v.get("zip")) if x) or None,
                     "lat": v.get("geo_lat"), "lon": v.get("geo_lng"),
                     "contacts": [{"kind": "phone", "value": v.get("phone"), "label": "venue"}] if v.get("phone") else []}
            names, _ = schema.split_lineup(e.get("title")) if re.search(r"\b(w/|with|feat\.?)\b", e.get("title") or "", re.I) else ([], [])
            ctx.add(ev, [{"name": n, "name_basis": "title_split"} for n in names], venue)
        if j.get("total_pages") and page >= int(j["total_pages"]):
            break
        page += 1
    ctx.stats["pages"] = page


@source("brooklynpaper_events", "aggregator", url="https://events.brooklynpaper.com/", tier="1",
        method="api (The Events Calendar REST: /wp-json/tribe/events/v1/events, collection window)")
def brooklynpaper_events(ctx: EvCtx):
    _tribe_by_day(ctx, "https://events.brooklynpaper.com", "brooklynpaper")


@source("amny_events", "aggregator", url="https://events.amny.com/", tier="1", found_how="link on events.brooklynpaper.com",
        method="api (The Events Calendar REST, collection window)")
def amny_events(ctx: EvCtx):
    _tribe_by_day(ctx, "https://events.amny.com", "amny")


@source("classicalvoice", "editorial", url="https://classicalvoiceamerica.org/events/", tier="1", found_how="web search (classical calendar)",
        method="api (The Events Calendar REST, collection window, region category new-york-city)")
def classicalvoice(ctx: EvCtx):
    # region category 'new-york-city' = NYC; most CVA entries carry no venue record, so location comes from the category
    _tribe(ctx, "https://classicalvoiceamerica.org", "cva", extra={"categories": "new-york-city"}, music=True)


# ---------------------------------------------------------------- generic JSON-LD listing pages --
GENERIC_LD = {
    "salsavida": ("https://www.salsavida.com/guides/new-york/new-york-city/calendar/", "web search (Latin/salsa calendar)", "listing"),
    "humanitix": ("https://humanitix.com/us/events/us--ny--new-york", "prompt list (ticketing)", "ticketing"),
}


def _generic(name, url, how, stype):
    @source(name, stype, url=url, tier="1" if stype != "ticketing" else "2", found_how=how,
            method="jsonld (listing page Event nodes; NYC kept by address)")
    def fn(ctx: EvCtx):
        ctx.loc_required = True
        p = ctx.get(url, max_age_h=12)
        for n in ld.events_in(p.body):
            ev, perfs, venue = ld.to_ev(n, url)
            ev["source_event_id"] = ev["source_url"] if ev["source_url"] != url else f"{ev.get('title')}|{ev.get('start')}"
            ctx.add(ev, perfs, venue, source_is_music=(name != "humanitix"))
    fn.__name__ = name
    return fn

# ---------------------------------------------------------------- TicketWeb (venue pages from its sitemap, then event pages) --
TW_SITEMAP = "https://www.ticketweb.com/sitemaps/sitemap_us_venues.xml"      # named in its robots.txt for automated visitors
TW_NYC_RX = re.compile(r"/venue/[^/]*-(?:new-york|nyc|manhattan|brooklyn|bronx|the-bronx|queens|staten-island|astoria|long-island-city|"
                       r"ridgewood|flushing|jamaica|maspeth|sunnyside|woodside|elmhurst|forest-hills|bushwick|harlem|rockaway-park|"
                       r"rockaway-beach|far-rockaway|glendale|corona|jackson-heights|bayside)-ny/\d+", re.I)
TW_HOURS = (9, 13)      # robots.txt: "Visit-time: 0900-1300" (UTC)


def tw_nyc_venues(sitemap: str) -> list[str]:
    urls = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", sitemap or "")
    return sorted({u.split("?")[0] for u in urls if TW_NYC_RX.search(u)})


TW_PAGE = 20            # shows on a full venue page; the page has no visible "next" link, but ?page=2, 3, ... are served
TW_MAX_PAGES = 40


def tw_more(nodes: list, known: set, window_end: str) -> bool:
    """Ask for the venue's next page? A short first page is the whole list; after that, go on until a page adds nothing new or is
    wholly past the window (the list runs in date order)."""
    ids = {str(n.get("url") or "").split("?")[0] + str(n.get("startDate")) for n in nodes}
    first, new = not known, ids - known
    known |= ids
    starts = [str(n.get("startDate") or "")[:10] for n in nodes]
    return bool(new) and not (first and len(nodes) < TW_PAGE) and not (all(starts) and min(starts) > window_end)


def tw_wait(now: datetime) -> float:
    """Seconds until TicketWeb's visiting hours (0 inside them)."""
    a, b = TW_HOURS
    if a <= now.hour < b:
        return 0.0
    t = now.replace(hour=a, minute=1, second=0, microsecond=0)
    return ((t if now < t else t + timedelta(days=1)) - now).total_seconds()


def tw_after(path: str = "triggers/ticketweb_after.txt", every: float = 300) -> None:
    """Second pass: wait until the run named in this file is over, so two jobs never visit TicketWeb at once."""
    import json
    import os
    import urllib.request
    if not os.path.exists(path):
        return
    rid = open(path).read().split()[0]
    if rid == os.environ.get("COLLECT_RUN_ID"):
        return
    api = f"https://api.github.com/repos/WaverlyLangston/Music-Map/actions/runs/{rid}"
    for _ in range(int(5 * 3600 / every)):
        try:
            with urllib.request.urlopen(api, timeout=30) as r:
                if json.load(r).get("status") == "completed":
                    return
        except OSError:
            pass
        time.sleep(every)
    raise Blocked(f"TicketWeb run {rid} still going: second pass not started")


@source("ticketweb_events", "ticketing", url=TW_SITEMAP, tier="2", found_how="its public sitemap; ticket links captured by other sources",
        terms="robots.txt allows venue and event pages and asks for visits 09:00-13:00 UTC, which this reader keeps to",
        method="jsonld on every New York City venue page in the sitemap; then event pages linked from other sources")
def ticketweb_events(ctx: EvCtx):
    ctx.loc_required = True
    tw_after()
    w = tw_wait(datetime.now(timezone.utc))
    if w > 4 * 3600:
        raise Blocked("outside TicketWeb's visiting hours (09:00-13:00 UTC): start this job after 05:00 UTC")
    time.sleep(w)
    seen: set[str] = set()

    def keep(nodes, page):
        for n in nodes:
            ev, perfs, venue = ld.to_ev(n, page)
            m = re.search(r"/event/[^?#]*/(\d{5,})", ev.get("source_url") or "")
            if not m or m.group(1) + str(ev.get("start")) in seen:
                continue
            seen.add(m.group(1) + str(ev.get("start")))
            ev["source_url"] = ev["ticket_url"] = ev["source_event_id"] = ev["source_url"].split("?")[0]
            ev["ticket_platform"], ev["ticket_platform_event_id"] = "ticketweb", m.group(1)
            ev["title"] = clean_platform_title(ev.get("title"))
            ctx.add(ev, perfs, venue, source_is_music=False)
    p = ctx.get(TW_SITEMAP, max_age_h=24)
    venues = tw_nyc_venues(p.body)
    ctx.stats.update(sitemap_bytes=len(p.body or ""), nyc_venues=len(venues), venue_pages=0, venue_pages_with_shows=0, later_pages=0, unread_pages=[])
    for u in venues:
        listed: set[str] = set()
        for k in range(1, TW_MAX_PAGES + 1):
            if ctx.out_of_time() or tw_wait(datetime.now(timezone.utc)):
                ctx.stats["unread_pages"].append(f"{u} page {k}")
                break
            page = u if k == 1 else f"{u}?page={k}"
            q = ctx.get(page, max_age_h=12)
            nodes = ld.events_in(q.body) if q.ok else []
            ctx.stats["venue_pages"] += 1
            ctx.stats["venue_pages_with_shows"] += int(bool(nodes) and k == 1)
            ctx.stats["later_pages"] += int(k > 1)
            if not q.ok and k > 1:
                ctx.stats["unread_pages"].append(f"{u} page {k}")
            keep(nodes, page)
            if not tw_more(nodes, listed, str(window.END)):
                break
        else:
            ctx.stats["unread_pages"].append(f"{u} after page {TW_MAX_PAGES}")
    if ctx.stats["unread_pages"]:
        ctx.notes.append(f"{len(ctx.stats['unread_pages'])} venue pages could not be read: shows may be missing")
        ctx.status = "partial"
    for u in _collect_platform_urls(r"ticketweb\.com/event/"):
        m = re.search(r"/event/[^?#]*/(\d{5,})", u)
        if not m or any(s_.startswith(m.group(1)) for s_ in seen) or ctx.ckpt.done(u) or ctx.out_of_time() or tw_wait(datetime.now(timezone.utc)):
            continue
        q = ctx.get(u, max_age_h=24, raise_blocked=False)
        if is_blocked(q):
            ctx.notes.append(f"event pages refused ({is_blocked(q)}) after {ctx.stats.get('event_pages', 0)}; venue pages were read")
            ctx.status = "partial"
            break
        ctx.stats["event_pages"] = ctx.stats.get("event_pages", 0) + 1
        if q.ok:
            keep(ld.events_in(q.body), u)
        ctx.ckpt.mark(u)



for _n, (_u, _h, _t) in GENERIC_LD.items():
    _generic(_n, _u, _h, _t)


@source("allevents", "aggregator", url="https://allevents.in/new%20york/music", tier="1", found_how="web search (aggregators)",
        method="jsonld (city music listing, 15 events per page, paged until empty; NYC kept by address)")
def allevents(ctx: EvCtx):
    ctx.loc_required = True
    for city in ("new%20york", "brooklyn", "queens", "bronx", "staten%20island"):
        listed = set()          # event URLs this city's pages have shown, in or out of the window
        for page in range(1, 250):
            if ctx.out_of_time():
                return
            u = f"https://allevents.in/{city}/music" + (f"?page={page}" if page > 1 else "")
            p = ctx.get(u, max_age_h=12, raise_blocked=False)
            if is_blocked(p):
                raise Blocked(f"{is_blocked(p)} at {u}")
            nodes = ld.events_in(p.body) if p.ok else []
            before = len(listed)
            for n in nodes:
                ev, perfs, venue = ld.to_ev(n, u)
                ev["source_event_id"] = ev["source_url"]
                ev["extras"]["list_page"] = u
                listed.add(ev["source_url"])
                ctx.add(ev, perfs, venue)
            ctx.bump("pages")
            # the list starts today, so pages before the window hold nothing we keep: stop only when a page repeats
            if not nodes or len(listed) == before:
                break


# =============================================================== TIER 2: ticketing platforms ===
def _collect_platform_urls(rx: str, archived: bool = False) -> list[str]:
    """Event / organizer / venue URLs for a platform from (a) the venue collection's ticketing links and
    (b) ticket links already captured in this stage's observations."""
    import glob
    import pandas as pd
    out = set()
    for f in glob.glob(str(schema.config.DATA / "collect" / "observations" / "*.parquet")):
        try:
            df = pd.read_parquet(f, columns=["ticketing"])
        except Exception:  # noqa: BLE001
            continue
        for s in df["ticketing"].dropna():
            for x in json.loads(s):
                if x.get("url") and re.search(rx, x["url"]):
                    out.add(x["url"])
    tabs = [schema.read_table("events")]
    # (c) `archived`: links from earlier months and runs (data/archive, data/snapshots), for organizer pages only (an old event page is never in a new window)
    if archived:
        tabs += [pd.read_parquet(f, columns=["ticket_url", "source_url", "organizer_url"]) for f in
                 sorted(glob.glob(str(schema.config.DATA / "archive" / "*" / "events" / "observations" / "events" / "*.parquet")) +
                        glob.glob(str(schema.config.DATA / "snapshots" / "*" / "events" / "observations" / "events" / "*.parquet")))]
    for ev in tabs:
        cols = ["ticket_url", "source_url"] + (["organizer_url"] if len(ev.columns) == 3 else [])
        for u in pd.concat([ev[c].dropna() for c in cols]):
            if re.search(rx, u):
                out.add(u)
    return sorted(out)


# ---------------------------------------------------------------- Dice --
DICE_BROWSE = "https://dice.fm/browse/new_york-5bbf4db0f06331478e9b2c59"


def _dice_event(ctx: EvCtx, url: str, hint: dict | None = None):
    p = ctx.get(url, max_age_h=24, raise_blocked=False)
    if p.status == 429:
        raise Blocked("http_429 on event pages")
    if not p.ok:
        ctx.bump("event_page_fail")
        return
    nd = ld.next_data(p.body) or {}
    pp = (nd.get("props") or {}).get("pageProps") or {}
    e = pp.get("event") or {}
    state_lineup = None
    if not e and isinstance(pp.get("initialState"), str):
        # Dec 2026: DICE moved the event into pageProps.initialState, a JSON string: {"event": {"event": ..., "lineup": [...]}}
        try:
            st = json.loads(pp["initialState"]).get("event") or {}
        except (json.JSONDecodeError, AttributeError):
            st = {}
        e = st.get("event") or {}
        state_lineup = st.get("lineup")
    nodes = ld.events_in(p.body)
    if nodes:
        ev, perfs, venue = ld.to_ev(nodes[0], url)
    else:
        ev, perfs, venue = {"source_url": url, "fetch_method": "embedded_json"}, [], {}
    ev["fetch_method"] = "embedded_json+jsonld" if e else "jsonld"
    if e:
        dates = e.get("dates") or {}
        ev.update({k: v for k, v in {
            "title": e.get("name"), "start": dates.get("event_start_date"), "end": dates.get("event_end_date"),
            "doors": (e.get("timetable") or {}).get("doors") if isinstance(e.get("timetable"), dict) else None,
            "description": (e.get("about") or {}).get("description") if isinstance(e.get("about"), dict) else e.get("description"),
            "status": e.get("status"), "age": e.get("age_limit") or (e.get("restrictions") or {}).get("age") if isinstance(e.get("restrictions"), dict) else e.get("age_limit"),
            "genres": [g.get("name") if isinstance(g, dict) else g for g in (e.get("genre_tags") or e.get("tags") or [])] or None,
            "organizer_name": (e.get("presented_by") or None) if isinstance(e.get("presented_by"), str) else None,
        }.items() if v})
        pr = e.get("price") or {}
        if isinstance(pr, dict) and pr.get("amount_from") is not None:
            ev["price_min"] = pr["amount_from"] / 100
        lineup = state_lineup or e.get("lineup") or []
        if lineup and isinstance(lineup, list):
            ev["extras"] = {**ev.get("extras", {}), "lineup_details": [{k: x.get(k) for k in ("type", "title", "details", "time")
                                                                         if isinstance(x, dict) and x.get(k)} for x in lineup][:20]}
            # The event's start on DICE is its doors time; the Lineup block gives the set times ("Performance 8:00 PM").
            # The earliest set time within 4 hours after it becomes the start, and the old start the doors (fixcheck F3).
            # "Doors close" headers carry a time too (often 10 PM or 4 AM): never a set time
            sets = sorted(x["time"] for x in lineup if isinstance(x, dict) and isinstance(x.get("time"), str)
                          and not re.search(r"\bdoors?\b", str(x.get("title") or x.get("details") or ""), re.I))
            st0 = ev.get("start")
            if sets and isinstance(st0, str):
                try:
                    a, b = datetime.fromisoformat(st0), datetime.fromisoformat(sets[0])
                    if a.tzinfo and b.tzinfo and 0 < (b - a).total_seconds() <= 4 * 3600:
                        ev["doors"], ev["start"] = st0, sets[0]
                        ev["extras"]["start_from"] = "dice lineup (earliest set time; old start kept as doors)"
                except ValueError:
                    pass
        arts = e.get("artists") or e.get("summary_lineup", {}).get("top_artists") if isinstance(e.get("summary_lineup"), dict) else e.get("artists")
        if not arts and isinstance(lineup, list):
            # names in the Lineup block itself, when DICE lists no artists (section headers such as "Performance" are not acts)
            named = [x.get("title") or x.get("details") for x in lineup if isinstance(x, dict) and x.get("type") != "section_header"]
            named = [n for n in named if isinstance(n, str) and n.strip() and not re.fullmatch(
                r"(?i)(performance|doors?(?: open| close)?|dj set|support|special guests?|tba|tbd|more|and more|live)", n.strip())]
            if named:
                perfs = [{"name": n.strip(), "name_basis": "dice_lineup"} for n in named]
        if arts:
            perfs = [{"name": a.get("name"), "id": a.get("id"), "url": urljoin("https://dice.fm", a.get("perm_name") and f"/artist/{a['perm_name']}" or ""),
                      "is_headline": a.get("headliner") if isinstance(a.get("headliner"), bool) else None,
                      "external_ids": {k: a.get(k) for k in ("spotify_id", "musicbrainz_id") if a.get(k)} or None}
                     for a in arts if isinstance(a, dict) and a.get("name")]
        vs = e.get("venues") or ([e.get("venue")] if e.get("venue") else [])
        if vs and isinstance(vs[0], dict):
            v = vs[0]
            loc = v.get("location") or {}
            venue.update({k: x for k, x in {"id": v.get("id"), "name": v.get("name"), "address_raw": v.get("address"),
                                             "room": v.get("space_name"), "lat": loc.get("lat"), "lon": loc.get("lng"),
                                             "city": (v.get("city") or {}).get("name") if isinstance(v.get("city"), dict) else v.get("city"),
                                             "url": urljoin("https://dice.fm", f"/venue/{v['perm_name']}") if v.get("perm_name") else None}.items() if x})
    m = re.search(r"/event/([a-z0-9]+)-", url)
    ev["source_event_id"] = (e.get("id") if e else None) or (m.group(1) if m else url)
    ev["ticket_url"] = url
    ev["ticket_platform"] = "dice"
    ev["ticket_platform_event_id"] = e.get("id") if e else (m.group(1) if m else None)
    if hint:
        ev["extras"] = {**ev.get("extras", {}), **hint}
    ctx.add(ev, perfs, venue)


@source("dice", "ticketing", url="https://dice.fm/browse/new-york", tier="2",
        method="embedded_json (browse pages incl. ~160 genre filters + NYC venue pages) -> each event page in the window (jsonld + __NEXT_DATA__)")
def dice(ctx: EvCtx):
    ctx.loc_required = True
    urls = ctx.ckpt.get("event_urls")
    if urls is None:
        found = {}
        p = ctx.get(f"{DICE_BROWSE}/music/gig", max_age_h=12)
        nd = ld.next_data(p.body) or {}
        pp = (nd.get("props") or {}).get("pageProps") or {}
        filters = [f.get("activateLink") for f in (pp.get("secondaryFilters") or []) + (pp.get("primaryFilters") or []) if f.get("activateLink")]
        for path in [f"/browse/new_york-5bbf4db0f06331478e9b2c59/music/gig", "/browse/new-york",
                     "/browse/new_york-5bbf4db0f06331478e9b2c59/music/dj", "/browse/new_york-5bbf4db0f06331478e9b2c59/music/party"] + filters:
            if ctx.out_of_time():
                break
            q = ctx.get(urljoin("https://dice.fm", path), max_age_h=12, raise_blocked=False)
            if q.status == 429:
                ctx.notes.append("429 on browse pages")
                break
            nd = ld.next_data(q.body) if q.ok else None
            for e in ((nd or {}).get("props", {}).get("pageProps", {}).get("events") or []):
                st = (e.get("dates") or {}).get("event_start_date") or ""
                if schema.in_window(st):
                    found[e["id"]] = {"name": e.get("name"), "browse": path}
            for a in _soup(q.body).find_all("a", href=re.compile(r"^/event/|dice\.fm/event/")) if q.ok else []:
                found.setdefault(urljoin("https://dice.fm", a["href"].split("?")[0]), {"browse": path})
        # venue pages of NYC Dice venues (from the venue collection)
        import glob
        import pandas as pd
        vurls = set()
        for f in glob.glob(str(schema.config.DATA / "collect" / "observations" / "dice*.parquet")):
            vurls |= set(pd.read_parquet(f, columns=["source_url"])["source_url"].dropna())
        vurls = sorted(u for u in vurls if "/venue/" in u)
        ctx.stats["nyc_venue_pages"] = len(vurls)
        for vu in vurls:
            if ctx.out_of_time():
                break
            q = ctx.get(vu, max_age_h=24, raise_blocked=False)
            if q.status == 429:
                ctx.notes.append("429 on venue pages")
                break
            for a in _soup(q.body).find_all("a", href=re.compile(r"/event/")) if q.ok else []:
                found.setdefault(urljoin("https://dice.fm", a["href"].split("?")[0]), {"venue_page": vu})
        for u in _collect_platform_urls(r"dice\.fm/event/"):
            found.setdefault(u.split("?")[0], {"from": "other_source_link"})
        urls = {}
        for k, h in found.items():
            if k.startswith("http"):
                urls[k] = h
        # browse API ids without URL: event pages are addressed by slug; keep ids for stats only
        ctx.stats["browse_ids"] = sum(1 for k in found if not k.startswith("http"))
        ctx.ckpt.set("event_urls", urls)
        ctx.ckpt.save()
    abbr = "|".join(date(y, m, 1).strftime("%b").lower() for y, m in MONTHS)
    inwin = re.compile(rf"-(\d{{1,2}})(st|nd|rd|th)-(?:{abbr})-")        # the slug carries the day and month
    todo = [u for u in sorted(urls) if inwin.search(u) or not re.search(r"-\d{1,2}(st|nd|rd|th)-[a-z]{3}-", u)]
    ctx.stats["event_urls"] = len(urls)
    ctx.stats["event_urls_window"] = len(todo)
    for u in todo[ctx.shard_i::ctx.shard_n]:
        if ctx.ckpt.done(u):
            continue
        if ctx.out_of_time():
            return
        _dice_event(ctx, u, urls.get(u))
        ctx.ckpt.mark(u)


# ---------------------------------------------------------------- Eventbrite (organizer + event pages) --
def _eb_event_page(ctx: EvCtx, url: str, hint: dict):
    p = ctx.get(url, max_age_h=24, raise_blocked=False)
    if is_blocked(p):
        raise Blocked(f"{is_blocked(p)} on event page")
    if not p.ok:
        ctx.bump("event_page_fail")
        return None
    nodes = ld.events_in(p.body)
    ev, perfs, venue = ld.to_ev(nodes[0], url) if nodes else ({"source_url": url, "fetch_method": "html"}, [], {})
    m = re.search(r"-(\d{9,})(?:[/?]|$)", url)
    ev["source_event_id"] = m.group(1) if m else url
    ev["ticket_url"], ev["ticket_platform"], ev["ticket_platform_event_id"] = url.split("?")[0], "eventbrite", ev["source_event_id"]
    nd = ld.next_data(p.body) or {}
    org = None
    for d in _walk(nd):
        if isinstance(d, dict) and d.get("organizer") and isinstance(d["organizer"], dict) and d["organizer"].get("id"):
            org = d["organizer"]
            break
    if org:
        ev["organizer_name"] = ev.get("organizer_name") or org.get("name")
        ev["organizer_id"] = org.get("id")
        ev["organizer_url"] = org.get("url") or f"https://www.eventbrite.com/o/{org.get('id')}"
    for k in ("start_date", "start_time"):
        pass
    if hint:
        ev["extras"] = {**ev.get("extras", {}), **hint}
        venue = {**hint.get("_venue", {}), **{k: v for k, v in venue.items() if v}}
        ev["extras"].pop("_venue", None)
    if not perfs:
        names, _ = schema.split_lineup(ev.get("title")) if re.search(r"\b(w/|with|feat\.?|\+)\s", ev.get("title") or "", re.I) else ([], [])
        perfs = [{"name": n, "name_basis": "title_split"} for n in names]
    ctx.add(ev, perfs, venue, source_is_music=False)
    return org


def _walk(o):
    if isinstance(o, dict):
        yield o
        for v in o.values():
            yield from _walk(v)
    elif isinstance(o, list):
        for v in o:
            yield from _walk(v)


@source("eventbrite", "ticketing", url="https://www.eventbrite.com/o/", tier="2",
        method="embedded_json (organizer pages: upcomingEvents) -> event pages (jsonld); organizers from the venue crawl, "
               "from event pages and from ticket links in other sources; search pages return 405")
def eventbrite(ctx: EvCtx):
    ctx.loc_required = True
    orgs = ctx.ckpt.get("orgs")
    if orgs is None:
        orgs = sorted({re.search(r"-(\d{6,})/?$", u.split("?")[0]).group(1) for u in _collect_platform_urls(r"eventbrite\.com/o/", archived=True)
                       if re.search(r"-(\d{6,})/?$", u.split("?")[0])})
        ctx.ckpt.set("orgs", orgs)
    events = ctx.ckpt.get("events") or {}
    for u in _collect_platform_urls(r"eventbrite\.[a-z.]+/e/"):
        events.setdefault(re.sub(r"eventbrite\.[a-z.]+", "eventbrite.com", u.split("?")[0]), {"from": "ticket_link"})
    queue = list(orgs)
    done_orgs = set(ctx.ckpt.get("done_orgs") or [])
    while queue and not ctx.out_of_time():
        oid = queue.pop(0)
        if oid in done_orgs:
            continue
        done_orgs.add(oid)
        p = ctx.get(f"https://www.eventbrite.com/o/{oid}", max_age_h=24, raise_blocked=False)
        if is_blocked(p):
            raise Blocked(f"{is_blocked(p)} on organizer page")
        nd = ld.next_data(p.body) if p.ok else None
        pp = ((nd or {}).get("props") or {}).get("pageProps") or {}
        org = pp.get("organizer") or {}
        for e in pp.get("upcomingEvents") or []:
            if not schema.in_window(e.get("start_date")) or e.get("is_online_event"):
                continue
            pv = e.get("primary_venue") or {}
            a = pv.get("address") or {}
            events.setdefault(e["url"].split("?")[0], {"organizer_page": f"https://www.eventbrite.com/o/{oid}",
                                                        "organizer_followers": (org.get("metrics") or {}).get("followers"),
                                                        "_venue": {"id": pv.get("id"), "name": pv.get("name"), "street": a.get("address_1"),
                                                                   "city": a.get("city"), "zip": a.get("postal_code"),
                                                                   "address_raw": a.get("localized_address_display"),
                                                                   "lat": a.get("latitude"), "lon": a.get("longitude")}})
        if pp.get("hasMoreUpcoming"):
            ctx.bump("organizers_with_more_upcoming")
    ctx.ckpt.set("done_orgs", sorted(done_orgs))
    ctx.ckpt.set("events", events)
    ctx.ckpt.save()
    ctx.stats["organizers"] = len(done_orgs)
    ctx.stats["event_urls"] = len(events)
    new_orgs = set()
    for u, hint in sorted(events.items()):
        if ctx.ckpt.done(u):
            continue
        if ctx.out_of_time():
            return
        org = _eb_event_page(ctx, u, dict(hint))
        if org and org.get("id") and str(org["id"]) not in done_orgs:
            new_orgs.add(str(org["id"]))
        ctx.ckpt.mark(u)
    ctx.stats["organizers_found_on_event_pages"] = len(new_orgs)
    if new_orgs:
        ctx.ckpt.set("orgs", sorted(set(orgs) | new_orgs))
        ctx.notes.append(f"{len(new_orgs)} new organizers queued for the next run")


# ---------------------------------------------------------------- single-event platform pages (links from other sources) --
PLATFORM_PAGES = {
    "opendate": r"app\.opendate\.io/e/",
    "humanitix_events": r"events\.humanitix\.com/[^/]+/?$",
    "posh": r"posh\.vip/e/",
    "partiful": r"partiful\.com/e/",
    "venuepilot": r"tickets\.venuepilot\.com/e/",
}


def _platform_pages(name, rx):
    @source(name, "ticketing", url=rx, tier="2", found_how="ticket links captured by other sources and the venue crawl",
            method="jsonld / embedded_json on event pages linked from other sources")
    def fn(ctx: EvCtx):
        ctx.loc_required = True
        urls = _collect_platform_urls(rx)
        ctx.stats["urls"] = len(urls)
        for u in urls:
            if ctx.ckpt.done(u) or ctx.out_of_time():
                continue
            p = ctx.get(u, max_age_h=24, raise_blocked=False)
            if is_blocked(p):
                raise Blocked(f"{is_blocked(p)} at {u}")
            if p.ok:
                nodes = ld.events_in(p.body)
                if nodes:
                    ev, perfs, venue = ld.to_ev(nodes[0], u)
                else:
                    ev, perfs, venue = _meta_event(p.body, u)
                ev["source_event_id"] = u.split("?")[0]
                ev["ticket_url"], ev["ticket_platform"] = u, name.split("_")[0]
                ev["title"] = clean_platform_title(ev.get("title"))
                ctx.add(ev, perfs, venue, source_is_music=False)
            ctx.ckpt.mark(u)
    fn.__name__ = name
    return fn


PLATFORM_TITLE_RX = re.compile(r"^\s*(?:tickets?\s+)?for\s+(.+?)\s*\|\s*TicketWeb\b.*$", re.I)


def clean_platform_title(t):
    """'Tickets for Chris Botti | TicketWeb - Blue Note Jazz Club in New York, US' -> 'Chris Botti'."""
    if not isinstance(t, str):
        return t
    m = PLATFORM_TITLE_RX.match(t)
    return m.group(1).strip() if m else t


def _meta_event(html, url):
    """Fallback for pages without JSON-LD: Open Graph title/description + Next.js event dict if any."""
    s = _soup(html)
    og = {m.get("property") or m.get("name"): m.get("content") for m in s.find_all("meta") if m.get("content")}
    ev = {"source_url": url, "fetch_method": "html", "title": og.get("og:title") or _txt(s.title),
          "description": og.get("og:description") or og.get("description")}
    nd = ld.next_data(html) or {}
    venue = {}
    for d in _walk(nd):
        if isinstance(d, dict) and (d.get("startDate") or d.get("start_date") or d.get("startTime")) and (d.get("title") or d.get("name")):
            ev["start"] = d.get("startDate") or d.get("start_date") or d.get("startTime")
            ev["fetch_method"] = "embedded_json"
            loc = d.get("location") or d.get("venue") or {}
            if isinstance(loc, dict):
                venue = {"name": loc.get("name") or loc.get("venueName"), "address_raw": loc.get("address") if isinstance(loc.get("address"), str) else None}
            break
    return ev, [], venue


for _n, _rx in PLATFORM_PAGES.items():
    _platform_pages(_n, _rx)


# =============================================================== TIER 3: APIs needing keys ===
@source("ticketmaster", "api", url="https://app.ticketmaster.com/discovery/v2/events.json", tier="3", key="TICKETMASTER_KEY",
        terms="Discovery API: free key, 5000 calls/day, 5 req/s; attribution + link back to Ticketmaster required; cache allowed",
        method="api (Discovery v2: classificationName=music, dmaId=345 New York, collection window, paged by day)")
def ticketmaster(ctx: EvCtx):
    key = os.environ.get("TICKETMASTER_KEY")
    if not key:
        ctx.status = "needs_key"
        ctx.notes.append("TICKETMASTER_KEY secret not set")
        return
    ctx.loc_required = True
    for d in DAYS:
        k = f"day:{d}"
        if ctx.ckpt.done(k) or ctx.out_of_time():
            continue
        page = 0
        while True:
            p = ctx.get("https://app.ticketmaster.com/discovery/v2/events.json", params={
                "apikey": key, "classificationName": "music", "dmaId": "345", "size": 199, "page": page,
                "startDateTime": f"{d}T05:00:00Z", "endDateTime": f"{d + timedelta(days=1)}T04:59:59Z"}, max_age_h=12, raise_blocked=False)
            if not p.ok:
                ctx.notes.append(f"{d} -> {p.status}")
                break
            j = p.json()
            for e in (j.get("_embedded") or {}).get("events", []):
                v = ((e.get("_embedded") or {}).get("venues") or [{}])[0]
                st = (e.get("dates") or {}).get("start") or {}
                pr = (e.get("priceRanges") or [{}])[0]
                cls = (e.get("classifications") or [{}])[0]
                ev = {"source_event_id": e.get("id"), "source_url": e.get("url"), "fetch_method": "api", "title": e.get("name"),
                      "date": st.get("localDate"), "start": f"{st['localDate']}T{st['localTime']}" if st.get("localTime") else None,
                      "status": ((e.get("dates") or {}).get("status") or {}).get("code"), "description": e.get("info") or e.get("description"),
                      "genres": [x for x in ((cls.get("genre") or {}).get("name"), (cls.get("subGenre") or {}).get("name")) if x and x != "Undefined"] or None,
                      "category": (cls.get("segment") or {}).get("name"), "price_min": pr.get("min"), "price_max": pr.get("max"),
                      "currency": pr.get("currency"), "ticket_url": e.get("url"), "ticket_platform": "ticketmaster",
                      "ticket_platform_event_id": e.get("id"),
                      "organizer_name": (e.get("promoter") or {}).get("name"), "organizer_id": (e.get("promoter") or {}).get("id"),
                      "extras": {"please_note": schema.excerpt(e.get("pleaseNote")), "attribution": "Ticketmaster Discovery API"}}
                perfs = [{"name": a.get("name"), "id": a.get("id"), "url": a.get("url"),
                          "external_ids": {k2: [x.get("id") for x in v2] for k2, v2 in (a.get("externalLinks") or {}).items() if k2 == "musicbrainz"} or None,
                          "musicbrainz_id": ((a.get("externalLinks") or {}).get("musicbrainz") or [{}])[0].get("id")}
                         for a in (e.get("_embedded") or {}).get("attractions", [])]
                addr = v.get("address") or {}
                loc = v.get("location") or {}
                venue = {"id": v.get("id"), "name": v.get("name"), "url": v.get("url"), "street": addr.get("line1"),
                         "city": (v.get("city") or {}).get("name"), "zip": v.get("postalCode"),
                         "address_raw": ", ".join(x for x in (addr.get("line1"), (v.get("city") or {}).get("name"), (v.get("state") or {}).get("stateCode"), v.get("postalCode")) if x),
                         "lat": loc.get("latitude"), "lon": loc.get("longitude"),
                         "contacts": [{"kind": "phone", "value": (v.get("boxOfficeInfo") or {}).get("phoneNumberDetail"), "label": "box office"}] if (v.get("boxOfficeInfo") or {}).get("phoneNumberDetail") else []}
                ctx.add(ev, perfs, venue)
            pg = j.get("page") or {}
            page += 1
            if page >= int(pg.get("totalPages") or 0) or page * 199 >= 1000:
                break
        ctx.ckpt.mark(k)
        ctx.flush()


@source("seatgeek", "api", url="https://api.seatgeek.com/2/events", tier="3", key="SEATGEEK_CLIENT_ID",
        terms="Platform API: free client_id; attribution/link to SeatGeek required; no resale of data",
        method="api (events: taxonomies.name=concert, venue.city per borough, collection window)")
def seatgeek(ctx: EvCtx):
    cid = os.environ.get("SEATGEEK_CLIENT_ID")
    if not cid:
        ctx.status = "needs_key"
        ctx.notes.append("SEATGEEK_CLIENT_ID secret not set")
        return
    ctx.loc_required = True
    page, seen_ids = 1, set()
    while not ctx.out_of_time():
        p = ctx.get("https://api.seatgeek.com/2/events", params={
            "client_id": cid, "taxonomies.name": "concert", "lat": 40.7128, "lon": -74.0060, "range": "20mi",
            "datetime_local.gte": str(window.START), "datetime_local.lte": f"{window.END}T23:59:59", "per_page": 100, "page": page},
            max_age_h=12, raise_blocked=False)
        if not p.ok:
            ctx.notes.append(f"page {page} -> {p.status}")
            break
        j = p.json()
        ids = [e.get("id") for e in j.get("events", [])]
        if not ids or set(ids) <= seen_ids:
            break
        seen_ids |= set(ids)
        for e in j.get("events", []):
            v = e.get("venue") or {}
            loc = v.get("location") or {}
            st = e.get("stats") or {}
            ev = {"source_event_id": e.get("id"), "source_url": e.get("url"), "fetch_method": "api", "title": e.get("title"),
                  "start": e.get("datetime_local"), "description": e.get("description"), "category": e.get("type"),
                  "genres": [g.get("name") for p_ in e.get("performers") or [] for g in (p_.get("genres") or [])][:6] or None,
                  "price_min": st.get("lowest_price"), "price_max": st.get("highest_price"), "ticket_url": e.get("url"),
                  "ticket_platform": "seatgeek", "ticket_platform_event_id": e.get("id"), "status": e.get("status"),
                  "extras": {"attribution": "SeatGeek Platform API"}}
            perfs = [{"name": a.get("name"), "id": a.get("id"), "url": a.get("url"),
                      "is_headline": bool(a.get("primary")) if "primary" in a else None,
                      "musicbrainz_id": next((l.get("id") for l in a.get("links") or [] if l.get("provider") == "musicbrainz"), None)}
                     for a in e.get("performers") or []]
            venue = {"id": v.get("id"), "name": v.get("name"), "url": v.get("url"), "street": v.get("address"), "city": v.get("city"),
                     "zip": v.get("postal_code"), "address_raw": v.get("display_location"), "lat": loc.get("lat"), "lon": loc.get("lon"),
                     "capacity": v.get("capacity") or None}
            ctx.add(ev, perfs, venue)
        meta = j.get("meta") or {}
        if page * 100 >= int(meta.get("total") or 0):
            break
        page += 1


@source("eventbrite_api", "api", url="https://www.eventbriteapi.com/v3/", tier="3", key="EVENTBRITE_TOKEN",
        terms="Eventbrite API terms: free private OAuth token; organizer/venue-scoped endpoints only (no public search); "
              "2,000 calls/hour; attribution and link back to the Eventbrite event page",
        method="api (/v3/organizers/{id}/events/ collection window, expand=venue,organizer,ticket_availability,music_properties,"
               "category,format + /v3/events/{id}/description/) for every organizer the `eventbrite` collector found")
def eventbrite_api(ctx: EvCtx):
    tok = os.environ.get("EVENTBRITE_TOKEN")
    if not tok:
        ctx.status = "needs_key"
        ctx.notes.append("EVENTBRITE_TOKEN secret not set (organizer pages are collected without a key by `eventbrite`)")
        return
    ctx.loc_required = True
    from .util import Checkpoint
    ck = Checkpoint("eventbrite").d
    orgs = set(map(str, (ck.get("orgs") or []) + (ck.get("done_orgs") or [])))
    ev_tab = schema.read_table("events")
    orgs |= set(ev_tab.loc[ev_tab["source"] == "eventbrite", "organizer_source_id"].dropna().astype(str))
    for u in _collect_platform_urls(r"eventbrite\.com/o/", archived=True):  # also organizers seen in the venue crawl
        m = re.search(r"-(\d{6,})/?$", u.split("?")[0])
        if m:
            orgs.add(m.group(1))
    orgs = sorted(o for o in orgs if o.isdigit())
    ctx.stats["organizers"] = len(orgs)
    H = {"Authorization": f"Bearer {tok}"}
    API = "https://www.eventbriteapi.com/v3"
    for oid in orgs:
        if ctx.ckpt.done(oid) or ctx.out_of_time():
            continue
        cont = None
        while True:
            params = {"status": "live", "order_by": "start_asc",
                      "expand": "venue,organizer,ticket_availability,category,subcategory,format"}
            if cont:
                params["continuation"] = cont
            p = ctx.get(f"{API}/organizers/{oid}/events/", params=params, headers=H, max_age_h=12, raise_blocked=False)
            if p.status in (401, 403):
                raise Blocked(f"http_{p.status} from API (token rejected?)")
            if p.status == 429:
                raise Blocked("http_429 rate limit")
            if not p.ok:
                ctx.bump(f"org_http_{p.status}")
                if not ctx.stats.get("first_error"):
                    ctx.stats["first_error"] = 1
                    ctx.notes.append(f"org {oid} -> {p.status}: {p.body[:300]}")
                break
            j = p.json()
            for e in j.get("events", []):
                if e.get("online_event") or not schema.in_window((e.get("start") or {}).get("local")):
                    continue
                v = e.get("venue") or {}
                a = v.get("address") or {}
                if a.get("region") and a["region"].upper() not in ("NY", "NEW YORK"):
                    ctx.bump("dropped_other_state")   # before the two detail calls: most organizers tour the country
                    continue
                o = e.get("organizer") or {}
                ta = e.get("ticket_availability") or {}
                desc = (e.get("description") or {}).get("text")
                mp = {}
                m2 = ctx.get(f"{API}/events/{e['id']}/", params={"expand": "music_properties"}, headers=H, max_age_h=24, raise_blocked=False)
                if m2.ok:
                    mp = m2.json().get("music_properties") or {}
                d2 = ctx.get(f"{API}/events/{e['id']}/description/", headers=H, max_age_h=24, raise_blocked=False)
                if d2.ok:
                    desc = d2.json().get("description") or desc
                lo, hi = ta.get("minimum_ticket_price") or {}, ta.get("maximum_ticket_price") or {}
                ev = {"source_event_id": e["id"], "source_url": e.get("url"), "fetch_method": "api",
                      "title": (e.get("name") or {}).get("text"), "subtitle": (e.get("summary") or None),
                      "start": (e.get("start") or {}).get("local"), "end": (e.get("end") or {}).get("local"),
                      "doors": mp.get("door_time"), "status": ", ".join(x for x in (e.get("status"),
                              "sold out" if ta.get("is_sold_out") else None) if x),
                      "description": desc, "age": mp.get("age_restriction"),
                      "category": " / ".join(x for x in ((e.get("category") or {}).get("name"), (e.get("subcategory") or {}).get("name"),
                                                          (e.get("format") or {}).get("name")) if x) or None,
                      "ticket_url": e.get("url"), "ticket_platform": "eventbrite", "ticket_platform_event_id": e["id"],
                      "price_min": (lo.get("major_value") and float(lo["major_value"])), "price_max": (hi.get("major_value") and float(hi["major_value"])),
                      "currency": lo.get("currency") or e.get("currency"), "free": e.get("is_free"),
                      "organizer_name": o.get("name"), "organizer_id": o.get("id") or oid, "organizer_url": o.get("url"),
                      "recurrence": "series" if e.get("is_series") else None,
                      "extras": {"presented_by": mp.get("presented_by"), "series_id": e.get("series_id"),
                                 "capacity": e.get("capacity"), "attribution": "Eventbrite API"}}
                venue = {"id": v.get("id"), "name": v.get("name"), "street": a.get("address_1"), "city": a.get("city"),
                         "zip": a.get("postal_code"), "address_raw": a.get("localized_address_display"),
                         "lat": a.get("latitude"), "lon": a.get("longitude"), "capacity": v.get("capacity"),
                         "age": v.get("age_restriction")}
                names, _ = schema.split_lineup(ev["title"]) if re.search(r"\b(w/|with|feat\.?|\+)\s", ev["title"] or "", re.I) else ([], [])
                ctx.add(ev, [{"name": n, "name_basis": "title_split"} for n in names], venue, source_is_music=False)
            pg = j.get("pagination") or {}
            cont = pg.get("continuation")
            if not pg.get("has_more_items") or not cont:
                break
        ctx.ckpt.mark(oid)


for _n, _k, _u, _terms in (
        ("bandsintown_api", "BANDSINTOWN_APP_ID", "https://rest.bandsintown.com/", "artist-scoped only (no city search); app_id by application; robots.txt disallows"),
        ("jambase_api", "JAMBASE_KEY", "https://www.jambase.com/jb-api/", "JamBase Data API: key by application, free tier limited"),
        ("songkick_api", "SONGKICK_KEY", "https://api.songkick.com/api/3.0/", "Songkick API: keys no longer issued to new non-commercial projects")):
    def _mk(n=_n, k=_k):
        def fn(ctx: EvCtx):
            if not os.environ.get(k):
                ctx.status = "needs_key"
                ctx.notes.append(f"{k} secret not set")
                return
            ctx.status = "skipped"
            ctx.notes.append("key present but collector not built in this run")
        fn.__name__ = n
        return fn
    source(_n, "api", url=_u, tier="3", key=_k, terms=_terms, method="api")(_mk())


# ---------------------------------------------------------------- NYC government (Socrata) --
# Both datasets are read through the public Socrata API (no key). Neither is music-only, so each row goes through the
# same scope rules (M1-M10) as every other source; rows whose title has no music word are not even offered.
GOV_MUSIC_RX = re.compile(r"\b(concerts?|music|musical|jazz|band|orchestra|symphon\w*|choir|chorus|choral|gospel|salsa|"
                          r"recital|opera|dj|hip.?hop|reggae|soca|steel ?pan|bluegrass|folk|quartet|trio|ensemble|"
                          r"singers?|songs?|live sounds?|summerstage|bandshell)\b", re.I)


def _socrata(ctx: EvCtx, dataset: str, where: str, page: int = 5000):
    off = 0
    while not ctx.out_of_time():
        for attempt in range(4):                   # Socrata answers 5xx now and then: back off and retry
            p = ctx.get(f"https://data.cityofnewyork.us/resource/{dataset}.json", raise_blocked=False, max_age_h=12,
                        params={"$where": where, "$limit": page, "$offset": off, "$order": ":id"})
            if p.ok or not (p.status >= 500 or p.status == -1):
                break
            import time
            time.sleep(30 * (attempt + 1))
        if not p.ok:
            ctx.notes.append(f"{dataset} offset {off} -> {p.status}")
            return
        rows = p.json()
        yield from rows
        if len(rows) < page:
            return
        off += page


def _pick(r: dict, *keys):
    for k in keys:
        v = r.get(k)
        if isinstance(v, dict):
            v = v.get("url") or v.get("human_address")
        if v not in (None, ""):
            return v
    return None


@source("nyc_permitted_events", "gov", url="https://data.cityofnewyork.us/d/tvpp-9vvx", tier="1",
        found_how="Waverly (2026-12-05): government permits with future dates",
        method="api (Socrata, NYC Permitted Event Information: CECM/SAPO/Parks permits, next ~12 months; "
               "rows from today on whose event name has a music word)")
def nyc_permitted_events(ctx: EvCtx):
    where = f"start_date_time >= '{TODAY.isoformat()}T00:00:00'"
    for r in _socrata(ctx, "tvpp-9vvx", where):
        name = r.get("event_name") or ""
        if not GOV_MUSIC_RX.search(name):
            ctx.bump("dropped_no_music_word")
            continue
        loc = (r.get("event_location") or "").strip() or None
        ev = {"source_event_id": f"{r.get('event_id')}|{r.get('start_date_time')}",
              "source_url": "https://data.cityofnewyork.us/d/tvpp-9vvx", "fetch_method": "api", "title": name,
              "start": r.get("start_date_time"), "end": r.get("end_date_time"), "category": r.get("event_type"),
              "free": None, "extras": {"agency": r.get("event_agency"), "permit_id": r.get("event_id"),
                                       "street_closure": r.get("street_closure_type"),
                                       "community_board": r.get("community_board")}}
        venue = {"name": loc, "address_raw": loc, "borough": r.get("event_borough"), "city": "New York"}
        ctx.add(ev, [], venue)


@source("nycgovparks_events", "gov", url="https://data.cityofnewyork.us/d/w3wp-dpdi", tier="1",
        found_how="Waverly (2026-12-05): government event data",
        method="api (Socrata, NYC Parks public events, next ~14 days; rows whose title or categories have a music word)")
def nycgovparks_events(ctx: EvCtx):
    for r in _socrata(ctx, "w3wp-dpdi", "1=1"):
        title = _pick(r, "title", "event_name", "name") or ""
        cats = _pick(r, "categories", "category", "event_category") or ""
        if not GOV_MUSIC_RX.search(f"{title} {cats}"):
            ctx.bump("dropped_no_music_word")
            continue
        url = _pick(r, "url", "link")
        d = _pick(r, "startdate", "start_date", "date", "start_date_time", "event_date")
        m = re.search(r"/events/(\d{4})/(\d\d)/(\d\d)/", str(url or ""))
        if not d and m:                            # the dataset's event pages carry the date in the path
            d = "-".join(m.groups())
        t = _pick(r, "starttime", "start_time")
        start = f"{str(d)[:10]}T{t}" if d and t and re.fullmatch(r"\d{1,2}:\d\d(:\d\d)?", str(t)) else d
        ev = {"source_event_id": url or f"{title}|{start}|{_pick(r, 'location_name', 'locationname', 'location')}",
              "source_url": url or "https://data.cityofnewyork.us/d/w3wp-dpdi", "fetch_method": "api", "title": title,
              "start": start, "end": _pick(r, "enddate", "end_date"), "category": cats, "free": True,
              "description": _pick(r, "description", "snippet"),
              "extras": {"parks_categories": cats, "park_id": _pick(r, "park_id", "parkid", "gispropnum")}}
        loc = _pick(r, "location_name", "locationname", "location", "park_name", "parknames")
        venue = {"name": loc if isinstance(loc, str) else None, "address_raw": _pick(r, "address", "street_address"),
                 "borough": _pick(r, "borough"), "zip": _pick(r, "zip", "zipcode"),
                 "lat": _pick(r, "lat", "latitude"), "lon": _pick(r, "lon", "lng", "longitude"), "city": "New York"}
        ctx.add(ev, [], venue)
