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
import html as _html
import time
from datetime import date, datetime, timedelta
from urllib.parse import urljoin, urlencode, urlsplit, parse_qsl, urlunsplit

from bs4 import BeautifulSoup

from ..events import ld
from ..fetch import Fetcher
from .settings import PRIVATE, WINDOW_END, WINDOW_START

ADAPTER_VERSIONS = {"tw_wp": 2, "jsonld": 2, "tribe": 1, "squarespace": 1, "ical": 2, "html": 1}


VERIFY_RX = re.compile(r"being verified|one moment, please|checking your browser|verify(?:ing)? (?:that )?you are (?:a )?human|"
                       r"cf-chl|challenge-platform|px-captcha|captcha-delivery|enable javascript and cookies to continue", re.I)


def verification_page(body: str | None) -> bool:
    """A short 200 page that asks the browser to prove itself instead of showing the calendar."""
    return bool(body) and len(body) < 20000 and bool(VERIFY_RX.search(body))


class Ctx:
    def __init__(self, venue_id: str, offline: bool = False, min_interval: float = 2.0):
        self.venue_id = venue_id
        self.f = Fetcher(f"{venue_id}", min_interval=min_interval, raw_dir=PRIVATE / "raw",
                         offline=offline, persist=True, obey_robots=False)
        # robots.txt is read but not enforced (decision 2026-12-10); every disallowed request is logged here and
        # flagged on the observations it fed (`extras.robots_disallowed`). Crawl-delay is still honoured; 403/429
        # stay blocked (never retried around).
        self.stats = {"requests": 0, "bytes": 0, "seconds": 0.0, "cache_hits": 0, "errors": [], "robots_blocked": 0,
                      "robots_disallowed": 0, "statuses": {}}
        self.disallowed: list[str] = []      # urls fetched although robots.txt disallows them (requests log)
        self.log: list[dict] = []            # requests log: url, status, from_cache, robots_disallowed
        self.pages: dict[str, str] = {}      # url -> fetched_at (for provenance)

    def get(self, url: str, params: dict | None = None, max_age_h: float | None = 6, headers: dict | None = None):
        t0 = time.time()
        p = self.f.get(url, params=params, max_age_h=max_age_h, headers=headers)
        if p.status == -1 and not self.f.offline:      # one retry after a network error (timeouts, resets)
            time.sleep(5)
            p = self.f.get(url, params=params, max_age_h=max_age_h, headers=headers)
        self.stats["seconds"] += time.time() - t0
        if p.from_cache:
            self.stats["cache_hits"] += 1
        else:
            self.stats["requests"] += 1
            self.stats["bytes"] += len(p.body or "")
        if p.blocked_by_robots:
            self.stats["robots_blocked"] += 1
        self._note(p)
        self.stats["statuses"][str(p.status)] = self.stats["statuses"].get(str(p.status), 0) + 1
        if not p.ok and len(self.stats["errors"]) < 10:
            self.stats["errors"].append(f"{p.status} {p.url[:120]}")
        if p.ok and verification_page(p.body):      # "your request is being verified": a block, not an empty calendar
            self.stats["verification_pages"] = self.stats.get("verification_pages", 0) + 1
            self.stats["errors"].append(f"verification page (bot check) {p.url[:120]}")
        self.pages[p.url] = p.fetched_at
        return p

    def post_form(self, url: str, data: dict, max_age_h: float | None = 6):
        t0 = time.time()
        p = self.f.post_form(url, data, max_age_h=max_age_h)
        self.stats["seconds"] += time.time() - t0
        if p.from_cache:
            self.stats["cache_hits"] += 1
        else:
            self.stats["requests"] += 1
            self.stats["bytes"] += len(p.body or "")
        self.stats["statuses"][str(p.status)] = self.stats["statuses"].get(str(p.status), 0) + 1
        if not p.ok and len(self.stats["errors"]) < 10:
            self.stats["errors"].append(f"{p.status} POST {url[:100]}")
        self._note(p, url)
        return p

    def get_bytes(self, url: str, timeout: float = 45) -> bytes | None:
        """Binary GET (images for OCR) through the same session, throttle and requests log; not cached."""
        if self.f.offline:
            return None
        t0 = time.time()
        disallowed = not self.f.allowed(url)
        self.f._throttle(url)
        try:
            r = self.f.s.get(url, timeout=timeout)
            st, body = r.status_code, r.content
        except Exception as e:  # noqa: BLE001
            st, body = -1, b""
            if len(self.stats["errors"]) < 10:
                self.stats["errors"].append(f"{type(e).__name__} {url[:100]}")
        self.stats["seconds"] += time.time() - t0
        self.stats["requests"] += 1
        self.stats["bytes"] += len(body)
        self.stats["statuses"][str(st)] = self.stats["statuses"].get(str(st), 0) + 1
        if disallowed:
            self.stats["robots_disallowed"] += 1
            self.disallowed.append(url)
        self.log.append({"url": url[:300], "status": st, "from_cache": False, "robots_disallowed": disallowed,
                         "binary": True})
        return body if 200 <= st < 300 else None

    def _note(self, p, url: str | None = None):
        u = url or p.url
        if p.robots_disallowed:
            self.stats["robots_disallowed"] += 1
            if u not in self.disallowed:
                self.disallowed.append(u)
        self.log.append({"url": u[:300], "status": p.status, "from_cache": p.from_cache,
                         "robots_disallowed": bool(p.robots_disallowed)})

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
    from ..window import months
    return months()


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
    # two events on one night that share a page URL (rooms / series on one listing) are not one event:
    # key them by title too (checker p2b4: The DL's Reggaeton and Rooftop nights merged)
    if cfg.get("drop_title_performer"):     # opt-in (genre round): a lone "performer" that is the show's own name
        for it in items:                     # (TicketWeb fills it when there is no lineup) is dropped; blank beats wrong
            ps = it.get("performers") or []
            _k = lambda t: re.sub(r"\W+", "", (t or "").lower())
            if len(ps) == 1 and _k(ps[0].get("name")) and _k(ps[0].get("name")) in _k(it.get("title")):
                it["performers"] = []
    from collections import Counter
    c = Counter((it.get("event_url"), it.get("start")) for it in items)
    for it in items:
        if c[(it.get("event_url"), it.get("start"))] > 1:
            it["source_event_id"] = f"{it.get('event_url')}|{it.get('title')}"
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
        keep = det.get("jsonld_keys")    # opt-in (2026-12-21): take only these keys from the page's JSON-LD
        if got:
            g = got[0]
            for k, v in g.items():
                if keep and k not in keep:
                    continue
                if v and not it.get(k) and k not in ("source_url",):
                    it[k] = v
        if det.get("html"):
            it.update({k: v for k, v in html_fields(p.body, p.url, det["html"]).items() if v and not it.get(k)})
        for k, rx in (det.get("regex") or {}).items():   # opt-in (genre round): field -> regex on the raw page, group 1
            m = re.search(rx, p.body, re.I | re.S)
            if m and m.group(1).strip() and not it.get(k):
                it[k] = _html.unescape(m.group(1)).strip()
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


