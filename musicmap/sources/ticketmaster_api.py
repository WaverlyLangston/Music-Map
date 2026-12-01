"""Optional: Ticketmaster Discovery API (needs TICKETMASTER_API_KEY). Public TM pages disallow bots."""
from __future__ import annotations

from .. import config
from ..fetch import Fetcher

API = "https://app.ticketmaster.com/discovery/v2/events.json"


def pilot_events(pages: int = 10):
    f = Fetcher("ticketmaster_api", min_interval=0.3)
    leads, events = [], []
    for page in range(pages):
        p = f.get(API, params={"apikey": config.TICKETMASTER_KEY, "latlong": "40.7235,-73.985", "radius": 3,
                               "unit": "km", "classificationName": "music", "size": 200, "page": page,
                               "sort": "date,asc"}, max_age_h=12, check_robots=False)
        if not p.ok:
            break
        evs = p.json().get("_embedded", {}).get("events", [])
        for e in evs:
            v = (e.get("_embedded", {}).get("venues") or [{}])[0]
            addr = ", ".join(x for x in [(v.get("address") or {}).get("line1"), (v.get("city") or {}).get("name")] if x)
            vrec = {"venue_name": v.get("name"), "venue_url": f"tm:{v.get('id')}",
                    "venue_address": {"full": addr, "postal_code": v.get("postalCode"),
                                      "lat": float((v.get("location") or {}).get("latitude", "nan")),
                                      "lon": float((v.get("location") or {}).get("longitude", "nan"))}}
            st = e.get("dates", {}).get("start", {})
            pr = (e.get("priceRanges") or [{}])[0]
            ev = {"parser": "ticketmaster_api", "title": e.get("name"),
                  "start": st.get("dateTime") or st.get("localDate"),
                  "status": {"cancelled": "cancelled", "postponed": "postponed", "rescheduled": "rescheduled"}.get(
                      e.get("dates", {}).get("status", {}).get("code")),
                  "artists": [a["name"] for a in e.get("_embedded", {}).get("attractions", [])],
                  "price_min": pr.get("min"), "price_max": pr.get("max"), "ticket_url": e.get("url"),
                  "event_url": e.get("url"), "source": "ticketmaster", "fetched_at": p.fetched_at, **vrec}
            events.append(ev)
            from .leads import lead_from_event
            leads.append(lead_from_event("ticketmaster", ev))
        if len(evs) < 200:
            break
    return leads, events
