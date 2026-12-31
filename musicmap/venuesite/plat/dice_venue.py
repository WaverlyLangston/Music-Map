"""DICE venue pages (dice.fm/venue/<slug>) — tier 2, group B's first collector (round 2, 2026-12-12).

The venue page is a Next.js page; its __NEXT_DATA__ carries pageProps.profile.sections[]: the 'upcoming' section
lists the venue's events ({id, name, status, dates, venues, price, ...}). Each event's own page
(dice.fm/event/<perm_name or id>) carries the full event in __NEXT_DATA__ (lineup, doors, age, price tiers,
description). Venue websites with a DICE widget show the same DICE events.

Config: `dice_slug` (e.g. 'pianos-showroom-bpxm'), optional `detail: true` (read event pages; default true),
`exclude_title_all` / `include_*` filters as for any source. Shape notes go to the run stats on first runs so the
reader can be tuned without reading pages by hand.
"""
from __future__ import annotations

import json
import re

from ..tagging import set_aside
from ..extract import parse_start
from ..settings import WINDOW_END, WINDOW_START

VERSION = 9
MUSIC_TAGS = {"Gigs", "Gig", "Party", "Parties", "DJ", "Club", "Clubbing", "Festival", "Music"}
NON_MUSIC_TAGS = {"Comedy", "Film", "Food & drink", "Social", "Theatre", "Theater", "Talks", "Talk", "Wellness",
                  "Art", "Arts", "Workshop", "Sport", "Gaming", "Trivia", "Literature", "Dance class"}
BASE = "https://dice.fm"
CARD_PRICE_RX = re.compile(r'href="https://dice\.fm/event/([0-9a-f]{24})[^"]*"[^>]*>[^<]*</a>.{0,600}?EventPrice[^>]*>([^<]*)<', re.S)


def card_prices(html: str) -> dict:
    """v9: the price label on each card of the venue page ('Free', 'From free', 'From $15.00'), by event id."""
    out = {}
    for m in CARD_PRICE_RX.finditer(html or ""):
        out.setdefault(m.group(1), m.group(2).strip())
    return out


ND_RX = re.compile(r'<script id="__NEXT_DATA__" type="application/json"[^>]*>(.*?)</script>', re.S)


def next_data(html: str | None) -> dict | None:
    m = ND_RX.search(html or "")
    if not m:
        return None
    try:
        return json.loads(m.group(1))
    except json.JSONDecodeError:
        return None


def _shape(v, depth=0):
    """Keys and value types only (no values): for the run notes."""
    if depth > 2:
        return type(v).__name__
    if isinstance(v, dict):
        return {k: _shape(x, depth + 1) for k, x in list(v.items())[:40]}
    if isinstance(v, list):
        return [len(v), _shape(v[0], depth + 1)] if v else [0]
    return type(v).__name__


def venue_events(nd: dict) -> list[dict]:
    prof = ((nd or {}).get("props") or {}).get("pageProps", {}).get("profile") or {}
    out = []
    for sec in prof.get("sections") or []:
        if not isinstance(sec, dict):
            continue
        evs = sec.get("events") or [it.get("event") for it in (sec.get("items") or []) if isinstance(it, dict)]
        for e in evs or []:
            if isinstance(e, dict) and e.get("id") and e["id"] not in {x["id"] for x in out}:
                out.append(e)
    return out


def _first(d: dict, *keys):
    for k in keys:
        v = d.get(k) if isinstance(d, dict) else None
        if v not in (None, "", [], {}):
            return v
    return None


def _money(v) -> float | None:
    """DICE amounts are minor units (cents) in integers, or {amount, currency} dicts."""
    if isinstance(v, dict):
        v = _first(v, "amount", "value", "total")
    if isinstance(v, (int, float)):
        return round(v / 100.0, 2) if isinstance(v, int) and v >= 100 else float(v)
    if isinstance(v, str) and re.fullmatch(r"\d+(?:\.\d+)?", v):
        return float(v)
    return None


def _when(e: dict):
    dates = e.get("dates") or {}
    s = _first(dates, "event_start_date", "start_date", "start") or _first(e, "date", "start_date")
    en = _first(dates, "event_end_date", "end_date", "end")
    doors = _first(dates, "doors_open_date", "doors_open", "doors") or next(
        (v.get("doors_open_date") for v in (e.get("venues") or []) if isinstance(v, dict) and v.get("doors_open_date")), None)
    return s, en, doors


