"""Fetch-based discovery for ranked venues (runs in Actions): find the calendar page, embeds and platform.

For each venue: fetch the website's homepage (robots.txt obeyed, crawl-delay honoured, >= 2 s per host), pick up to
four calendar-like links (anchor text / path: calendar, events, shows, schedule, music, lineup, tickets), fetch them,
and record per page: platform fingerprints, JSON-LD event count and date range, iframes and third-party script hosts,
ticket-platform links, API hints, and a DOM skeleton of event-like cards (structure + <=40-char samples, no
descriptions). Output:
  data/venuesites/discovery/<run>.parquet   registry rows (url_role, platform, evidence, status) -> registry merge
  data/venuesites/probes/<venue_id>.json    digest per venue, for writing configs/adapters from the workspace
Extra URLs to try per venue: config/venuesites/hints.yaml (venue_id: [urls]).

  python -m musicmap.venuesite discover top:25 | <venue_id> ...
"""
from __future__ import annotations

import json
import re
import time
from datetime import datetime, timezone
from urllib.parse import urljoin, urlsplit

import pandas as pd
import yaml
from bs4 import BeautifulSoup

from ..events.probe import skeleton, summarize
from ..fetch import Fetcher
from . import platforms as PF
from .settings import CONFIG, DATA

CAL_RX = re.compile(r"calendar|events?|shows?|schedule|music|lineup|tickets?|concerts?|performances?|whats-on|"
                    r"upcoming|this-week|listings?|residenc", re.I)
SKIP_RX = re.compile(r"private-events?|private-parties|book(ing)?-?(an?-)?event|rentals?|weddings?|careers?|jobs|"
                     r"press|gift|merch|shop|instagram|facebook|twitter|tiktok|youtube|mailto:|tel:", re.I)
EVENT_HREF = r"/(?:e|event|events|show|shows|concert|calendar|tickets?|performances?|artists?)/[^\"'#?]{3,}"


def _registry_urls(vid: str, R: pd.DataFrame) -> list[str]:
    r = R[(R.venue_id == vid)]
    order = {"venue_calendar": 0, "venue_website": 1, "third_party_listing": 2}
    r = r.assign(o=r.url_role.map(order)).sort_values(["o", "confidence"], ascending=[True, False])
    urls = []
    for u, role, plat in zip(r.url, r.url_role, r.platform):
        if role == "third_party_listing" and plat in ("donyc", "ohmyrockness", "resident_advisor", "songkick", None):
            continue
        if isinstance(u, str) and u.startswith(("http", "www")) or (isinstance(u, str) and "." in u and " " not in u):
            urls.append(u if u.startswith("http") else "https://" + u.lstrip("/"))
    return urls


def page_digest(f: Fetcher, url: str) -> tuple[dict, str]:
    t0 = time.time()
    p = f.get(url)
    s = summarize(url, p)
    s["seconds"] = round(time.time() - t0, 2)
    s["robots_blocked"] = p.blocked_by_robots
    body = p.body or ""
    if not body or p.status >= 400:
        return s, ""
    s["platforms"] = PF.platforms_in_html(body)
    soup = BeautifulSoup(body, "lxml")
    s["iframes"] = [urljoin(p.url, i.get("src") or i.get("data-src") or "") for i in soup.find_all("iframe")][:10]
    hrefs = [urljoin(p.url, a["href"]) for a in soup.find_all("a", href=True)]
    s["ticket_links"] = sorted({h for h in hrefs if PF.platform_of_url(h) in PF.TICKETING})[:15]
    s["api_hints"] = sorted(set(re.findall(r"https?://[^\"'\s<>]+(?:wp-json|/api/|graphql|\.ics|format=json|"
                                            r"calendar/ical|feeds?/)[^\"'\s<>]*", body)))[:15]
    s["skeleton"] = skeleton(body, EVENT_HREF, n=2)
    dates = [x.get("startDate") for x in s.get("jsonld_sample") or []]
    s["jsonld_dates"] = dates
    s["robots_disallowed"] = bool(p.robots_disallowed)
    s["own_dec_events"] = own_window_events(body, p.url, s.get("jsonld_sample") or [])
    return s, body


MONTHS_RX = r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|" \
            r"oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"