def ical_items(body_raw: str, src: str, fetched_at: str | None = None) -> list[dict]:
    """VEVENTs -> items. Recurring events (RRULE, e.g. Google Calendar weekly shows) are expanded over the window;
    EXDATE instances are dropped and RECURRENCE-ID overrides replace their instance."""
    from dateutil.rrule import rrulestr
    from .settings import WINDOW_END, WINDOW_START
    body = re.sub(r"\r?\n[ \t]", "", body_raw)
    un = lambda s: (s or "").replace("\\n", "\n").replace("\\,", ",").replace("\\;", ";")  # noqa: E731

    def parse_dt(kk, v):
        if not v:
            return None
        if len(v) == 8:
            return f"{v[:4]}-{v[4:6]}-{v[6:]}"
        return f"{v[:4]}-{v[4:6]}-{v[6:8]}T{v[9:11]}:{v[11:13]}:00" + ("Z" if v.endswith("Z") else "")

    evs = []
    for blk in re.findall(r"BEGIN:VEVENT(.*?)END:VEVENT", body, re.S):
        f, multi = {}, {}
        for line in blk.strip().splitlines():
            k, _, v = line.partition(":")
            name = k.split(";")[0].upper()
            f.setdefault(name, (k, v))
            multi.setdefault(name, []).append((k, v))
        evs.append((f, multi))
    overrides = {}
    for f, _ in evs:
        if "RECURRENCE-ID" in f:
            overrides[(f.get("UID", (None, None))[1], parse_dt(*f["RECURRENCE-ID"]))] = True
    items = []
    for f, multi in evs:
        val = lambda k: f.get(k, (None, None))[1]  # noqa: E731
        start, end = parse_dt(*f.get("DTSTART", (None, None))), parse_dt(*f.get("DTEND", (None, None)))
        base = {"title": un(val("SUMMARY")), "event_url": val("URL"), "description": un(val("DESCRIPTION")),
                "status_text": val("STATUS"), "room": un(val("LOCATION")) or None, "source_url": src,
                "fetched_at": fetched_at}
        uid = val("UID")
        rr = val("RRULE")
        if not rr or not start:
            items.append({**base, "start": start, "end": end,
                          "source_event_id": uid + ("#" + parse_dt(*f["RECURRENCE-ID"]) if "RECURRENCE-ID" in f
                                                    else "")})
            continue
        z = start.endswith("Z")
        d0 = datetime.fromisoformat(start.replace("Z", "+00:00")) if "T" in start else \
            datetime.fromisoformat(start + "T00:00:00")
        dur = (datetime.fromisoformat(end.replace("Z", "+00:00")) - d0) if end and "T" in end and "T" in start else None
        ex = {parse_dt(k, v2) for k, v in multi.get("EXDATE", []) for v2 in v.split(",")}
        try:
            rule = rrulestr(rr, dtstart=d0)
        except (ValueError, TypeError):
            # Google Calendar: DTSTART;TZID=... (local, naive here) with a UTC UNTIL ("...Z") makes dateutil refuse
            # the rule, which used to drop every instance (Branded Saloon, 2026-12-21). Read UNTIL as New York time.
            m = re.search(r"UNTIL=(\d{8}T\d{6})Z", rr)
            if not (m and d0.tzinfo is None):
                continue
            from datetime import timezone as _utc
            from zoneinfo import ZoneInfo
            u = datetime.strptime(m.group(1), "%Y%m%dT%H%M%S").replace(tzinfo=_utc.utc) \
                .astimezone(ZoneInfo("America/New_York")).strftime("%Y%m%dT%H%M%S")
            try:
                rule = rrulestr(rr.replace(m.group(0), f"UNTIL={u}"), dtstart=d0)
            except (ValueError, TypeError):
                continue
        lo = datetime.combine(WINDOW_START - timedelta(days=1), datetime.min.time())
        hi = datetime.combine(WINDOW_END + timedelta(days=2), datetime.min.time())
        if d0.tzinfo:
            from datetime import timezone as _tz
            lo, hi = lo.replace(tzinfo=_tz.utc), hi.replace(tzinfo=_tz.utc)
        for occ in rule.between(lo, hi, inc=True):
            iso = occ.strftime("%Y-%m-%dT%H:%M:%S") + ("Z" if z else "")
            if iso in ex or (uid, iso) in overrides:
                continue
            items.append({**base, "start": iso,
                          "end": ((occ + dur).strftime("%Y-%m-%dT%H:%M:%S") + ("Z" if z else "")) if dur else None,
                          "source_event_id": f"{uid}#{iso}", "extras": {"recurring": rr[:80]}})
    # UTC times -> New York local, so a 7 pm show (00:00Z next day) isn't read as a date-only midnight (round 2)
    from zoneinfo import ZoneInfo
    for it in items:
        for k in ("start", "end"):
            v = it.get(k)
            if isinstance(v, str) and v.endswith("Z") and "T" in v:
                it[k] = datetime.fromisoformat(v[:-1] + "+00:00").astimezone(ZoneInfo("America/New_York")) \
                    .strftime("%Y-%m-%dT%H:%M:%S")
        if it.get("start") and "T" in it["start"]:
            it["date"] = it["start"][:10]
    return items


