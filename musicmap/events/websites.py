"""Venue website discovery: find each venue's events page, its ticketing platform(s),
contact email and social links (URLs only)."""
from __future__ import annotations

import json
import re
from urllib.parse import urljoin, urlsplit

import pandas as pd
from bs4 import BeautifulSoup

from .. import config
from ..fetch import Fetcher
from .parsers import detect_platforms, jsonld_events

EVENTS_LINK_RX = re.compile(r"(events?|calendar|shows?|schedule|tickets|line-?up|whats-?on|concerts|music|performances|upcoming)", re.I)
SOCIAL_RX = re.compile(r"https?://(www\.)?(instagram\.com|facebook\.com|tiktok\.com|x\.com|twitter\.com|youtube\.com|bandcamp\.com|soundcloud\.com)/[^\s\"'<>]+", re.I)
EMAIL_RX = re.compile(r"mailto:([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})")


def _norm_url(u: str) -> str:
    return u if "://" in u else "https://" + u


def analyze_site(f: Fetcher, website: str) -> dict:
    home = f.get(_norm_url(website), max_age_h=24 * 7)
    rec = {"website": website, "home_status": home.status, "robots_blocked": home.blocked_by_robots}
    if not home.ok:
        return rec
    soup = BeautifulSoup(home.body, "lxml")
    host = urlsplit(home.url).netloc
    links = []
    for a in soup.find_all("a", href=True):
        href = urljoin(home.url, a["href"])
        txt = a.get_text(" ", strip=True)
        if EVENTS_LINK_RX.search(txt) or EVENTS_LINK_RX.search(urlsplit(href).path):
            links.append(href)
    socials = sorted({m.group(0).rstrip("/").split("?")[0] for m in SOCIAL_RX.finditer(home.body)})
    social_map = {}
    for u in socials:
        k = urlsplit(u).netloc.replace("www.", "").split(".")[0]
        if k not in social_map and not re.search(r"/(sharer|share|intent|plugins|tr)\b", u):
            social_map[k] = u
    emails = sorted(set(EMAIL_RX.findall(home.body)))
    candidates = [home.url] + [l for l in dict.fromkeys(links) if urlsplit(l).netloc in (host, "")][:6] + \
                 [l for l in dict.fromkeys(links) if urlsplit(l).netloc not in (host, "")][:3]
    best = {"url": None, "n": -1, "platforms": []}
    platforms = set(detect_platforms(home.body))
    for u in candidates:
        p = home if u == home.url else f.get(u, max_age_h=24)
        if not p.ok:
            continue
        evs = jsonld_events(p.body, u)
        pl = detect_platforms(p.body)
        from .platforms import tw_wordpress, wp_featured_cards
        if "tw_wordpress" in pl:
            evs += tw_wordpress(f, u, p.body)
        if "wp_featured_cards" in pl:
            evs += wp_featured_cards(f, u, p.body)
        platforms.update(pl)
        if len(evs) > best["n"] or (best["n"] == 0 and pl and not best["platforms"]):
            best = {"url": u, "n": len(evs), "platforms": pl}
    rec.update(events_url=best["url"], jsonld_events_on_best=max(best["n"], 0),
               platforms=sorted(platforms), socials=json.dumps(social_map) if social_map else None,
               email=emails[0] if emails else None, candidate_links=json.dumps(candidates[:10]))
    return rec


def run() -> dict:
    V = pd.read_parquet(config.DATA / "venues.parquet")
    f = Fetcher("venue_sites", min_interval=3)
    recs = []
    for _, v in V[V["website"].notna()].iterrows():
        r = analyze_site(f, v["website"])
        r["venue_id"] = v["venue_id"]
        recs.append(r)
        print(v["name"], {k: r.get(k) for k in ("events_url", "jsonld_events_on_best", "platforms")}, flush=True)
    S = pd.DataFrame(recs)
    S.to_parquet(config.DATA / "venue_sites.parquet", index=False)
    # enrich venues with email + socials found on their own site
    if len(S):
        m = S.set_index("venue_id")
        V["email"] = V["venue_id"].map(m["email"]).fillna(V["email"]) if "email" in m else V["email"]
        V["socials"] = [(json.dumps({**json.loads(a if isinstance(a, str) else "{}"), **json.loads(b)}) if isinstance(b, str) else a)
                        for a, b in zip(V["socials"], V["venue_id"].map(m.get("socials", pd.Series(dtype=object))))]
        V.to_parquet(config.DATA / "venues.parquet", index=False)
    plat = pd.Series([p for ps in S.get("platforms", []) if ps is not None and not isinstance(ps, float) for p in list(ps)]).value_counts().to_dict() if len(S) else {}
    return {"venues_with_website": int(len(S)), "home_ok": int((S["home_status"] == 200).sum()) if len(S) else 0,
            "with_jsonld_events": int((S.get("jsonld_events_on_best", pd.Series(dtype=int)).fillna(0) > 0).sum()) if len(S) else 0,
            "platforms": plat, "robots_blocked": int(S["robots_blocked"].sum()) if len(S) else 0}
