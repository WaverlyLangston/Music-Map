"""Collectors by tier. Each adapter: (ctx, cfg) -> list of raw items (see extract.py).

Tier 1  jsonld          schema.org Event JSON-LD on the list page(s) (+ detail pages when the list lacks fields)
Tier 2  tribe           WordPress The Events Calendar REST API (/wp-json/tribe/events/v1/events)
        squarespace     Squarespace events collection JSON (?format=json)
        ical            iCal feeds (Google Calendar public .ics, WP iCal exports)
        (more as soon as two venues share a platform; see docs/venuesites/platforms.md)
Tier 3  html            per-venue CSS-selector config read by one shared parser
Tier 4  bespoke         musicmap/venuesite/bespoke/<name>.py, small, with a fixture test
Every adapter reads its pages through ctx.get / ctx.get_json so requests, bytes and seconds are counted and raw
responses are cached (private) for reparsing.
"""
from __future__ import annotations

import importlib
import json
import re
import time
from datetime import timedelta
from urllib.parse import urljoin, urlencode, urlsplit, parse_qsl, urlunsplit

from bs4 import BeautifulSoup

from ..events import ld
from ..fetch import Fetcher
from .settings import PRIVATE, WINDOW_END, WINDOW_START

ADAPTER_VERSIONS = {"jsonld": 1, "tribe": 1, "squarespace": 1, "ical": 1, "html": 1}


class Ctx:
    def __init__(self, venue_id: str, offline: bool = False, min_interval: float = 2.0):
        self.venue_id = venue_id
        self.f = Fetcher(f"{venue_id}", min_interval=min_interval, raw_dir=PRIVATE / "raw",
                         offline=offline, persist=True, obey_robots=True)
        self.stats = {"requests": 0, "bytes": 0, "seconds": 0.0, "cache_hits": 0, "errors": [], "robots_blocked": 0,
                      "statuses": {}}
        self.pages: dict[str, str] = {}      # url -> fetched_at (for provenance)

    def get(self, url: str, params: dict | None = None, max_age_h: float | None = 6, headers: dict | None = None):
        t0 = time.time()
        p = self.f.get(url, params=params, max_age_h=max_age_h, headers=headers)
        self.stats["seconds"] += time.time() - t0
        if p.from_cache:
            self.stats["cache_hits"] += 1
        else:
            self.stats["requests"] += 1
            self.stats["bytes"] += len(p.body or "")
        if p.blocked_by_robots:
            self.stats["robots_blocked"] += 1
        self.stats["statuses"][str(p.status)] = self.stats["statuses"].get(str(p.status), 0) + 1
        if not p.ok and len(self.stats["errors"]) < 10:
            self.stats["errors"].append(f"{p.status} {p.url[:120]}")
        self.pages[p.url] = p.fetched_at
        return p

    def get_json(self, url: str, params: dict | None = None, **kw):
        p = self.get(url, params=params, **kw)
        if not p.ok:
            return None, p
        try:
            return json.loads(p.body), p
        except json.JSONDecodeError:
            return None, p


# ------------------------------------------------------------------ helpers --------
def months_in_window() -> list[tuple[int, int]]:
    out, d = [], WINDOW_START.replace(day=1)
    while d <= WINDOW_END:
        out.append((d.year, d.month))
        d = (d.replace(day=28) + timedelta(days=4)).replace(day=1)
    return out


def expand_urls(cfg: dict) -> list[str]:
    """urls may use {year} {month} {mm} {start} {end} placeholders (expanded per month of the window)."""
    out = []
    for u in cfg.get("urls") or []:
        if "{" in u:
            for y, m in months_in_window():
                out.append(u.format(year=y, month=m, mm=f"{m:02d}", start=WINDOW_START.isoformat(),
                                    end=WINDOW_END.isoformat()))
        else:
            out.append(u)
    return list(dict.fromkeys(out))


def _with_param(url: str, k: str, v) -> str:
    s = urlsplit(url)
    q = dict(parse_qsl(s.query))
    q[k] = str(v)
    return urlunsplit((s.scheme, s.netloc, s.path, urlencode(q), s.fragment))


def links_of(n: dict, page_url: str) -> dict:
    out = {}
    for u in ([n.get("url")] if n.get("url") else []) + list(n.get("socials") or []):
        if not isinstance(u, str):
            continue
        h = urlsplit(u).netloc.lower()
        k = ("bandcamp" if "bandcamp" in h else "spotify" if "spotify" in h else "youtube" if "youtu" in h else
             "instagram" if "instagram" in h else "facebook" if "facebook" in h else "soundcloud" if "soundcloud" in h
             else "apple_music" if "music.apple" in h else "website")
        out.setdefault(k, u)
    return out


