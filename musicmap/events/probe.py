"""Phase 1 probe: fetch each candidate URL once and record how it serves data (no event rows written).

Input lines (musicmap/events/probe_urls.txt, or `probe:<file>`):  <name> <url> [POST <json-body>]
Output: data/events/probes/<name>.json — status, block verdict, robots verdict, JSON-LD event count + 3 samples
(title/date/venue only), embedded-state markers, feed links, event-link patterns, JSON shape for API endpoints.
"""
from __future__ import annotations

import json
import re
from collections import Counter
from datetime import datetime, timezone
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup

from ..parsers import _flatten, _iter_jsonld, next_data, walk_dicts
from . import schema
from .util import EvCtx, is_blocked

STATE_MARKERS = ["__NEXT_DATA__", "__APOLLO_STATE__", "__NUXT__", "__INITIAL_STATE__", "__PRELOADED_STATE__",
                 "window.__data", "__remixContext", "self.__next_f", "application/json", "data-react-props",
                 "wp-json", "tribe-events", "evvnt", "localist", "eventbrite", "dice.fm", "ticketmaster",
                 "graphql", "algolia", "api/v1", "api/v2", "ld+json"]
EVENT_LINK_RX = re.compile(r"/(e|event|events|show|shows|concert|concerts|gig|tickets?|listing)s?/[^\"'#?]{3,}", re.I)


def shape(o, depth=0, maxd=4):
    if depth >= maxd:
        return type(o).__name__
    if isinstance(o, dict):
        return {k: shape(v, depth + 1, maxd) for k, v in list(o.items())[:25]}
    if isinstance(o, list):
        return [len(o), shape(o[0], depth + 1, maxd)] if o else [0]
    if isinstance(o, str):
        return o[:60]
    return o


def summarize(url: str, p) -> dict:
    out = {"url": url, "final_url": p.url, "status": p.status, "content_type": p.content_type, "bytes": len(p.body or ""),
           "blocked": is_blocked(p)}
    body = p.body or ""
    if "json" in (p.content_type or "") or body[:1] in "[{":
        try:
            j = json.loads(body)
            out["json_shape"] = shape(j)
            return out
        except json.JSONDecodeError:
            pass
    if "xml" in (p.content_type or "") or body.lstrip().startswith("<?xml"):
        locs = re.findall(r"<loc>\s*([^<\s]+)", body)
        out["xml"] = {"locs": len(locs), "sample": locs[:8], "items": body.count("<item>"), "vevents": body.count("BEGIN:VEVENT")}
        return out
    if "BEGIN:VCALENDAR" in body[:200]:
        out["ical_events"] = body.count("BEGIN:VEVENT")
        return out
    soup = BeautifulSoup(body, "lxml")
    out["title"] = (soup.title.get_text(strip=True) if soup.title else None)
    types, evs = Counter(), []
    for data in _iter_jsonld(soup):
        for n in _flatten(data):
            if not isinstance(n, dict):
                continue
            t = n.get("@type")
            for x in (t if isinstance(t, list) else [t]):
                types[str(x)] += 1
            if set(t if isinstance(t, list) else [t]) & {"Event", "MusicEvent", "Festival", "TheaterEvent", "ComedyEvent", "SocialEvent"}:
                loc = n.get("location") or {}
                loc = loc[0] if isinstance(loc, list) and loc else loc
                perf = n.get("performer") or []
                evs.append({"name": str(n.get("name"))[:80], "startDate": n.get("startDate"), "doorTime": n.get("doorTime"),
                            "venue": str(loc.get("name") if isinstance(loc, dict) else loc)[:60] if loc else None,
                            "has_address": bool(isinstance(loc, dict) and loc.get("address")),
                            "performers": len(perf) if isinstance(perf, list) else 1,
                            "has_offers": bool(n.get("offers")), "has_description": bool(n.get("description")),
                            "keys": sorted(n.keys())[:30]})
    out["jsonld_types"] = dict(types)
    first = next((n for d0 in _iter_jsonld(soup) for n in _flatten(d0) if isinstance(n, dict) and
                  set(n.get("@type") if isinstance(n.get("@type"), list) else [n.get("@type")]) & {"Event", "MusicEvent", "Festival"}), None)
    if first:
        out["jsonld_first_shape"] = shape(first, maxd=4)
    out["jsonld_events"] = len(evs)
    out["jsonld_sample"] = evs[:3]
    nd = next_data(body)
    if nd:
        pp = (nd.get("props") or {}).get("pageProps") or {}
        out["next_data"] = {"page": nd.get("page"), "pageProps_keys": list(pp.keys())[:30], "buildId": nd.get("buildId"),
                            "eventish_dicts": sum(1 for d in walk_dicts(pp) if (d.get("name") or d.get("title")) and
                                                  (d.get("date") or d.get("startTime") or d.get("dates") or d.get("start_date") or d.get("startDate"))),
                            "shape": shape(pp, maxd=6)}
    out["markers"] = [m for m in STATE_MARKERS if m in body]
    out["script_hosts"] = sorted({urlsplit(s["src"]).netloc for s in soup.find_all("script", src=True) if s["src"].startswith("http")})[:25]
    out["feeds"] = [urljoin(p.url, l["href"]) for l in soup.find_all("link", href=True)
                    if re.search(r"rss|atom|calendar", " ".join(l.get("type", "") + " " + " ".join(l.get("rel", []))), re.I)][:8]
    hrefs = [urljoin(p.url, a["href"]) for a in soup.find_all("a", href=True)]
    evl = [x for x in hrefs if EVENT_LINK_RX.search(urlsplit(x).path)]
    out["links"] = {"total": len(hrefs), "eventish": len(set(evl)), "eventish_sample": sorted(set(evl))[:12],
                    "ical": [x for x in hrefs if ".ics" in x or "ical" in x.lower()][:5],
                    "pagination": [x for x in hrefs if re.search(r"[?&]page=\d|/page/\d", x)][:5]}
    txt = soup.get_text(" ", strip=True)
    out["text_len"] = len(txt)
    out["dec_dates_in_text"] = len(re.findall(r"\b(Dec(ember)?\.?\s+\d{1,2}|12/\d{1,2})\b", txt))
    return out