def ical(ctx: Ctx, cfg: dict) -> list[dict]:
    items = []
    for url in expand_urls(cfg):
        p = ctx.get(url)
        if not p.ok or "BEGIN:VCALENDAR" not in (p.body or "")[:500]:
            continue
        got = ical_items(p.body, p.url, p.fetched_at)
        if cfg.get("url_is_ticket"):      # the feed's URL field is the ticket page, not the event page
            for it in got:
                if it.get("event_url"):
                    tk = it["event_url"]
                    slug = tk.rstrip("/").rsplit("/", 1)[-1]
                    it["ticket_url"] = tk
                    it["event_url"] = cfg["event_url_from_ticket"].format(slug=slug) if cfg.get(
                        "event_url_from_ticket") else None
        if cfg.get("price_from_description"):
            from .plat.squarespace_events import html_lines, price_line
            for it in got:
                pl = price_line([ln for ln in [it.get("title") or ""] if re.search(r"no cover|\$\d", ln, re.I)]
                                + html_lines(it.get("description") or ""))
                if pl:
                    it["price_text"] = re.sub(r"^.*?(?=no cover|\$)", "", pl, count=1, flags=re.I) if re.search(
                        r"no cover|\$", pl, re.I) else pl
                    if re.search(r"\bno cover\b", pl, re.I) and not re.search(r"\$\s?\d", pl):
                        it["free"] = True
        if cfg.get("lineup_slots"):       # opt-in (2026-12-30, Hart Bar): acts with their set times in the description
            from .plat.slots import bill, named_block, text_price, timed_lineup
            from .plat.squarespace_events import TICKET_HOSTS, html_lines
            for it in got:
                html = re.sub(r"\n", "<br>", it.get("description") or "")
                lines = html_lines(html)
                acts, first, doors = timed_lineup(lines)
                block = [] if acts else named_block(lines, it.get("title"))
                if block and not any(a["name"].lower() == (it.get("title") or "").strip().lower() for a in block):
                    # untimed names: the title's bill (config title_performers) gives order and roles, and any act missing here
                    it["performers"], it["billing_rule"] = [{**a, "act_list": True} for a in block], False
                acts = acts or (block if "performers" not in it else [])
                if acts:
                    it["performers"], it["billing_rule"] = bill(acts, it.get("title")), False
                st = it.get("start") or ""
                if "T" in st:
                    cal = datetime.fromisoformat(st)

                    def near(t, lo=-90, hi=240):      # 'HH:MM' -> the moment closest to the calendar's time
                        gap = (int(t[:2]) * 60 + int(t[3:]) - cal.hour * 60 - cal.minute + 720) % 1440 - 720
                        return (cal + timedelta(minutes=gap)).strftime("%Y-%m-%dT%H:%M:%S") if lo <= gap <= hi else None
                    span = next((m for m in (re.match(r"(\d{1,2})\s*[-–]\s*\d{1,2}\s*am\b", x, re.I) for x in lines) if m), None)
                    d, f = near(doors) if doors else None, near(first) if first else None
                    if d and d[11:16] == "00:00":      # an ISO midnight reads as "no time" (extract.parse_start)
                        it["doors_text"] = "12:00am"
                    elif d:
                        it["doors"] = d
                    if f:                              # the first act's time is the start; doors only where the text says so
                        it["start"] = f                # (the calendar's own time is kept in extras.calendar_start)
                    elif d:                            # only the doors are known: no start is claimed
                        night = (datetime.fromisoformat(d) - timedelta(hours=6)).date().isoformat()
                        it["start"], it["date"] = None, night
                    elif span and int(span.group(1)) >= 8 and near(f"{int(span.group(1)) + 12:02d}:00" if int(span.group(1)) < 12 else "00:00"):
                        it["start"] = near(f"{int(span.group(1)) + 12:02d}:00" if int(span.group(1)) < 12 else "00:00")
                    it["extras"] = {**(it.get("extras") or {}), "calendar_start": st[11:16]}
                if not it.get("price_text"):
                    it["price_text"] = text_price(lines)
                elif re.search(r"suggested donation", " ".join(lines), re.I) and "donation" not in it["price_text"].lower():
                    it["price_text"] = "Suggested donation " + it["price_text"]
                for u in re.findall(r"https?://[^\s\"'<>]+", html):
                    plat = next((v for k, v in TICKET_HOSTS.items() if k in u), None) or ("partiful" if "partiful.com" in u else None) or (
                        "dice" if "link.dice.fm" in u else None)
                    if plat:
                        it["ticket_url"], it["ticket_platform"] = u.rstrip(").,"), plat
                        break
        items += got
    return items


