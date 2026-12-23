"""See Tickets white-label venue pages (wl.seetickets.us/<Key>) — genre round 2026-12-23 (Baby's All Right, TV Eye,
Crown Hill Theatre and others that sell through See Tickets).

List: div.search-event cards ('Buy tickets for <name> on January 02 2027' gives the date with its year, the link
/event/<slug>/<id>); further pages are the pagination's wafform.aspx links (_lfv=12, 24, ...), followed until the
cards pass the window. Event page: its JSON-LD Event (startDate = show time, offers.lowPrice / highPrice with
fees, performer[] in billing order), the hero's 'Doors:' time, the age from the page's description or ticket
type ('21+', 'All Ages'), 'sold out' in the hero.
v2: JSON-LD of any *Event type (TV Eye pages say MusicEvent); a sold-out page ('Tickets are not available' with a
waitlist) has no JSON-LD: its hero gives the time and the row is marked sold out; a page in See Tickets' newer app
layout gives a list-only row (card date and title, no time) unless it runs over several days (a festival pass).
v3 (checkers 2026-12-23): age from the page's Details text first (then the meta description, then ticket types);
the lineup falls back to the Talent section (h5/p.talent-list, split on ' / ') when the JSON-LD has none; an event
link that lands on dice.fm is read as a DICE event (`dice_venue` rules: start = doors); opt-in `exclude_ticket_rx`
drops events whose ticket types match (film passes at event spaces).
v4: a DICE page is known by its __NEXT_DATA__ event (the redirect does not show in the final URL); the ticket-type
filter reads the whole page text; opt-in `lineup_from_title: true` splits a title like 'A, B & C' or 'Series #2 - A,
B + More' into names when the page gives no lineup ('special guest(s)', 'more', 'surprise headliner' left out).
v5: such a DICE page is known by its canonical dice.fm/event link, and its event is read from pageProps.event or
the page's initialState.event (with its lineup), as `dice_venue` does.
v6: a venue's See Tickets list can hold shows it presents elsewhere (Baby's All Right presents at Woodhaven House):
the JSON-LD location (or the page's Location box) is kept in extras, and opt-in `location_rx` drops events whose
location does not match it.
Config: `wl_key` (e.g. BabysAllRightBrooklyn); optional `max_pages` (default 12).
"""
from __future__ import annotations

import html as _html
import json
import re
from datetime import datetime

from bs4 import BeautifulSoup

from ..extract import WINDOW_END, WINDOW_START

VERSION = 6
BASE = "https://wl.seetickets.us"


def cards(body: str) -> list[dict]:
    soup = BeautifulSoup(body, "lxml")
    out = []
    for c in soup.select("div.search-event"):
        a = c.select_one("a[aria-label][href*='/event/']")
        if not a:
            continue
        m = re.search(r" on ([A-Z][a-z]+ \d{1,2} \d{4})\s*$", a["aria-label"])
        if not m:
            continue
        d = datetime.strptime(m.group(1), "%B %d %Y").date()
        nm = c.select_one(".event-name")
        out.append({"date": d.isoformat(), "url": BASE + a["href"] if a["href"].startswith("/") else a["href"],
                    "title": nm.get_text(" ", strip=True) if nm else None,
                    "id": (re.search(r"/event/[^/]+/(\d+)", a["href"]) or [None, None])[1]})
    return out


def age_of(body: str) -> str | None:
    soup = BeautifulSoup(body, "lxml")
    det = soup.select_one("div.event-details")
    am = re.search(r"\ball[ -]ages\b|\b(1[68]|21)\s*\+", det.get_text(" ", strip=True) if det else "", re.I)
    return None if not am else ("all ages" if am.group(0).lower().startswith("all") else am.group(1) + "+")


def _money(v):
    m = re.search(r"\d[\d,]*(?:\.\d+)?", str(v or ""))
    return float(m.group(0).replace(",", "")) if m else None