def _skel(el, depth=0, maxd=7, budget=[0]):
    """Tag/class tree of an element with short (<=40 char) text samples: structure for writing parsers."""
    from bs4 import NavigableString, Tag
    if budget[0] > 160 or depth > maxd:
        return None
    if isinstance(el, NavigableString):
        t = str(el).strip()
        return ("'" + t[:40] + "'") if t else None
    if not isinstance(el, Tag) or el.name in ("script", "style", "svg", "noscript"):
        return None
    budget[0] += 1
    attrs = []
    for a in ("class", "id", "href", "data-date", "datetime", "itemprop", "data-id", "data-event-id"):
        v = el.get(a)
        if v:
            v = " ".join(v) if isinstance(v, list) else v
            attrs.append(f"{a}={v[:70]}")
    kids = [k for k in (_skel(c, depth + 1, maxd, budget) for c in el.children) if k]
    head = el.name + ("[" + " ".join(attrs) + "]" if attrs else "")
    return {head: kids} if kids else head


def skeleton(html: str, href_rx: str, n=2) -> list:
    soup = BeautifulSoup(html, "lxml")
    rx = re.compile(href_rx)
    out, seen = [], set()
    for a in soup.find_all("a", href=rx):
        card = a
        for _ in range(6):  # climb to an ancestor with some structure
            if card.parent is None or len(card.get_text(" ", strip=True)) > 60:
                break
            card = card.parent
        if id(card) in seen:
            continue
        seen.add(id(card))
        out.append(_skel(card, budget=[0]))
        if len(out) >= n:
            break
    return out


def run(lines: list[str]) -> dict:
    res = {}
    ctx = EvCtx(source="probe", source_type="listing")  # one fetcher: the 2 s/host interval holds across lines
    for ln in lines:
        ln = ln.strip()
        if not ln or ln.startswith("#"):
            continue
        parts = ln.split(None, 3)
        name, url = parts[0], parts[1]
        s = {}
        try:
            if len(parts) >= 3 and parts[2] == "STRUCT":
                p = ctx.get(url, raise_blocked=False, persist=False)
                s = summarize(url, p)
                s["skeleton"] = skeleton(p.body or "", parts[3] if len(parts) > 3 else r"/event")
            elif len(parts) >= 3 and parts[2] == "POST":
                p = ctx.post(url, json.loads(parts[3]) if len(parts) > 3 else {}, raise_blocked=False,
                             headers={"Content-Type": "application/json"})
            else:
                p = ctx.get(url, raise_blocked=False, persist=False)
            if "skeleton" not in s:
                s = summarize(url, p)
        except Exception as e:  # noqa: BLE001
            s = {"url": url, "error": f"{type(e).__name__}: {e}"[:300]}
        s["robots"] = ctx.robots.get(urlsplit(url).netloc)
        s["probed_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        fn = schema.PROBE_DIR / (re.sub(r"[^\w.-]+", "_", name) + ".json")
        fn.write_text(json.dumps(s, indent=1, default=str)[:60000])
        res[name] = {k: s.get(k) for k in ("status", "blocked", "robots", "jsonld_events", "bytes")}
        print(name, res[name], flush=True)
    return res