def _tw_sections(html: str, page_url: str, year_hint: int, fetched_at: str | None) -> list[dict]:
    """TicketWeb WordPress plugin event page: one .combine_events_info per set (date, time, doors, age, price, buy)."""
    soup = BeautifulSoup(html, "lxml")
    out = []
    for sec in soup.select(".tw-section"):
        title = _sel_text(sec, ".tw-name")
        perfs = [x.get_text(" ", strip=True) for x in sec.select(".tw-attractions span")]
        room = _sel_text(sec, ".tw-venue-name")
        desc_el = soup.select_one(".tw-description")
        desc = desc_el.get_text("\n", strip=True) if desc_el else None
        sets = sec.select(".combine_events_info") or [sec]
        for c in sets:
            dtxt = _sel_text(c, ".tw-event-date") or ""
            ttxt = _sel_text(c, ".tw-event-time") or ""
            buy = c.select_one("a.tw-buy-tix-btn[href]")
            btxt = buy.get_text(" ", strip=True) if buy else ""
            out.append({"title": title, "date": f"{dtxt.replace('@', '').strip()} {year_hint}",
                        "time_text": ttxt, "doors_text": _sel_text(c, ".tw-event-door-time"),
                        "price_text": (_sel_text(c, ".tw-price") or "").strip() or None,
                        "age_text": _sel_text(c, ".tw-age-restriction"),
                        "ticket_url": buy["href"] if buy else None, "ticket_platform": "ticketweb" if buy else None,
                        "source_event_id": (re.search(r"/(\d{6,})", buy["href"]).group(1)
                                            if buy and re.search(r"/(\d{6,})", buy["href"]) else None),
                        "status_text": ("sold out" if re.search(r"sold\s*out", btxt, re.I) else
                                        ("sales ended" if "ended" in btxt.lower() else None)),
                        "performers": [{"name": n} for n in perfs], "performers_text": _sel_text(sec, ".tw-attractions"),
                        "description": desc, "room": room, "event_url": page_url, "source_url": page_url,
                        "fetched_at": fetched_at, "date_raw": dtxt})
    return out


