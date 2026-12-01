"""Per-PLATFORM event fetchers for venue sites that don't expose JSON-LD directly.

Each handler takes (fetcher, page_url, html) and returns RawEvent dicts in the
same shape as parsers.jsonld_events. Add a platform here once and every venue
using it is covered.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup

from ..fetch import Fetcher
from .parsers import excerpt, jsonld_events, next_data, price_from_text


def _base(**kw) -> dict:
    d = {"parser": None, "title": None, "start": None, "end": None, "doors": None, "status": None,
         "artists": [], "description_excerpt": None, "event_url": None, "venue_name": None,
         "venue_url": None, "venue_address": {}, "ticket_url": None}
    d.update(kw)
    return d


def squarespace(f: Fetcher, url: str, html: str) -> list[dict]:
    """Squarespace event collections expose ?format=json publicly."""
    p = f.get(url.split("?")[0] + "?format=json", max_age_h=12)
    if not p.ok or not p.body.lstrip().startswith("{"):
        return []
    data = p.json()
    items = data.get("upcoming") or data.get("items") or []
    out = []
    for it in items:
        if "startDate" not in it:
            continue
        ts = lambda ms: datetime.fromtimestamp(ms / 1000, tz=timezone.utc).isoformat() if ms else None
        body = it.get("body") or it.get("excerpt") or ""
        ev = _base(parser="squarespace", title=it.get("title"), start=ts(it.get("startDate")), end=ts(it.get("endDate")),
                   description_excerpt=excerpt(body), event_url=urljoin(url, it.get("fullUrl") or ""),
                   source_url=url)
        ev.update(price_from_text(excerpt(body, 5000) or ""))
        out.append(ev)
    return out


def eventbrite_org(f: Fetcher, url: str, html: str) -> list[dict]:
    """Follow embedded Eventbrite organizer / event links; their pages carry JSON-LD."""
    links = sorted(set(re.findall(r"https://www\.eventbrite\.com/(?:o|e)/[A-Za-z0-9\-_/]+", html)))[:15]
    out = []
    for l in links:
        p = f.get(l, max_age_h=12)
        if p.ok:
            for e in jsonld_events(p.body, l):
                e["parser"] = "eventbrite"
                out.append(e)
    return out


def dice(f: Fetcher, url: str, html: str) -> list[dict]:
    """Dice widget/venue links -> dice.fm venue or event pages (JSON-LD / __NEXT_DATA__)."""
    links = sorted(set(re.findall(r"https://dice\.fm/(?:venue|event)/[A-Za-z0-9\-_]+", html)))[:25]
    out = []
    for l in links:
        p = f.get(l, max_age_h=12)
        if not p.ok:
            continue
        evs = jsonld_events(p.body, l)
        if not evs:
            from ..sources.leads import nextjs_events
            evs = nextjs_events(next_data(p.body) or {}, l)
        for e in evs:
            e["parser"] = "dice"
        out += evs
    return out


def tixr(f: Fetcher, url: str, html: str) -> list[dict]:
    links = sorted(set(re.findall(r"https://(?:www\.)?tixr\.com/groups/[A-Za-z0-9\-_]+", html)))[:3]
    out = []
    for l in links:
        p = f.get(l, max_age_h=12)
        if p.ok:
            for e in jsonld_events(p.body, l):
                e["parser"] = "tixr"; out.append(e)
    return out


def seetickets(f: Fetcher, url: str, html: str) -> list[dict]:
    """SeeTickets white-label listing pages (HTML cards)."""
    links = sorted(set(re.findall(r"https://wl\.seetickets\.us/[A-Za-z0-9\-_/?=&]+", html)))[:3]
    out = []
    for l in links:
        p = f.get(l, max_age_h=12)
        if not p.ok:
            continue
        out += [dict(e, parser="seetickets") for e in jsonld_events(p.body, l)]
        soup = BeautifulSoup(p.body, "lxml")
        for card in soup.select(".seetickets-list-event-container, .event-info-block"):
            title = card.select_one(".title, .event-title, h3")
            date = card.select_one(".date, .event-date")
            time_ = card.select_one(".see-showtime, .showtime, .doortime-showtime")
            a = card.find("a", href=True)
            if title and date:
                ev = _base(parser="seetickets", title=title.get_text(" ", strip=True),
                           start=f"{date.get_text(' ', strip=True)} {time_.get_text(' ', strip=True) if time_ else ''}".strip(),
                           event_url=urljoin(l, a["href"]) if a else l, ticket_url=urljoin(l, a["href"]) if a else None,
                           source_url=l)
                ev.update(price_from_text(card.get_text(" ", strip=True)))
                out.append(ev)
    return out


def ticketweb(f: Fetcher, url: str, html: str) -> list[dict]:
    links = sorted(set(re.findall(r"https://www\.ticketweb\.com/venue/[A-Za-z0-9\-_/]+", html)))[:2]
    out = []
    for l in links:
        p = f.get(l, max_age_h=12)
        if p.ok:
            out += [dict(e, parser="ticketweb") for e in jsonld_events(p.body, l)]
    return out


HANDLERS = {"squarespace": squarespace, "eventbrite": eventbrite_org, "dice": dice, "tixr": tixr,
            "seetickets": seetickets, "ticketweb": ticketweb}


def tw_wordpress(f: Fetcher, url: str, html: str) -> list[dict]:
    """Ticketing WordPress plugin with `tw-*` markup (Mercury East / many indie venues)."""
    soup = BeautifulSoup(html, "lxml")
    out = []
    for sec in soup.select(".tw-section"):
        t = lambda sel: (sec.select_one(sel).get_text(" ", strip=True) if sec.select_one(sel) else None)
        name, day, tm = t(".tw-name"), t(".tw-event-date"), t(".tw-event-time")
        if not (name and day):
            continue
        day = re.sub(r"(\w{3}) (\w{3}), (\d{1,2}) (\d{4})", r"\1 \2 \3 \4", day)  # "Tue Dec, 1 2026"
        venue = None
        for v in sec.select(".tw-venue-name"):
            if "tw-venue-address" not in v.get("class", []):
                venue = v.get_text(" ", strip=True); break
        addr = t(".tw-venue-address")
        link = sec.select_one(".tw-name a")
        tix = sec.select_one("a.ticket-link, .tw-btn-container a, a[href*='ticketmaster.com']")
        doors = re.search(r"doors?\s*:?\s*(\d{1,2}(?::\d{2})?\s*[ap]m)", sec.get_text(" ", strip=True), re.I)
        ev = _base(parser="tw_wordpress", title=name, start=f"{day} {tm or ''}".strip(),
                   event_url=urljoin(url, link["href"]) if link else url,
                   ticket_url=tix["href"] if tix else None, venue_name=venue,
                   venue_address={"full": re.sub(r"\s+", " ", addr) if addr else None}, source_url=url,
                   doors_text=doors.group(1) if doors else None,
                   artists=[a.strip() for a in re.split(r",\s*", name) if a.strip()] if "," in name else [])
        ev.update(price_from_text(t(".tw-price") or ""))
        st = sec.get_text(" ", strip=True).lower()
        if "cancelled" in st or "canceled" in st:
            ev["status"] = "cancelled"
        elif "postponed" in st:
            ev["status"] = "postponed"
        out.append(ev)
    return out


def wp_featured_cards(f: Fetcher, url: str, html: str) -> list[dict]:
    """Common WordPress theme cards: <p class=event-date>Tue, Dec 1 - Doors: 7:00 PM</p><h5><a>Title</a></h5> (Drom style)."""
    soup = BeautifulSoup(html, "lxml")
    out = []
    for p in soup.select("p.event-date"):
        box = p.parent
        a = box.select_one("h5 a, h4 a, h3 a, .featured-title a")
        if not a:
            continue
        txt = p.get_text(" ", strip=True)
        m = re.match(r"(\w{3},?\s+\w{3}\s+\d{1,2})(?:\s*-\s*(?:doors:?)?\s*(\d{1,2}:\d{2}\s*[AP]M))?", txt, re.I)
        if not m:
            continue
        ev = _base(parser="wp_featured_cards", title=a.get_text(" ", strip=True), start=f"{m.group(1)} {m.group(2) or ''}".strip(),
                   event_url=urljoin(url, a["href"]), source_url=url,
                   description_excerpt=excerpt(box.select_one(".event-text").get_text(" ", strip=True)) if box.select_one(".event-text") else None)
        if m.group(2) and "door" in txt.lower():
            ev["doors"] = None; ev["doors_text"] = m.group(2)
        tix = box.find("a", string=re.compile("ticket", re.I))
        ev["ticket_url"] = tix["href"] if tix else None
        out.append(ev)
    return out


HANDLERS.update({"tw_wordpress": tw_wordpress, "wp_featured_cards": wp_featured_cards})


VP_PUBLIC = """query ($accountIds: [Int!]!, $startDate: String!, $endDate: String, $search: String, $searchScope: String, $limit: Int) {
  publicEvents(accountIds: $accountIds, startDate: $startDate, endDate: $endDate, search: $search, searchScope: $searchScope, limit: $limit) {
    id name date doorTime startTime endTime minimumAge status ticketsUrl announceArtists { name } venue { name }
  }
}"""
VP_QUERY = """query ($accountIds: [Int!]!, $startDate: String!, $endDate: String, $search: String, $searchScope: String, $limit: Int, $page: Int) {
  paginatedEvents(arguments: {accountIds: $accountIds, startDate: $startDate, endDate: $endDate, search: $search, searchScope: $searchScope, limit: $limit, page: $page}) {
    collection { id name date doorTime startTime endTime minimumAge status ticketsUrl
                 announceArtists { name } venue { name } }
    metadata { currentPage totalPages }
  }
}"""
VP_ERRORS: list = []


def venuepilot(f: Fetcher, url: str, html: str) -> list[dict]:
    """VenuePilot widget -> its public GraphQL (the same call the widget makes in the browser)."""
    from datetime import date
    ids = sorted({int(x) for x in re.findall(r"accountIds\s*:\s*\[(\d+)", html)})
    out = []
    for acc in ids:
        for page in range(1, 6):
            from datetime import timedelta
            payload = {"query": VP_QUERY, "variables": {"accountIds": [acc], "startDate": date.today().isoformat(),
                                                        "endDate": (date.today() + timedelta(days=60)).isoformat(),
                                                        "search": "", "searchScope": "", "limit": 50, "page": page}}
            p = f.post_json("https://www.venuepilot.co/graphql", payload)
            if not p.ok:
                VP_ERRORS.append({"account": acc, "status": p.status, "body": p.body[:300]}); break
            data = json.loads(p.body)
            if data.get("errors"):
                VP_ERRORS.append({"account": acc, "errors": data["errors"][:3]}); break
            pe = (data.get("data") or {}).get("paginatedEvents") or {}
            coll = pe.get("collection", [])
            if not coll and page == 1:  # widget's other query
                v2 = dict(payload["variables"]); v2.pop("page"); v2["limit"] = 200
                p2 = f.post_json("https://www.venuepilot.co/graphql", {"query": VP_PUBLIC, "variables": v2})
                d2 = json.loads(p2.body) if p2.ok else {}
                if d2.get("errors"):
                    VP_ERRORS.append({"account": acc, "errors": d2["errors"][:3]})
                coll = (d2.get("data") or {}).get("publicEvents") or []
                pe = {}
                VP_ERRORS.append({"account": acc, "note": f"paginated empty; publicEvents returned {len(coll)}"})
            for e in coll:
                day = e.get("date")
                st = e.get("startTime") or e.get("doorTime")
                ev = _base(parser="venuepilot", title=e.get("name"), start=f"{day} {st or ''}".strip(),
                           end=f"{day} {e['endTime']}" if e.get("endTime") else None,
                           doors_text=e.get("doorTime"), ticket_url=e.get("ticketsUrl"),
                           artists=[a["name"] for a in e.get("announceArtists") or [] if a.get("name")],
                           venue_name=(e.get("venue") or {}).get("name"), source_url=url,
                           event_url=e.get("ticketsUrl") or url,
                           age_restriction=f"{e['minimumAge']}+" if e.get("minimumAge") else None,
                           status="cancelled" if str(e.get("status", "")).lower() in ("cancelled", "canceled") else None)
                out.append(ev)
            meta = pe.get("metadata") or {}
            if not meta or meta.get("currentPage", 1) >= meta.get("totalPages", 1):
                break
    return out


HANDLERS["venuepilot"] = venuepilot