def _lineup(ev: dict, title: str = "") -> list[dict]:
    """The event page's own lineup (DICE's artist list), never names split out of the event title. DICE lists the
    acts with an `is_headliner` flag: headliners first (as flagged), then the others in the order the page lists them
    (v7, Waverly 2026-12-23: page order, not reversed). The summary list (top names only) is used when the full one is empty."""
    cands = []
    for key in ("_lineup_list", "summary_lineup", "lineup", "artists"):
        v = ev.get(key)
        if isinstance(v, dict):
            v = _first(v, "top_artists", "artists", "items", "lineup")
        if not isinstance(v, list):
            continue
        out = []
        for a in v:
            nm = (a.get("name") or a.get("details") or a.get("title")) if isinstance(a, dict) else (a if isinstance(a, str) else None)
            # v8: a generic slot label ('Performance', 'Show') is a time, not an act; a section header that names an
            # act (many venues list each act as a timed header) stays an act
            if nm and re.fullmatch(r"\s*(?:performances?|shows?|sets?|live music|music|dj sets?|support|headliners?|lineup|doors? clos(?:e|es|ing)|curfew|ends?|close)\s*", nm, re.I):
                continue
            if not nm or re.search(r"\b(?:doors?|tba|special guests?|start|starts|begins?|signing|set times?|curfew|ends?)\b", nm, re.I):
                continue
            out.append({"name": nm.strip(), "name_basis": "platform_lineup",
                        "headliner_flag": a.get("is_headliner") if isinstance(a, dict) else None,
                        **({"platform_url": f"{BASE}/artist/{a['perm_name']}"} if isinstance(a, dict) and a.get("perm_name") else {})})
        if out:
            cands.append(out)
    if not cands:
        return []
    best = max(cands, key=len)
    flagged = [p for p in best if p.get("headliner_flag")]
    if flagged:
        rest = [p for p in best if not p.get("headliner_flag")]        # v7: page order
        order = [(p, "headliner") for p in flagged] + [(p, "support") for p in rest]
    else:
        # no flag (v5, checker pd2): DICE's list order is not reliably billing or playing order. The event's own name
        # bills the acts in order ('Punkest, Hands First, Nett, Cult Goddess'): order the lineup's names by where the
        # name shows them (never splitting names out of it); the first is the headliner. Names the event name does not
        # show keep the list order after them; with no name in it at all, roles stay unknown.
        t = (title or "").lower()
        pos = {p["name"]: t.find(re.sub(r"^the\s+", "", p["name"].lower())) for p in best}   # 'The Telescreens' ~ 'Telescreens'
        inn = sorted([p for p in best if pos[p["name"]] >= 0], key=lambda p: pos[p["name"]])
        rest = [p for p in best if pos[p["name"]] < 0]
        if inn:
            order = [(p, "headliner" if i == 0 else "support") for i, p in enumerate(inn)] + [(p, "support") for p in rest]
        else:
            order = [(p, "headliner" if len(best) == 1 else "unknown") for p in best]
    out, seen = [], set()
    for p, r in order:                                  # one entry per act ('Andi' listed twice)
        if p["name"].lower() in seen:
            continue
        seen.add(p["name"].lower())
        out.append({k: v for k, v in {**p, "role": r, "act_list": True}.items() if k != "headliner_flag"})
    return out


def event_url(e: dict) -> str | None:
    pn = _first(e, "perm_name", "permName", "slug")
    if pn:
        return f"{BASE}/event/{pn}"
    u = _first(e, "url", "share_url", "social_links")
    if isinstance(u, str) and "dice.fm/event/" in u:
        return u.split("?")[0]
    return f"{BASE}/event/{e['id']}" if e.get("id") else None