def _tw_popups(J: dict, r) -> list[dict]:
    from html import unescape
    soup = BeautifulSoup(J["popupdata"], "lxml")
    out = []
    for e in J.get("events", []):
        dlg = soup.select_one(f"#tw-event-dialog-{e.get('id')}")
        sk = e.get("sortkey") or ""
        it = {"title": unescape(e.get("title") or ""), "date": sk[:10] or e.get("start"),
              "start": sk.replace(" ", "T") if len(sk) >= 16 else None, "doors_text": e.get("doors"),
              "source_url": r.url, "fetched_at": r.fetched_at, "source_event_id": e.get("id")}
        if dlg is not None:
            name = dlg.select_one(".tw-name a[href]")
            buy = dlg.select_one("a.tw-buy-tix-btn[href]")
            btxt = buy.get_text(" ", strip=True) if buy else ""
            it.update({"title": _sel_text(dlg, ".tw-name") or it["title"],
                       "event_url": name["href"] if name else None,
                       "performers": [{"name": x.get_text(" ", strip=True)} for x in dlg.select(".tw-attractions span")],
                       "performers_text": _sel_text(dlg, ".tw-attractions"),
                       "price_text": (_sel_text(dlg, ".tw-price") or "").strip() or None,
                       "age_text": _sel_text(dlg, ".tw-age-restriction"),
                       "room": (_sel_text(dlg, ".tw-venue-name") or "").strip() or None,
                       "ticket_url": buy["href"] if buy else None, "ticket_platform": "ticketweb" if buy else None,
                       "status_text": ("sold out" if re.search(r"sold\s*out", btxt, re.I) else
                                       ("sales ended" if "ended" in btxt.lower() else None))})
        out.append(it)
    return out