# ------------------------------------------------------------------ tier 1 ---------
def jsonld_items(html: str, page_url: str, fetched_at: str | None = None) -> list[dict]:
    items = []
    for n in ld.events_in(html):
        ev, perfs, venue = ld.to_ev(n, page_url)
        items.append({"title": ev.get("title"), "start": ev.get("start"), "end": ev.get("end"),
                      "doors": ev.get("doors"), "event_url": ev.get("source_url"),
                      "ticket_url": ev.get("ticket_url"), "price_min": ev.get("price_min"),
                      "price_max": ev.get("price_max"), "currency": ev.get("currency"), "free": ev.get("free"),
                      "performers": [{"name": p.get("name"), "links": links_of(p, page_url), "bio": p.get("bio")}
                                     for p in perfs if p.get("name")],
                      "description": ev.get("description"), "status_text": ev.get("status"),
                      "age_text": ev.get("age"), "source_url": page_url, "fetched_at": fetched_at,
                      "room": venue.get("name"), "extras": ev.get("extras") or None})
    return items


def jsonld(ctx: Ctx, cfg: dict) -> list[dict]:
    items = []
    pag = cfg.get("pagination") or {}
    for base in expand_urls(cfg):
        for page in range(1, int(pag.get("max", 1)) + 1):
            url = _with_param(base, pag["param"], page) if pag.get("param") and page > 1 else base
            p = ctx.get(url)
            if not p.ok:
                break
            got = jsonld_items(p.body, p.url, p.fetched_at)
            new = [g for g in got if g["event_url"] not in {i["event_url"] for i in items} or not g["event_url"]]
            items += new
            if not pag.get("param") or not new:
                break
    return detail_pass(ctx, cfg, items)


def detail_pass(ctx: Ctx, cfg: dict, items: list[dict]) -> list[dict]:
    """Fetch an event's own page only for fields the list lacks (cfg.detail.fields), JSON-LD first."""
    det = cfg.get("detail") or {}
    want = det.get("fields") or []
    if not want:
        return items
    budget = int(det.get("max", 200))
    for it in items:
        if budget <= 0:
            break
        missing = [f for f in want if not it.get(f) and not (f == "price" and it.get("price_min") is not None)]
        url = it.get("event_url")
        if not missing or not url or url == it.get("source_url"):
            continue
        if not in_window_guess(it):
            continue
        budget -= 1
        p = ctx.get(url)
        if not p.ok:
            continue
        got = jsonld_items(p.body, p.url, p.fetched_at)
        if got:
            g = got[0]
            for k, v in g.items():
                if v and not it.get(k) and k not in ("source_url",):
                    it[k] = v
        if det.get("html"):
            it.update({k: v for k, v in html_fields(p.body, p.url, det["html"]).items() if v and not it.get(k)})
    return items


def in_window_guess(it: dict) -> bool:
    from .extract import parse_start
    d, _ = parse_start(it.get("start") or it.get("date"))
    return d is None or (WINDOW_START - timedelta(days=1)) <= d <= (WINDOW_END + timedelta(days=1))


# ------------------------------------------------------------------ tier 2 ---------
def tribe(ctx: Ctx, cfg: dict) -> list[dict]:
    base = cfg["base"].rstrip("/")
    items, page = [], 1
    while page <= 40:
        j, p = ctx.get_json(f"{base}/wp-json/tribe/events/v1/events",
                            params={"per_page": 50, "page": page, "start_date": f"{WINDOW_START} 00:00:00",
                                    "end_date": f"{WINDOW_END} 23:59:59", **(cfg.get("params") or {})})
        if not j:
            break
        for e in j.get("events", []):
            v = e.get("venue") or {}
            v = v[0] if isinstance(v, list) and v else v
            items.append({"title": e.get("title"), "start": None if e.get("all_day") else e.get("start_date"),
                          "date": (e.get("start_date") or "")[:10],
                          "end": None if e.get("all_day") else e.get("end_date"),
                          "event_url": e.get("url"), "ticket_url": e.get("website") or None,
                          "source_event_id": e.get("id"), "price_text": e.get("cost") or None,
                          "description": e.get("description"), "room": v.get("venue") if isinstance(v, dict) else None,
                          "source_url": p.url, "fetched_at": p.fetched_at,
                          "extras": {"categories": [c.get("name") for c in e.get("categories") or [] if isinstance(c, dict)]}})
        if not j.get("total_pages") or page >= int(j["total_pages"]):
            break
        page += 1
    return detail_pass(ctx, cfg, items)


def squarespace(ctx: Ctx, cfg: dict) -> list[dict]:
    items = []
    for url in expand_urls(cfg):
        j, p = ctx.get_json(_with_param(url, "format", "json"))
        if not j:
            continue
        for key in ("upcoming", "items", "past"):
            for e in j.get(key) or []:
                full = urljoin(url, e.get("fullUrl") or "")
                items.append({"title": e.get("title"), "start": e.get("startDate"), "end": e.get("endDate"),
                              "event_url": full, "source_event_id": e.get("id"),
                              "description": e.get("body") or e.get("excerpt"), "source_url": p.url,
                              "fetched_at": p.fetched_at,
                              "extras": {"tags": e.get("tags"), "categories": e.get("categories")} if e.get("tags") or e.get("categories") else None})
    return detail_pass(ctx, cfg, items)


