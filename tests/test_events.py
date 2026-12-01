import os, sys
os.environ["MUSICMAP_OFFLINE"] = "1"
from datetime import datetime, timedelta
import pandas as pd
from musicmap import config
from musicmap.events import pipeline as P
from musicmap.events.artists import split_title
from musicmap.events.parsers import jsonld_events

D0 = (datetime.now(config.TZ) + timedelta(days=1)).date()


def rec(**kw):
    base = dict(venue_id="v1", room_id=None, artists=[], fetched_at="2026-12-01T10:00:00+00:00", status=None)
    base.update(kw); return base


def test_event_day_boundary():
    dt, known = P.parse_dt(f"{D0}T01:30:00-05:00")
    assert P.event_day(dt, known) == D0 - timedelta(days=1)   # 1:30am belongs to the previous night
    dt, known = P.parse_dt(f"{D0}T06:30:00-05:00")
    assert P.event_day(dt, known) == D0


def test_dedupe_and_field_resolution():
    recs = [
        rec(source="venue_site", tier=1, title="Big Thief w/ Florist", start=f"{D0}T20:00:00", price_min=25.0,
            source_url="https://venue/1"),
        rec(source="songkick", tier=3, title="Big Thief", artists=["Big Thief", "Florist"], start=f"{D0}T19:30:00",
            ticket_url="https://tix/1", price_min=30.0, age_restriction="21+", source_url="https://sk/1"),
        rec(source="dice", tier=3, title="BIG THIEF", start=f"{D0}T20:00:00", status="cancelled", source_url="https://dice/1"),
        rec(source="venue_site", tier=1, title="Late Night Jazz Jam", start=f"{D0}T23:30:00", source_url="https://venue/2"),
    ]
    D = P.dedupe(P.normalize(recs))
    E, D = P.resolve(D)
    assert len(E) == 2, E[["title", "starts_at"]]
    bt = E[E["title"].str.contains("Big Thief")].iloc[0]
    assert bt["status"] == "cancelled"                     # cancellation from any source wins
    assert bt["price_min"] == 25.0                         # venue site beats listing
    assert bt["ticket_url"] == "https://tix/1"             # filled from lower tier when tier 1 lacks it
    assert bt["age_restriction"] == "21+"
    assert bt["starts_at"].hour == 20
    assert bt["artists"] == ["Big Thief", "Florist"]
    assert len(D) == 4 and D["event_id"].notna().all()     # every raw record kept


def test_split_title():
    assert split_title("Mercury East Presents: Hand Habits w/ Lomelda") == ["Hand Habits", "Lomelda"]
    assert split_title("Monday Night Open Mic") == []


def test_jsonld_parse():
    html = """<script type="application/ld+json">{"@context":"https://schema.org","@type":"MusicEvent",
    "name":"Hand Habits","startDate":"2026-12-02T19:00","doorTime":"2026-12-02T18:30",
    "location":{"@type":"MusicVenue","name":"Mercury Lounge","address":{"@type":"PostalAddress",
    "streetAddress":"217 E Houston St","addressLocality":"New York","postalCode":"10002"}},
    "offers":{"@type":"Offer","price":"18","url":"https://t/1"},
    "performer":[{"@type":"MusicGroup","name":"Hand Habits"},{"@type":"MusicGroup","name":"Lomelda"}],
    "description":"Doors 6:30pm. $18 adv / $20 dos. 21+ only. A very long description that we must not republish in full. """ + "x"*400 + """"}</script>"""
    e = jsonld_events(html, "https://x")[0]
    assert e["venue_address"]["postal_code"] == "10002" and e["price_min"] == 18 and e["artists"] == ["Hand Habits", "Lomelda"]
    assert e["age_restriction"] == "21+" and e["price_door"] == 20 and len(e["description_excerpt"]) <= 200