def _tw_detail_merge(ctx: Ctx, cfg: dict, items: list[dict]) -> list[dict]:
    """Opt-in (`detail: true`, genre round 2026-12-20): the 'calendar2' popups carry no lineup and no age; each
    /tm-event/ page does (`.tw-attractions` 'with A, B', `.tw-age-restriction`, doors, time). Read each page once and
    fill only what the popup lacks, matching the page's set by date and start time. With `attractions_support: true`
    a lineup that reads 'with A, B' is the support bill (an act list, so the title's checker-verified pattern names the
    headliner)."""
    from .extract import parse_start, times_in
    pages: dict[str, list[dict]] = {}
    for it in items:
        u = it.get("event_url")
        if not u:
            continue
        d0 = (it.get("start") or it.get("date") or "")[:10]
        if u not in pages:
            q = ctx.get(u)
            pages[u] = _tw_sections(q.body, q.url, int(d0[:4]) if d0[:4].isdigit() else WINDOW_START.year,
                                    q.fetched_at) if q.ok else []
        t0 = (it.get("start") or "")[11:16] or None
        cands = []
        for s in pages[u]:
            dd, _ = parse_start(s["date"])
            if dd is not None and dd.isoformat()[5:] == d0[5:]:
                cands.append(s)
        m = next((s for s in cands if (times_in(s.get("time_text") or "") or [None])[0] == t0), None)
        if m is None and len(cands) == 1:
            m = cands[0]
        if m is None:
            continue
        perfs = m.get("performers") or []
        if perfs and cfg.get("attractions_support") and re.match(r"\s*with\b", m.get("performers_text") or "", re.I):
            perfs = [{**p, "role": "support", "act_list": True} for p in perfs]
        for k, v in (("performers", perfs), ("performers_text", m.get("performers_text")),
                     ("age_text", m.get("age_text")), ("doors_text", m.get("doors_text")),
                     ("price_text", m.get("price_text")), ("description", m.get("description"))):
            if v and not it.get(k):
                it[k] = v
    return items


