"""schema.org Event JSON-LD -> (ev, performers, venue) dicts for EvCtx.add (full description kept for the private store)."""
from __future__ import annotations

import json
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from ..parsers import _flatten, _iter_jsonld

EVENT_TYPES = {"Event", "MusicEvent", "ComedyEvent", "TheaterEvent", "DanceEvent", "SocialEvent", "Festival",
               "LiteraryEvent", "ScreeningEvent", "EducationEvent", "ChildrensEvent", "VisualArtsEvent", "BusinessEvent"}


def _t(v):
    if v is None:
        return None
    if isinstance(v, dict):
        return v.get("name") or v.get("@id") or v.get("url")
    if isinstance(v, list):
        return _t(v[0]) if v else None
    s = str(v).strip()
    return s or None


def types(n) -> set:
    t = n.get("@type")
    return set(t if isinstance(t, list) else [t]) if t else set()


def nodes(html: str):
    soup = BeautifulSoup(html, "lxml")
    for data in _iter_jsonld(soup):
        for n in _flatten(data):
            if isinstance(n, dict):
                yield n


def events_in(html: str) -> list[dict]:
    """Event nodes, with {"@id": ...}-only references (location, performer, organizer) resolved from the same page."""
    alln = list(nodes(html))
    idx = {n["@id"]: n for n in alln if isinstance(n.get("@id"), str) and len(n) > 2}

    def res(v):
        if isinstance(v, dict) and set(v) <= {"@id", "@type"} and v.get("@id") in idx:
            return idx[v["@id"]]
        if isinstance(v, list):
            return [res(x) for x in v]
        return v
    out = []
    for n in alln:
        if types(n) & EVENT_TYPES:
            n = dict(n)
            for k in ("location", "performer", "organizer", "offers"):
                if k in n:
                    n[k] = res(n[k])
            out.append(n)
    return out


def num(v):
    try:
        return float(str(v).replace("$", "").replace(",", "").strip())
    except (TypeError, ValueError):
        return None


def offers(n) -> dict:
    o = n.get("offers")
    if o is None:
        return {}
    o = o if isinstance(o, list) else [o]
    prices, url, avail, cur, names = [], None, None, None, []
    for x in o:
        if not isinstance(x, dict):
            continue
        for k in ("price", "lowPrice", "highPrice"):
            p = num(x.get(k)) if x.get(k) not in (None, "") else None
            if p is not None:
                prices.append(p)
        url = url or _t(x.get("url"))
        avail = avail or _t(x.get("availability"))
        cur = cur or _t(x.get("priceCurrency"))
        if x.get("name"):
            names.append(str(x["name"])[:60])
    out = {"ticket_url": url, "currency": cur}
    if avail:
        out["status"] = avail.rsplit("/", 1)[-1]
    if prices:
        out.update(price_min=min(prices), price_max=max(prices))
    if names:
        out["offer_names"] = names[:6]
    return out


def place(loc, page_url=None) -> dict:
    if isinstance(loc, list):
        loc = next((l for l in loc if isinstance(l, dict) and l.get("@type") not in ("VirtualLocation",)), loc[0] if loc else {})
    if isinstance(loc, str):
        return {"name": loc}
    if not isinstance(loc, dict):
        return {}
    a = loc.get("address") or {}
    if isinstance(a, list):
        a = a[0] if a else {}
    v = {"name": _t(loc.get("name")), "url": _t(loc.get("url") or loc.get("sameAs")), "id": loc.get("@id") if isinstance(loc.get("@id"), (str, int)) else None}
    if isinstance(a, str):
        v["address_raw"] = a
    elif isinstance(a, dict):
        st, city, reg, z = (_t(a.get(k)) for k in ("streetAddress", "addressLocality", "addressRegion", "postalCode"))
        v.update(street=st, city=city, zip=z,
                 address_raw=", ".join(x for x in (st, city, reg) if x) + (f" {z}" if z else "") or None)
        v["region"] = reg
    g = loc.get("geo") or {}
    if isinstance(g, dict):
        v["lat"], v["lon"] = num(g.get("latitude")), num(g.get("longitude"))
    if loc.get("telephone"):
        v["phone"] = _t(loc.get("telephone"))
    if loc.get("maximumAttendeeCapacity"):
        v["capacity"] = loc.get("maximumAttendeeCapacity")
    same = loc.get("sameAs")
    if isinstance(same, list):
        v["socials"] = [s for s in same if isinstance(s, str)]
    if v.get("url") and page_url:
        v["url"] = urljoin(page_url, v["url"])
    return v