def own_window_events(body: str, page_url: str, jsonld: list[dict]) -> int:
    """How many events in the window (config/window.json) this page of the venue's own site shows: JSON-LD events dated in the window,
    or event links whose card text carries a window date (distinct link × date). A floor, not a census: calendars
    that load by script show none here."""
    from .settings import WINDOW_END, WINDOW_START
    from datetime import date
    from ..window import months
    ms = months()
    n_ld = sum(1 for x in jsonld if WINDOW_START.isoformat() <= str(x.get("startDate") or "")[:10] <= WINDOW_END.isoformat())
    abbr = {date(y, m, 1).strftime("%b").lower(): (y, m) for y, m in ms}
    by_num = {m: (y, m) for y, m in ms}
    soup = BeautifulSoup(body, "lxml")
    nums = "|".join(str(m) for _, m in ms)
    isos = "|".join(f"{y}-{m:02d}" for y, m in ms)
    date_rx = re.compile(rf"\b(?P<mon>{'|'.join(abbr)})[a-z]*\.?\s+(?P<d1>\d{{1,2}})\b|\b(?P<num>{nums})/(?P<d2>\d{{1,2}})\b|"
                         rf"(?P<iso>{isos})-(?P<d3>\d\d)", re.I)
    seen = set()
    for a in soup.find_all("a", href=True):
        if not re.search(EVENT_HREF, a["href"]):
            continue
        box, txt = a, ""
        for _ in range(4):
            box = box.parent or box
            txt = box.get_text(" ", strip=True)
            if len(txt) > 30:
                break
        if len(txt) > 600:
            txt = a.get_text(" ", strip=True)
        m = date_rx.search(txt)
        if m:
            y, mo = (abbr[m["mon"].lower()] if m["mon"] else by_num[int(m["num"])] if m["num"]
                     else tuple(int(v) for v in m["iso"].split("-")))
            try:
                d = date(y, mo, int(m["d1"] or m["d2"] or m["d3"]))
            except ValueError:
                continue
            if WINDOW_START <= d <= WINDOW_END:
                seen.add((urljoin(page_url, a["href"]).split("?")[0], d))
    return max(n_ld, len(seen))


def calendar_candidates(home_url: str, body: str) -> list[tuple[str, str]]:
    soup = BeautifulSoup(body, "lxml")
    out, seen = [], set()
    hh = PF.host(home_url)
    for a in soup.find_all("a", href=True):
        u = urljoin(home_url, a["href"]).split("#")[0]
        txt = a.get_text(" ", strip=True)[:40]
        if u in seen or SKIP_RX.search(u) or SKIP_RX.search(txt):
            continue
        same = PF.host(u) == hh
        plat = PF.platform_of_url(u)
        path = urlsplit(u).path
        if same and (CAL_RX.search(path) or CAL_RX.search(txt)) and not re.search(r"/(?:e|event|events)/[^/]+/[^/]+", path):
            out.append((u, f"linked from venue site ('{txt}')"))
            seen.add(u)
        elif plat in PF.TICKETING and re.search(r"/(?:venue|o|organizer|groups|promo|orgs?|v)/", path):
            out.append((u, f"linked from venue site ({plat} venue/organizer page)"))
            seen.add(u)
    # shortest same-site paths first (the calendar is usually /calendar or /events, not a deep link)
    out.sort(key=lambda x: (PF.host(x[0]) != hh, len(urlsplit(x[0]).path)))
    return out[:4]