def item_of(e: dict, detail: dict | None, source_url: str, fetched_at: str | None) -> dict | None:
    ev = {**e, **(detail or {})}
    s, en, doors = _when(ev)
    d0, t0 = parse_start(s) if s else (None, None)
    if not d0 or not (WINDOW_START <= d0 <= WINDOW_END):
        return None
    pr = ev.get("price") or {}
    lo = _money(_first(pr, "amount_from", "min", "amount") if isinstance(pr, dict) else pr)
    hi = _money(_first(pr, "amount_to", "max") if isinstance(pr, dict) else None)
    tiers = [t for t in (ev.get("ticket_types") or ev.get("tickets") or []) if isinstance(t, dict)]
    tier_prices = sorted({p for p in (_money(_first(t, "price", "total", "face_value")) for t in tiers) if p is not None})
    if tier_prices:
        lo, hi = tier_prices[0], tier_prices[-1]
    status = str(ev.get("status") or "").lower()
    url = event_url(ev)
    age = _first(ev, "age_limit", "age_restriction")
    desc = _first(ev, "about", "description", "summary")
    desc = desc if isinstance(desc, str) else ((ev.get("about") or {}).get("description") if isinstance(ev.get("about"), dict) else None)
    # v5: every DICE page shows 'Doors open <time>' from the venue entry; keep it, also when it equals the start
    # (as for other venues: doors equal to the start are kept when the page states them)
    # v4 (checker pd1): DICE's one time is the doors time when the event's own text says so ('Doors @ 7')
    if not doors and t0 and desc:
        dm = re.search(r"\bdoors?\s*(?:open\s*)?(?:at|@|:)?\s*(\d{1,2})(?::(\d\d))?\s*([ap]\.?m)?", desc, re.I)
        if dm:
            h = int(dm.group(1)) % 12 + (12 if (dm.group(3) or "p").lower().startswith("p") else 0)
            if f"{h:02d}:{dm.group(2) or '00'}" == t0:
                doors = s
    if desc and t0:   # 'Show Begins 7:00 PM' / 'show starts at 8pm': the music start; DICE's time is then doors
        sm = re.search(r"\bshow\s+(?:begins|starts?)\s*(?:at|@)?\s*(\d{1,2})(?::(\d\d))?\s*([ap])\.?m", desc, re.I)
        if sm:
            h = int(sm.group(1)) % 12 + (12 if sm.group(3).lower() == "p" else 0)
            st = f"{h:02d}:{sm.group(2) or '00'}"
            if st > t0:
                doors, s = s, f"{d0.isoformat()}T{st}:00"
    # v8 (checker, Drom 2026-12-23): DICE's lineup can carry timed section headers ('Performance 7:00 PM', 'Show') and
    # timed artists; the earliest such time later than DICE's own time is the start, and DICE's time is then doors.
    # only an act's set time or a header that announces the music ('Performance', 'Show', 'Set') is a start; a timed
    # 'Doors Close' / 'Curfew' / 'End' row is when the night ends (spot check, The Sultan Room 2026-12-23)
    def _start_time(x):
        if not isinstance(x, dict):
            return None
        if x.get("type") == "section_header":
            lab = str(x.get("title") or x.get("name") or "")
            if not re.fullmatch(r"\s*(?:performances?|shows?|sets?|live music|music|showtime|show starts?|music starts?)\s*", lab, re.I):
                return None
            t = x.get("time")
        else:
            t = x.get("performing_time") or x.get("time")
        return t if isinstance(t, str) and re.match(r"\d{4}-\d\d-\d\dT\d\d:\d\d", t) else None
    lt = sorted(t for t in (_start_time(x) for x in (ev.get("_lineup_list") or [])) if t)
    if lt and t0:
        ld, lh = parse_start(lt[0])
        if ld == d0 and lh and lh > t0:
            doors, s = s, lt[0]
    tax = _money((pr or {}).get("sales_tax")) if isinstance(pr, dict) else None
    hl = [h.get("title") for h in ((ev.get("about") or {}).get("highlights") or []) if isinstance(h, dict)
          and h.get("type") == "age_restriction" and h.get("title")]
    if hl and not age:
        am = re.search(r"(\d{1,2})\s*\+|all ages", hl[0], re.I)
        age = (am.group(1) + "+") if am and am.group(1) else ("all ages" if am else None)
    free = None
    if lo == 0:      # a $0 DICE ticket (RSVP / 'From free')
        lo = None
        hi = hi if hi else None
        if not hi:   # v7 (Waverly 2026-12-23, replaces checker rule pd1): the page says 'Free' -> free: true
            free = True
    return {"title": (ev.get("name") or "").strip(), "start": s, "date": d0.isoformat(),
            "end": None, "doors": doors, "event_url": url, "ticket_url": url, "ticket_platform": "dice",
            "source_event_id": str(ev.get("id")),
            "price_min": lo, "price_max": hi if hi is not None else lo,
            # DICE shows all-in prices (fees included). v7: a $0-only DICE ticket is marked free (the page says 'Free');
            # 'From free' with paid tiers keeps free empty. Start: DICE shows only doors, so start = the doors time
            # (Waverly 2026-12-23)
            "price_text": ((f"${lo:.2f}" + (f" - ${hi:.2f}" if hi and hi != lo else "")) + " (DICE, fees included)") if lo else None,
            "free": free, "currency": (pr.get("currency") if isinstance(pr, dict) else None) or "USD",
            "status_text": "sold out" if "sold" in status else ("cancelled" if "cancel" in status else None),
            "age_text": str(age) if age else None,
            "performers": _lineup(ev, ev.get("name") or ""),
            "description": desc,
            "source_url": source_url, "fetched_at": fetched_at,
            "extras": {k: v for k, v in {"dice_status": status or None,
                                         "dice_tags": [t.get("title") or t.get("name") for t in ev.get("tags_types") or []
                                                       if isinstance(t, dict)] or None,
                                         "presented_by": ev.get("presented_by") or None,
                                         "dice_free_ticket": True if _money(_first(pr, "amount_from", "amount") if isinstance(pr, dict) else None) == 0 else None,
                                         "low_availability": ev.get("secondary_status") or None,
                                         "door_sales": ev.get("is_ticket_available_at_door"),
                                         "sales_tax": tax,
                                         "promoter": (ev.get("billing_promoter") or {}).get("name") if isinstance(ev.get("billing_promoter"), dict) else None,
                                         "dice_tag": (ev.get("event_tag") or {}).get("name") if isinstance(ev.get("event_tag"), dict) else ev.get("event_tag")}.items() if v}}