def tw_wp(ctx: Ctx, cfg: dict) -> list[dict]:
    """TicketWeb WordPress plugin ('tw-' classes, /tm-event/ pages): calendar via admin-ajax
    (get_events_artist_calendar, public page nonce), then each run's event page once for every set's price/doors/age/
    buy link (a run page lists all its sets)."""
    from html import unescape
    cal = cfg["calendar_url"]
    p = ctx.get(cal)
    if not p.ok:
        return []
    nonce = re.search(r"nonce:\s*'([0-9a-f]+)'", p.body)
    params = re.search(r"params:\s*'(\{.*?\})'", p.body)
    ajax = re.search(r"url:\s*'(https?://[^']+admin-ajax\.php)'", p.body)
    if not (nonce and ajax):
        ctx.stats["errors"].append("tw_wp: no nonce/ajax url on calendar page")
        return []
    act = re.search(r"action:\s*'(get_events[a-z_]*)'", p.body)
    r = ctx.post_form(ajax.group(1), {"action": act.group(1) if act else "get_events_artist_calendar",
                                      "nonce": nonce.group(1),
                                      "start": WINDOW_START.isoformat(), "end": (WINDOW_END + timedelta(days=1)).isoformat(),
                                      "params": params.group(1) if params else "{}"})
    try:
        J = json.loads(r.body) if r.ok else {}
        evs = J.get("events", [])
    except json.JSONDecodeError:
        J, evs = {}, []
    if J.get("popupdata"):        # 'calendar2' variant: every event's details are in the response's popup dialogs
        items = _tw_popups(J, r)
        return _tw_detail_merge(ctx, cfg, items) if cfg.get("detail") else items
    wanted = []   # (date, hhmm, title, url)
    for e in evs:
        d = e.get("start", "")[:10]
        for m in re.finditer(r'href="([^"]+)"[^>]*>\s*([0-9:]+\s*[AP]M)', e.get("times") or ""):
            wanted.append((d, m.group(2), unescape(e.get("title") or ""), m.group(1),
                           re.sub(r"<[^>]+>", "", unescape(e.get("venue") or "")).strip()))
    from .extract import times_in
    covered, items = set(), []
    for d, t, title, url, room in wanted:
        hh = (times_in(t) or [None])[0]
        if (d, hh, title) in covered:
            continue
        q = ctx.get(url)
        secs = _tw_sections(q.body, q.url, int(d[:4]), q.fetched_at) if q.ok else []
        from .extract import parse_start
        for it in secs:
            dd, _ = parse_start(it["date"])
            if dd is None:
                continue
            # the run page gives a year-less date: take the year that puts it nearest the calendar date
            it["date"] = dd.isoformat()
            k = (dd.isoformat(), (times_in(it["time_text"]) or [None])[0], it["title"])
            if k in covered or not (WINDOW_START <= dd <= WINDOW_END):
                continue
            covered.add(k)
            items.append(it)
        if (d, hh, title) not in covered:      # calendar lists a set the run page doesn't: keep the calendar facts
            covered.add((d, hh, title))
            items.append({"title": title, "date": d, "time_text": t, "event_url": url, "source_url": r.url,
                          "room": room or None, "fetched_at": r.fetched_at})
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
    if h.get("start_from_url"):             # opt-in: the event link carries the night and start (date=2027-01-16&begin=14:30)
        m = re.search(h["start_from_url"], it.get("event_url") or "")
        if m:
            it["start"] = f"{m.group('date')}T{m.group('time')}"
            it.pop("date", None)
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
    if cfg.get("weekly"):
        for it in items:        # some cards print the weekday where the others print the time
            if WEEKLY_RX.search(it.get("time_text") or "") and not WEEKLY_RX.search(it.get("date") or ""):
                it["date"], it["time_text"] = it["time_text"], it.get("date")
        items = expand_weekly(items)
    items = detail_pass(ctx, cfg, items)
    if cfg.get("performers_from_text"):     # opt-in: "DJ Lena & DJ Mary Mac" on the event page is the bill
        for it in items:
            if it.get("performers_text") and not it.get("performers"):
                it["description"] = f"{it.get('description') or ''} Music by {it['performers_text']}".strip()   # for the music filter
                it["performers"] = [{"name": x.strip()} for x in re.split(r"\s*(?:&|,|\band\b)\s*", it["performers_text"]) if x.strip()]
    return items


WEEKLY_RX = re.compile(r"\bevery\s+(mon|tues|wednes|thurs|fri|satur|sun)day\b", re.I)


def expand_weekly(items: list[dict]) -> list[dict]:
    """Opt-in (`weekly: true`): a card dated "Every Monday" becomes one item per Monday left in the window."""
    days = ["mon", "tues", "wednes", "thurs", "fri", "satur", "sun"]
    out = []
    for it in items:
        m = WEEKLY_RX.search(it.get("date") or "")
        if not m:
            out.append(it)
            continue
        wd = days.index(m.group(1).lower())
        d = max(WINDOW_START, date.today())
        d += timedelta(days=(wd - d.weekday()) % 7)
        while d <= WINDOW_END:
            out.append({**it, "date": d.isoformat(), "source_event_id": f"{it.get('event_url') or it.get('title')}|{d}",
                        "extras": {**(it.get("extras") or {}), "series": m.group(0)}})
            d += timedelta(days=7)
    return out


# ------------------------------------------------------------------ tier 4 ---------
def bespoke(ctx: Ctx, cfg: dict) -> list[dict]:
    mod = importlib.import_module(f".bespoke.{cfg['bespoke']}", __package__)
    return mod.collect(ctx, cfg)


ADAPTERS = {"tw_wp": tw_wp, "jsonld": jsonld, "tribe": tribe, "squarespace": squarespace, "ical": ical, "html": html,
            "bespoke": bespoke}


def resolve(name: str):
    """Built-in adapter, or a platform module in musicmap/venuesite/plat/<name>.py."""
    if name in ADAPTERS:
        return ADAPTERS[name], ADAPTER_VERSIONS.get(name, 1)
    mod = importlib.import_module(f".plat.{name}", __package__)
    return mod.collect, getattr(mod, "VERSION", 1)