def event(body: str, card: dict, url: str, fetched_at: str | None) -> dict | None:
    soup = BeautifulSoup(body, "lxml")
    ev = None
    for s in soup.find_all("script", type="application/ld+json"):
        try:
            j = json.loads(s.string or "")
        except Exception:   # noqa: BLE001
            continue
        if isinstance(j, dict) and str(j.get("@type") or "").endswith("Event"):
            ev = j
            break
    hero = soup.select_one("section.event-hero")
    htxt = hero.get_text(" ", strip=True) if hero else ""
    title = (soup.select_one(".event-hero__title") or {}).get_text(" ", strip=True) if soup.select_one(".event-hero__title") else None
    start = (ev or {}).get("startDate")
    if not start:
        t = soup.select_one("time[datetime]")
        start = t["datetime"] if t else None
    soldout = bool(re.search(r"tickets are not available", body, re.I) and re.search(r"join waitlist", body, re.I))
    if not start:
        m = re.search(r'"startDate"\s*:\s*"(\d{4}-\d\d-\d\dT\d\d:\d\d)', body)
        start = m.group(1) if m else None
    if not start:
        if re.search(r"\d{4}\s*-\s*[A-Z][a-z]{2},\s*[A-Z][a-z]{2}\s+\d{1,2},\s*\d{4}", soup.get_text(" ", strip=True)):
            return {"skip": "runs over several days"}
        return {"title": card.get("title") or "", "date": card["date"], "start": None, "age_text": age_of(body), "event_url": url.split("?")[0],
                "ticket_url": url.split("?")[0], "ticket_platform": "seetickets", "source_event_id": card.get("id"),
                "status_text": "sold out" if soldout else None, "source_url": url, "fetched_at": fetched_at,
                "performers": [], "extras": {"seetickets_list_only": True}}
    off = (ev or {}).get("offers") or {}
    lo, hi = _money(off.get("lowPrice")), _money(off.get("highPrice"))
    dm = re.search(r"Doors:\s*(\d{1,2}(?::\d\d)?\s*[AP]M)", htxt, re.I)
    det = soup.select_one("div.event-details")
    dtxt = det.get_text(" ", strip=True) if det else ""
    meta = soup.find("meta", attrs={"name": "description"})
    mtxt = _html.unescape(meta.get("content") or "") if meta else ""
    ttxt = " ".join(x.get_text(" ", strip=True) for x in soup.select(".ticket-type"))
    age = None
    for src in (dtxt, mtxt, ttxt):
        am = re.search(r"\ball[ -]ages\b|\b(1[68]|21)\s*\+", src, re.I)
        if am:
            age = "all ages" if am.group(0).lower().startswith("all") else am.group(1) + "+"
            break
    loc = ((ev or {}).get("location") or {}).get("name") if isinstance((ev or {}).get("location"), dict) else None
    if not loc:
        lb = soup.select_one(".event-page-location h5")
        loc = lb.get_text(" ", strip=True) if lb else None
    perfs = [p.get("name") for p in ((ev or {}).get("performer") or []) if isinstance(p, dict) and p.get("name")]
    basis = "platform_lineup"
    if not perfs:
        for t in soup.select("#talent .talent-list"):
            for nm in re.split(r"\s+/\s+", t.get_text(" ", strip=True)):
                if nm and nm not in perfs:
                    perfs.append(nm)
        basis = "page_lineup"
    return {"title": _html.unescape(title or (ev or {}).get("name") or card.get("title") or ""), "start": start,
            "date": start[:10], "doors_text": dm.group(1) if dm else None,
            "price_min": lo, "price_max": hi if hi is not None else lo,
            "price_text": (f"${lo:.2f}" + (f" - ${hi:.2f}" if hi and hi != lo else "") + " (See Tickets, fees included)") if lo else None,
            "currency": off.get("priceCurrency") or "USD",
            "age_text": age, "status_text": "sold out" if (soldout or re.search(r"\bsold\s*out\b", htxt, re.I)) else None,
            "performers": [{"name": _html.unescape(n), "name_basis": basis, "role": "headliner" if i == 0 else "support"}
                           for i, n in enumerate(perfs)],
            "event_url": url.split("?")[0], "ticket_url": url.split("?")[0], "ticket_platform": "seetickets",
            "source_event_id": card.get("id"), "source_url": url, "fetched_at": fetched_at,
            "description": mtxt or None, "extras": {"seetickets_location": loc}}


def _is_dice(body: str) -> bool:
    return bool(re.search(r'rel="canonical" href="https://dice\.fm/event/', body or ""))


SKIP_NAME = re.compile(r"^(?:\+\s*)?(?:more|special guests?|surprise (?:headliner|guests?)|tba|tbd|and more|\+ more|friends)$", re.I)


def title_lineup(title: str) -> list[str]:
    t = re.split(r"\s+-\s+", title, maxsplit=1)[-1] if re.search(r"#\d+\s+-\s+", title) else title
    out = []
    for nm in re.split(r"\s*,\s*|\s+\+\s+|\s+&\s+(?=special|more\b)|\s+&\s+(?=[A-Z][A-Z])", t):
        nm = nm.strip(" +")
        if nm and not SKIP_NAME.match(nm) and len(nm) < 60:
            out.append(nm)
    return out


def _pp_keys(body: str) -> str:
    from . import dice_venue as dv
    nd = dv.next_data(body) or {}
    pp = (nd.get("props") or {}).get("pageProps") or {}
    st = pp.get("initialState")
    if isinstance(st, str):
        try:
            st = json.loads(st)
        except ValueError:
            pass
    sub = st.get("event") if isinstance(st, dict) else None
    return (str(sorted(pp.keys())) + " initialState:" + (str(sorted(st.keys())) if isinstance(st, dict) else type(st).__name__)
            + " event:" + (str(sorted(sub.keys()))[:300] if isinstance(sub, dict) else type(sub).__name__))[:900]