def _find_event(st, eid: str, depth: int = 0):
    """The event dict inside the page's serialized store: a dict whose id is this event's id and that has a name."""
    if depth > 6 or st is None:
        return None
    if isinstance(st, dict):
        if str(st.get("id")) == eid and st.get("name"):
            return st
        for v in st.values():
            r = _find_event(v, eid, depth + 1)
            if r:
                return r
    elif isinstance(st, list):
        for v in st[:200]:
            r = _find_event(v, eid, depth + 1)
            if r:
                return r
    return None


def collect(ctx, cfg: dict) -> list[dict]:
    url = f"{BASE}/venue/{cfg['dice_slug']}"
    p = ctx.get(url, max_age_h=6)
    if not p.ok:
        ctx.stats["errors"].append(f"dice_venue: {p.status} {url}")
        return []
    nd = next_data(p.body)
    evs = venue_events(nd)
    notes = ctx.stats.setdefault("notes", [])
    notes.append(f"dice venue events: {len(evs)}")
    prof = ((nd or {}).get("props") or {}).get("pageProps", {}).get("profile") or {}
    for sec in prof.get("sections") or []:
        if isinstance(sec, dict):
            notes.append("dice section: " + json.dumps({k: (v if k in ("key", "load_more", "section_hash", "action",
                                                                       "section_type", "title") else _shape(v))
                                                        for k, v in sec.items()})[:600])
    for sec in prof.get("sections") or []:
        if isinstance(sec, dict) and sec.get("load_more") and evs:
            last = max((parse_start(_when(e)[0])[0] for e in evs if _when(e)[0]), default=None)
            if last and last <= WINDOW_END:
                ctx.stats["errors"].append(f"dice_venue: list cut at {len(evs)} events before the window ends ({last})")
    if not evs:
        notes.append("dice venue page: " + json.dumps(_shape((nd or {}).get("props", {}).get("pageProps", {})))[:800])
    items, shaped = [], False
    cards = card_prices(p.body)
    for e in evs:
        s, _, _ = _when(e)
        d0, _ = parse_start(s) if s else (None, None)
        if d0 and not (WINDOW_START <= d0 <= WINDOW_END):
            continue
        detail = None
        if cfg.get("detail", True):
            eu = event_url(e)
            q = ctx.get(eu, max_age_h=24) if eu else None
            if q is not None and q.ok:
                dn = next_data(q.body) or {}
                pp = (dn.get("props") or {}).get("pageProps") or {}
                st = pp.get("initialState")
                if isinstance(st, str):
                    try:
                        st = json.loads(st)
                    except json.JSONDecodeError:
                        st = None
                detail = pp.get("event") or pp.get("eventData") or _find_event(st, str(e.get("id")))
                if detail and isinstance(st, dict) and isinstance((st.get("event") or {}).get("lineup"), list):
                    detail = {**detail, "_lineup_list": st["event"]["lineup"]}
                    if not shaped:
                        notes.append("dice lineup list: " + json.dumps(_shape(st["event"]["lineup"]))[:600])
                if not shaped and isinstance(st, dict):
                    notes.append("dice initialState: " + json.dumps(_shape(st))[:1500])
                    if detail:
                        notes.append("dice event detail: " + json.dumps(_shape(detail))[:2500])
                if not shaped:
                    notes.append("dice event page keys: " + json.dumps(_shape(pp))[:1500])
                    shaped = True
        it = item_of(e, detail, url, p.fetched_at)
        lab = cards.get(str(e.get("id") or ""), "")
        if it and it.get("free") and lab.lower().startswith("from"):
            it["free"] = None   # v9 (checker, Brooklyn Monarch): 'From free' has paid tiers too; only 'Free' is free
        tags = set(((it or {}).get("extras") or {}).get("dice_tags") or [])
        if it and tags and not (tags & MUSIC_TAGS) and tags & NON_MUSIC_TAGS:
            set_aside(it, "dice_tags", ", ".join(sorted(tags & NON_MUSIC_TAGS)))   # comedy / film / food / social / talks
        if it:
            items.append(it)
    return items
