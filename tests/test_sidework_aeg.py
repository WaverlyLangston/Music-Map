"""Side work (vet-venue-map-work): the shared AEG Presents adapter (musicmap/venuesite/plat/aeg.py).
Fixture tests/fixtures/venuesites/aeg_events.json is a small hand-made file in the shape of the AEG JSON files
(json/events/<n>/events.json and the Bowery all-regions file); no network."""
import json
from pathlib import Path

from musicmap.venuesite.plat import aeg

FX = json.loads((Path(__file__).parent / "fixtures/venuesites/aeg_events.json").read_text())["events"]


def items(**cfg):
    cfg.setdefault("event_url", "https://site.example/events/detail?event_id={id}")
    return {i["source_event_id"]: i for i in aeg.items_from(FX, cfg, "https://site.example/calendar", "2026-12-14T00:00Z")}


def test_venue_filter_window_and_dates():
    r = items(aeg_venue_ids=["128735"])
    assert set(r) == {"9002", "9003", "9004"}          # other venue, TBD date and January dropped
    assert set(items()) == {"9001", "9002", "9003", "9004", "9005", "9008"}


def test_times_ticket_and_no_price():
    i = items(aeg_venue_ids=["101385"])["9008"]
    assert i["start"] == "2026-12-31T22:30:00" and i["doors"] == "2026-12-31T21:30:00"
    assert i["ticket_url"] == "https://www.axs.com/events/9008/x-tickets?skin=websterhall"
    assert i["ticket_platform"] == "axs"
    assert i["event_url"] == "https://site.example/events/detail?event_id=9008"
    assert not any(k.startswith("price") for k in i) and "free" not in i      # '$0' placeholders: no price
    assert i["extras"]["presented_by"] == "Club 90s presents"
    assert i["performers"] == []                                               # theme night: nothing guessed
    assert i["age_text"] == "21 & Over" and i["status_text"] is None


def test_anchored_headliner_with_links_and_support_line():
    i = items(aeg_venue_ids=["126144"])["9001"]
    assert i["event_name"] == "William Black New Year's Eve"
    assert [(p["name"], p["role"]) for p in i["performers"]] == [
        ("William Black", "headliner"), ("SPORTMODE", "support"), ("echod", "support")]
    assert i["performers"][0]["links"] == {"website": "https://william.black/",
                                           "instagram": "https://www.instagram.com/williamblack/"}


def test_plain_title_is_not_a_performer():
    r = items(aeg_venue_ids=["128735"])
    assert r["9002"]["performers"] == []                       # 'Vernon Reid from Living Colour' -> left blank
    assert [p["name"] for p in r["9003"]["performers"]] == ["SBCW WRESTLING", "Contract", "SAMSARA", "Uncle Skunk"]
    assert all(p["role"] == "support" for p in r["9003"]["performers"])


def test_status_and_raw_price_kept_in_extras():
    i = items(aeg_venue_ids=["128735"])["9004"]
    assert i["status_text"] == "Cancelled"
    assert i["extras"]["aeg_price_low"] == "$25.00"


def test_support_names():
    s = aeg.support_names
    assert s("Dr. Srimix, DJ Anupya, and Sidd Kel") == ["Dr. Srimix", "DJ Anupya", "Sidd Kel"]
    assert s("No Signal (FROSTTOP x RemK)") == ["No Signal"]
    assert s("with special guests Touché Amoré") == ["Touché Amoré"]
    assert s("Beefheart & McQuinn") == []                     # one act or two: not guessed
    assert s("with a performance by Onyx Ondyx") == []
    assert s("7pm - 11pm") == [] and s(None) == []


def test_build_contract():
    from musicmap.venuesite.extract import build
    obs, _ = build(list(items(aeg_venue_ids=["128735", "126144"]).values()), venue_id="v_x", run_id="r",
                   fetched_at="2026-12-14T00:00Z", tier=2, adapter="aeg", adapter_version=aeg.VERSION,
                   config_version=1, url_role="venue_calendar")
    by = {o["source_event_id"]: o for o in obs}
    assert by["9001"]["start_local"] == "22:00" and by["9001"]["doors_local"] == "22:00"
    assert by["9004"]["status"] == "cancelled"
    assert all(o["price_min"] is None and not o["free"] for o in obs)
    perf = json.loads(by["9003"]["performers"])
    assert [p["role"] for p in perf] == ["support"] * 4        # no headliner invented from the title


def test_ticket_skin_setting_when_file_has_none():
    e = {**FX[1], "venue": {**FX[1]["venue"], "skinCode": None}}
    assert aeg.ticket_link(e) == "https://www.axs.com/events/9002/x-tickets"
    assert aeg.ticket_link(e, {"ticket_skin": "racket"}) == "https://www.axs.com/events/9002/x-tickets?skin=racket"