def discover(venue_ids: list[str], names: dict[str, str]) -> pd.DataFrame:
    R = pd.read_parquet(DATA / "registry.parquet")
    hints = {}
    hp = CONFIG / "hints.yaml"
    if hp.exists():
        hints = yaml.safe_load(hp.read_text()) or {}
    # robots.txt read but not enforced (rule VS5): pages it disallows are fetched and flagged in the digest
    f = Fetcher("venuesite_discover", persist=False, obey_robots=False)
    rows, summary, now = [], [], datetime.now(timezone.utc).isoformat(timespec="seconds")
    (DATA / "probes").mkdir(parents=True, exist_ok=True)
    for vid in venue_ids:
        urls = list(dict.fromkeys(list(hints.get(vid, []) or []) + _registry_urls(vid, R)))
        dig = {"venue_id": vid, "venue_name": names.get(vid), "probed_at": now, "pages": []}
        tried = set()
        queue = [(u, "registry/hint") for u in urls[:3]]
        while queue and len(tried) < 7:
            u, why = queue.pop(0)
            if u in tried:
                continue
            tried.add(u)
            try:
                s, body = page_digest(f, u)
            except Exception as e:  # noqa: BLE001
                s, body = {"url": u, "error": f"{type(e).__name__}: {e}"[:200]}, ""
            s["why"] = why
            dig["pages"].append(s)
            st = ("blocked" if s.get("robots_blocked") or s.get("blocked") else
                  "ok" if body else "no_calendar")
            role = ("third_party_listing" if PF.platform_of_url(s.get("final_url") or u) in PF.TICKETING else
                    "venue_calendar" if (s.get("jsonld_events") or 0) > 0 or CAL_RX.search(urlsplit(u).path)
                    else "venue_website")
            plats = s.get("platforms") or []
            if s.get("ticket_links"):
                plats = plats + sorted({PF.platform_of_url(t) for t in s["ticket_links"]} - {None})
            if PF.platform_of_url(s.get("final_url") or u):
                plats = [PF.platform_of_url(s.get("final_url") or u)] + plats
            rows.append(dict(venue_id=vid, venue_name=names.get(vid), name_flag="shown", url=s.get("final_url") or u,
                             url_role=role, platform=(PF.platform_of_url(u) or (plats[0] if plats else None)),
                             confidence=0.9 if why.startswith("linked") else 0.7,
                             evidence=f"{why}; HTTP {s.get('status')}; jsonld events {s.get('jsonld_events')}; "
                                      f"platforms {','.join(plats[:4]) or '-'}",
                             first_seen=now[:10], last_checked=now[:10], status=st,
                             own_dec_events=s.get("own_dec_events"), robots_disallowed=s.get("robots_disallowed"),
                             page_platforms=",".join(dict.fromkeys(plats))))
            if body and why == "registry/hint":
                for cu, cwhy in calendar_candidates(s.get("final_url") or u, body):
                    queue.append((cu, cwhy))
                for fr in s.get("iframes") or []:
                    if PF.platform_of_url(fr) or "calendar.google" in fr:
                        queue.append((fr, "embedded on venue site (iframe)"))
        allp = [p for pg in dig["pages"] for p in (pg.get("platforms") or [])] + \
            [PF.platform_of_url(t) for pg in dig["pages"] for t in (pg.get("ticket_links") or [])] + \
            [PF.platform_of_url(pg.get("final_url") or pg.get("url")) for pg in dig["pages"]]
        allp = [p for p in dict.fromkeys(allp) if p]
        grp, coll = PF.group_of(allp)
        blocked = all((pg.get("status") or 0) in (0, 403, 429, -1) or pg.get("blocked") for pg in dig["pages"]) \
            if dig["pages"] else True
        dig.update(group=grp, collector=coll, platforms=allp, blocked=blocked,
                   own_dec_events=max([pg.get("own_dec_events") or 0 for pg in dig["pages"]] or [0]))
        head = {k: dig[k] for k in ("venue_id", "venue_name", "probed_at", "group", "collector", "platforms", "blocked",
                                    "own_dec_events") if k in dig}
        dig = {**head, **{k: v for k, v in dig.items() if k not in head}}   # summary first: survives truncation
        txt = json.dumps(dig, indent=1, default=str)
        if len(txt) > 120000:                 # drop page skeletons before truncating
            dig["pages"] = [{k: v for k, v in pg.items() if k != "skeleton"} for pg in dig["pages"]]
            txt = json.dumps(dig, indent=1, default=str)
        (DATA / "probes" / f"{vid}.json").write_text(txt[:120000])
        summary.append({"venue_id": vid, "venue_name": names.get(vid), "group": grp, "collector": coll,
                        "platforms": ",".join(allp[:8]), "blocked": blocked, "own_dec_events": dig["own_dec_events"],
                        "probed_at": now})
        print(vid, names.get(vid), [(p.get("url"), p.get("status"), p.get("jsonld_events"), p.get("platforms"))
                                    for p in dig["pages"]], flush=True)
    D = pd.DataFrame(rows)
    (DATA / "discovery").mkdir(parents=True, exist_ok=True)
    tag = f"{now[:19].replace(':', '')}_{venue_ids[0] if venue_ids else 'none'}"   # parallel jobs: one file each
    D.to_parquet(DATA / "discovery" / f"{tag}.parquet", index=False)
    S = pd.DataFrame(summary)
    S.to_csv(DATA / "discovery" / f"summary_{tag}.csv", index=False)
    fn = DATA / "discovery_summary.csv"
    if fn.exists():
        old = pd.read_csv(fn, dtype=str)
        S = pd.concat([old[~old.venue_id.isin(S.venue_id)], S.astype(str)], ignore_index=True)
    S.to_csv(fn, index=False)
    print("fetch stats", f.stats)
    return D
