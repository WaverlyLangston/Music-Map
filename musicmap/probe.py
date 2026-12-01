"""Reachability + parseability probe. Run in GitHub Actions first, before building on it.

For each target: robots verdict, HTTP status, bytes, JSON-LD event count,
__NEXT_DATA__ presence, detected ticketing platforms.
"""
from __future__ import annotations

import json
import time
from datetime import datetime, timezone

from . import config
from .events.parsers import detect_platforms, jsonld_events, next_data
from .fetch import Fetcher

TARGETS = {
    # event / listing sources (lead discovery + lowest-priority event source)
    "dice_browse": "https://dice.fm/browse/new_york",
    "dice_robots_sitemaps": "https://dice.fm/robots.txt",
    "eventbrite_search": "https://www.eventbrite.com/d/ny--new-york/music--events/",
    "songkick_metro": "https://www.songkick.com/metro-areas/7644-us-new-york-nyc",
    "ra_clubs": "https://ra.co/clubs/us/newyork",
    "ra_events": "https://ra.co/events/us/newyork",
    "donyc_today": "https://donyc.com/events/today",
    "donyc_venues": "https://donyc.com/venues",
    "ohmyrockness_shows": "https://www.ohmyrockness.com/shows",
    "ohmyrockness_venues": "https://www.ohmyrockness.com/venues/all",
    "bandsintown_city": "https://www.bandsintown.com/c/new-york-ny",
    "ticketmaster_discover": "https://www.ticketmaster.com/discover/concerts/new-york",
    "hothousejazz": "https://www.hothousejazz.com/",
    "nycjazzrecord": "https://nycjazzrecord.com/",
    # sample of pilot-area venue sites (first-priority event source)
    "venue_mercury_east": "https://www.mercuryeastpresents.com/",
    "venue_arlenes": "https://arlenesgrocery.net/",
    "venue_pianos": "https://www.pianosnyc.com/",
    "venue_berlin": "https://www.berlinundera.com/",
    "venue_nublu": "https://nublu.net/",
    "venue_drom": "https://dromnyc.com/",
    "venue_webster": "https://www.websterhall.com/",
    "venue_bowery_electric": "https://www.theboweryelectric.com/",
    "venue_rockwood": "https://www.rockwoodmusichall.com/",
    "venue_nuyorican": "https://www.nuyorican.org/",
    # APIs
    "geosearch": "https://geosearch.planninglabs.nyc/v2/search?text=217%20E%20Houston%20St%20Manhattan&size=1",
    "musicbrainz": "https://musicbrainz.org/ws/2/artist?query=artist:%22Yo%20La%20Tengo%22&fmt=json&limit=1",
    "overpass_status": "https://overpass-api.de/api/status",
    "nyc_opendata": "https://data.cityofnewyork.us/resource/pri4-ifjk.json?$limit=1",
    "ny_opendata": "https://data.ny.gov/resource/9s3h-dpkz.json?$limit=1",
}

API_KEYS = {"geosearch", "musicbrainz", "overpass_status", "nyc_opendata", "ny_opendata"}


def run() -> dict:
    f = Fetcher("probe", min_interval=1.0)
    results = {}
    for name, url in TARGETS.items():
        t0 = time.time()
        allowed = True if name in API_KEYS else f.allowed(url)
        rec = {"url": url, "robots_allowed": allowed}
        if allowed or name.endswith("robots_sitemaps"):
            p = f.get(url, check_robots=False if name in API_KEYS or name.endswith("robots_sitemaps") else True)
            body = p.body or ""
            rec.update(status=p.status, bytes=len(body), secs=round(time.time() - t0, 1))
            if p.ok and "html" in (p.content_type or "html"):
                evs = jsonld_events(body, url)
                rec.update(jsonld_events=len(evs),
                           jsonld_venues=len({e["venue_name"] for e in evs if e.get("venue_name")}),
                           next_data=next_data(body) is not None,
                           platforms=detect_platforms(body),
                           sample_event=(evs[0] if evs else None))
            if name.endswith("robots_sitemaps"):
                rec["sitemaps"] = [l.split(":", 1)[1].strip() for l in body.splitlines() if l.lower().startswith("sitemap:")]
            if p.status in (403, 429, 503):
                rec["note"] = "likely bot protection / rate limit"
        results[name] = rec
        print(name, json.dumps({k: v for k, v in rec.items() if k != "sample_event"}), flush=True)
    report = {"run_at": datetime.now(timezone.utc).isoformat(), "user_agent": config.USER_AGENT,
              "results": results, "fetch_stats": f.stats}
    out = config.DATA / "probe"
    out.mkdir(exist_ok=True)
    (out / "report.json").write_text(json.dumps(report, indent=2, default=str))
    return report


if __name__ == "__main__":
    run()