def ical(ctx: Ctx, cfg: dict) -> list[dict]:
    items = []
    for url in expand_urls(cfg):
        p = ctx.get(url)
        if not p.ok or "BEGIN:VCALENDAR" not in (p.body or "")[:500]:
            continue
        body = re.sub(r"\r?\n[ \t]", "", p.body)
        for blk in re.findall(r"BEGIN:VEVENT(.*?)END:VEVENT", body, re.S):
            f = {}
            for line in blk.strip().splitlines():
                k, _, v = line.partition(":")
                f.setdefault(k.split(";")[0].upper(), (k, v))
            def val(k):
                return f.get(k, (None, None))[1]
            def dt(k):
                kk, v = f.get(k, (None, None))
                if not v:
                    return None
                if "TZID=" in (kk or "") or v.endswith("Z") or len(v) == 8:
                    tz = re.search(r"TZID=([^;:]+)", kk or "")
                    if len(v) == 8:
                        return f"{v[:4]}-{v[4:6]}-{v[6:]}"
                    iso = f"{v[:4]}-{v[4:6]}-{v[6:8]}T{v[9:11]}:{v[11:13]}:00" + ("Z" if v.endswith("Z") else "")
                    if tz and tz.group(1) not in ("America/New_York",):
                        return iso   # other zones: rare; parse_start treats naive as local
                    return iso
                return v
            un = lambda s: (s or "").replace("\\n", "\n").replace("\\,", ",").replace("\\;", ";")
            items.append({"title": un(val("SUMMARY")), "start": dt("DTSTART"), "end": dt("DTEND"),
                          "event_url": val("URL"), "source_event_id": val("UID"),
                          "description": un(val("DESCRIPTION")), "status_text": val("STATUS"),
                          "room": un(val("LOCATION")) or None, "source_url": p.url, "fetched_at": p.fetched_at})
    return items


# ------------------------------------------------------------------ tier 3 ---------
def _sel_text(el, sel):
    if not sel:
        return None
    if sel == ".":
        return el.get_text(" ", strip=True)
    attr = None
    if "@" in sel:
        sel, attr = sel.rsplit("@", 1)
    x = el.select_one(sel) if sel else el
    if x is None:
        return None
    if attr:
        return x.get(attr)
    return x.get_text(" ", strip=True)


def html_fields(html: str, page_url: str, h: dict) -> dict:
    soup = BeautifulSoup(html, "lxml")
    root = soup.select_one(h["scope"]) if h.get("scope") else soup
    if root is None:
        return {}
    return _item_from(root, page_url, h)


def _item_from(el, page_url: str, h: dict) -> dict:
    it = {}
    for k in ("title", "date", "time_text", "doors_text", "price_text", "performers_text", "status_text", "age_text",
              "room", "description", "start", "end", "source_event_id"):
        if h.get(k):
            v = _sel_text(el, h[k])
            if v:
                it[k] = v
    for k in ("event_url", "ticket_url"):
        if h.get(k):
            v = _sel_text(el, h[k] if "@" in h[k] else h[k] + "@href")
            if v:
                it[k] = urljoin(page_url, v)
    if h.get("performers"):
        sel = h["performers"]
        it["performers"] = [{"name": x.get_text(" ", strip=True),
                             "links": {"website": urljoin(page_url, x["href"])} if x.name == "a" and x.get("href") else None}
                            for x in el.select(sel) if x.get_text(strip=True)]
    if h.get("date_regex") and it.get("date"):
        m = re.search(h["date_regex"], it["date"])
        it["date"] = m.group(0) if m else it["date"]
    return it


def html(ctx: Ctx, cfg: dict) -> list[dict]:
    h = cfg["html"]
    items = []
    pag = cfg.get("pagination") or {}
    for base in expand_urls(cfg):
        for page in range(1, int(pag.get("max", 1)) + 1):
            url = _with_param(base, pag["param"], page) if pag.get("param") and page > 1 else base
            p = ctx.get(url)
            if not p.ok:
                break
            soup = BeautifulSoup(p.body, "lxml")
            cards = soup.select(h["item"])
            n0 = len(items)
            group_date = None
            for c in cards:
                it = _item_from(c, p.url, h)
                if h.get("date_from_heading"):          # date headings followed by cards
                    hd = c.find_previous(h["date_from_heading"])
                    group_date = hd.get_text(" ", strip=True) if hd else group_date
                    it.setdefault("date", group_date)
                if not (it.get("title") or it.get("performers")):
                    continue
                it.update(source_url=p.url, fetched_at=p.fetched_at)
                items.append(it)
            if not pag.get("param") or len(items) == n0:
                break
    return detail_pass(ctx, cfg, items)


# ------------------------------------------------------------------ tier 4 ---------
def bespoke(ctx: Ctx, cfg: dict) -> list[dict]:
    mod = importlib.import_module(f".bespoke.{cfg['bespoke']}", __package__)
    return mod.collect(ctx, cfg)


ADAPTERS = {"jsonld": jsonld, "tribe": tribe, "squarespace": squarespace, "ical": ical, "html": html,
            "bespoke": bespoke}