def _find_perm(o, perm: str, depth: int = 0):
    """The dict in a DICE page's data whose perm_name (or url) is this event's."""
    if depth > 12:
        return None
    if isinstance(o, dict):
        if (o.get("perm_name") == perm or str(o.get("url") or "").endswith(perm)) and (o.get("dates") or o.get("date")):
            return o
        for v in o.values():
            r = _find_perm(v, perm, depth + 1)
            if r:
                return r
    elif isinstance(o, list):
        for v in o:
            r = _find_perm(v, perm, depth + 1)
            if r:
                return r
    return None


def _dice(q, card: dict) -> dict | None:
    """A See Tickets link that serves a DICE event page: read it as `dice_venue` reads DICE event pages."""
    import json as _json
    from . import dice_venue as dv
    nd = dv.next_data(q.body) or {}
    pp = (nd.get("props") or {}).get("pageProps") or {}
    st = pp.get("initialState")
    if isinstance(st, str):
        try:
            st = _json.loads(st)
        except ValueError:
            st = None
    se = st.get("event") if isinstance(st, dict) else None
    ev = pp.get("event") or pp.get("eventData") or (se.get("event") if isinstance(se, dict) and isinstance(se.get("event"), dict) else None)
    if not isinstance(ev, dict):
        m = re.search(r'rel="canonical" href="https://dice\.fm/event/([^"?]+)', q.body or "")
        ev = (_find_perm(st, m.group(1)) or _find_perm(pp, m.group(1))) if m else None
    if not isinstance(ev, dict):
        return None
    if isinstance(st, dict) and isinstance((st.get("event") or {}).get("lineup"), list):
        ev = {**ev, "_lineup_list": st["event"]["lineup"]}
    it = dv.item_of(ev, ev, q.url, q.fetched_at)
    if it:
        it["source_event_id"] = card.get("id")
        it.setdefault("extras", {})["seetickets_to_dice"] = True
    return it


def collect(ctx, cfg: dict) -> list[dict]:
    key = cfg["wl_key"]
    p = ctx.get(f"{BASE}/{key}")
    if not p.ok:
        ctx.stats["errors"].append(f"seetickets_wl: {p.status} {key}")
        return []
    allc = cards(p.body)
    links = sorted({int(m.group(2)): _html.unescape(m.group(1)) for m in
                    re.finditer(r'href="(/wafform\.aspx\?[^"]*?_lfv=(\d+)[^"]*)"', p.body)}.items())
    done = {0}
    for lfv, href in links[: int(cfg.get("max_pages", 12))]:
        if lfv in done or (allc and max(c["date"] for c in allc) > WINDOW_END.isoformat()):
            continue
        done.add(lfv)
        q = ctx.get(BASE + href)
        if q.ok:
            allc += cards(q.body)
            for m in re.finditer(r'href="(/wafform\.aspx\?[^"]*?_lfv=(\d+)[^"]*)"', q.body):  # later page links
                n = int(m.group(2))
                if n not in done and all(n != x for x, _ in links):
                    links.append((n, _html.unescape(m.group(1))))
    seen, items = set(), []
    for c in allc:
        if c["id"] in seen or not (WINDOW_START.isoformat() <= c["date"] <= WINDOW_END.isoformat()):
            continue
        seen.add(c["id"])
        q = ctx.get(c["url"])
        if q.ok and ("dice.fm" in (q.url or "") or _is_dice(q.body)):
            it = _dice(q, c)
            if it is None:     # DICE data not found: keep the show from the list, with no time
                ctx.stats.setdefault("notes", []).append("seetickets_wl: dice page keys " + _pp_keys(q.body))
                it = {"title": c.get("title") or "", "date": c["date"], "start": None, "event_url": c["url"].split("?")[0],
                      "ticket_url": c["url"].split("?")[0], "ticket_platform": "dice", "source_event_id": c.get("id"),
                      "source_url": c["url"], "fetched_at": q.fetched_at, "performers": [], "extras": {"seetickets_list_only": True}}
        else:
            it = event(q.body, c, c["url"], q.fetched_at) if q.ok else None
        if it and cfg.get("exclude_ticket_rx") and q.ok:
            tt = BeautifulSoup(q.body, "lxml").get_text(" ", strip=True)
            if re.search(cfg["exclude_ticket_rx"], tt, re.I):
                ctx.stats.setdefault("notes", []).append(f"seetickets_wl: dropped by ticket types {c['url'][:90]}")
                continue
        if it is None:
            ctx.stats["errors"].append(f"seetickets_wl: event page not read {c['url'][:90]}")
            continue
        if it.get("skip"):
            ctx.stats.setdefault("notes", []).append(f"seetickets_wl: skipped ({it['skip']}) {c['url'][:90]}")
            continue
        if (cfg.get("lineup_from_title") and not it.get("performers") and it.get("title")
                and re.search(r",|\s\+\s", it["title"])):     # a one-name title (a party, a series) gives no lineup
            it["performers"] = [{"name": n, "name_basis": "title_split", "role": "unknown"} for n in title_lineup(it["title"])]
        items.append(it)
    return items