def performers(n, page_url=None) -> list[dict]:
    p = n.get("performer") or n.get("performers") or []
    p = p if isinstance(p, list) else [p]
    out = []
    for x in p:
        if isinstance(x, dict):
            nm = x.get("name")
            same = x.get("sameAs")
            same = same if isinstance(same, list) else ([same] if same else [])
            url = _t(x.get("url"))
            out.append({"name": nm, "url": urljoin(page_url, url) if (url and page_url) else url,
                        "id": x.get("@id") if isinstance(x.get("@id"), str) and not str(x.get("@id")).startswith("http") else None,
                        "socials": [s for s in same if isinstance(s, str)], "genre": x.get("genre"),
                        "bio": x.get("description"), "website": None})
        elif isinstance(x, str) and not re.match(r"https?://", x):
            out.append({"name": x})
    return out


def organizer(n) -> dict:
    o = n.get("organizer")
    if isinstance(o, list):
        o = o[0] if o else None
    if isinstance(o, dict):
        out = {"organizer_name": _t(o.get("name")), "organizer_url": _t(o.get("url"))}
        contacts = []
        if o.get("email"):
            contacts.append({"kind": "email", "value": o["email"], "label": "organizer"})
        if o.get("telephone"):
            contacts.append({"kind": "phone", "value": o["telephone"], "label": "organizer"})
        out["contacts"] = contacts
        return out
    if isinstance(o, str):
        return {"organizer_name": o}
    return {}


def to_ev(n: dict, page_url: str, fetch_method="jsonld") -> tuple[dict, list, dict]:
    o = offers(n)
    org = organizer(n)
    status = _t(n.get("eventStatus"))
    ev = {"source_url": urljoin(page_url, _t(n.get("url")) or page_url), "fetch_method": fetch_method,
          "title": _t(n.get("name")), "start": _t(n.get("startDate")), "end": _t(n.get("endDate")),
          "doors": _t(n.get("doorTime")), "description": n.get("description"),
          "status": ", ".join(x for x in ((status or "").rsplit("/", 1)[-1] or None, o.get("status")) if x) or None,
          "age": _t(n.get("typicalAgeRange")), "ticket_url": o.get("ticket_url"), "price_min": o.get("price_min"),
          "price_max": o.get("price_max"), "currency": o.get("currency"),
          "free": True if n.get("isAccessibleForFree") in (True, "true", "True") else None,
          "genres": [g for g in ([n.get("genre")] if isinstance(n.get("genre"), str) else (n.get("genre") or [])) if g] or None,
          "tags": [k.strip() for k in str(n.get("keywords")).split(",")] if n.get("keywords") else None,
          "category": "/".join(sorted(types(n))), **{k: v for k, v in org.items() if k != "contacts"},
          "contacts": org.get("contacts"),
          "extras": {k: v for k, v in {"offer_names": o.get("offer_names"),
                                       "attendance_mode": (_t(n.get("eventAttendanceMode")) or "").rsplit("/", 1)[-1] or None,
                                       "image_url": _t(n.get("image")) if not isinstance(n.get("image"), dict) else n["image"].get("url"),
                                       "super_event": _t(n.get("superEvent"))}.items() if v}}
    if ev["doors"] and re.fullmatch(r"\d{1,2}:\d\d(:\d\d)?", ev["doors"]) and ev["start"]:
        ev["doors"] = ev["start"][:10] + "T" + ev["doors"]
    return ev, performers(n, page_url), place(n.get("location"), page_url)


def next_data(html: str):
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(1))
    except json.JSONDecodeError:
        return None
