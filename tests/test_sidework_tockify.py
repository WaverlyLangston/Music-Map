"""Side work (vet-venue-map-work): the shared Tockify adapter (musicmap/venuesite/plat/tockify.py).
Fixture tests/fixtures/venuesites/tockify_events.json is a small hand-made file in the shape of Tockify's public
event feed (api/ngevent); no network."""
import json
from pathlib import Path

from musicmap.venuesite.plat import tockify

FX = json.loads((Path(__file__).parent / "fixtures/venuesites/tockify_events.json").read_text())["events"]


def items(**cfg):
    cfg.setdefault("calname", "cal")
    return {i["source_event_id"]: i for i in tockify.items_from(FX, cfg, "https://venue.example/calendar",
                                                                "2026-12-14T00:00Z")}


def test_window_dedupe_and_local_times():
    r = items()
    assert "215-1799884800000" not in r                         # January dropped
    assert len([k for k in r if k.startswith("7029-")]) == 1    # same occurrence on two pages kept once
    i = r["7030-1797303600000"]
    assert i["start"] == "2026-12-14T22:00:00" and i["end"] == "2026-12-15T01:00:00"
    assert i["event_url"] == "https://tockify.com/cal/detail/7030/1797303600000"
    late = r["7031-1797314400000"]
    assert late["start"] == "2026-12-15T01:00:00"               # the shared extract step files it on Dec 14's night


def test_all_day_and_status():
    r = items()
    closed = next(i for i in r.values() if i["title"] == "Closed 4 Christmas")
    assert closed["start"] is None and closed["date"] == "2026-12-24"
    c = r["216-1797552000000"]
    assert c["status_text"] == "cancelled" and c["ticket_url"] == "https://www.eventbrite.com/e/123"


def test_no_performers_without_lineup_setting():
    assert all(i["performers"] == [] for i in items().values())
    assert not any(k.startswith("price") for i in items().values() for k in i)


def test_lineup_name_dash_instrument():
    r = items(lineup="name_dash_instrument")
    a = r["214-1797469200000"]["performers"]
    assert [(p["name"], p["role"], p["instrument"]) for p in a] == [
        ("Stephan Crump", "headliner", "Bass"), ("Darius Jones", "band", "Alto Sax"),
        ("Eric McPherson", "band", "Drums")]
    b = r["213-1797296400000"]["performers"]
    assert [p["role"] for p in b] == ["band", "band", "band"]          # group title: no headliner guessed


def test_lineup_all_or_nothing():
    assert tockify.lineup("Back on Saturday nights! 8pm until 1am.") == []
    assert tockify.lineup("Charlotte Greve - Alto Sax and friends") == []


def test_repeat_occurrence_url_keeps_rid():
    i = items()["7031-1797314400000"]
    assert i["event_url"] == "https://tockify.com/cal/detail/7031/1797314400000/32"
