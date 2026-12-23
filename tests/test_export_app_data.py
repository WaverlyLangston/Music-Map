"""App data export: time parsing, calendar day of after-midnight starts, and the event-name rule."""
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "export_app_data", Path(__file__).resolve().parent.parent / "scripts" / "export_app_data.py")
ex = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ex)


def test_parse_time():
    assert ex.parse_time("8 pm") == "20:00"
    assert ex.parse_time("7:30 pm") == "19:30"
    assert ex.parse_time("12 am") == "00:00"
    assert ex.parse_time("12:30 am") == "00:30"
    assert ex.parse_time("12 pm") == "12:00"
    assert ex.parse_time("11 am") == "11:00"
    assert ex.parse_time("11:55 PM") == "23:55"
    assert ex.parse_time("20:15") == "20:15"
    assert ex.parse_time(None) is None
    assert ex.parse_time(float("nan")) is None
    assert ex.parse_time("TBA") is None
    assert ex.parse_time("13 pm") is None


def test_start_at_calendar_day():
    assert ex.start_at("2026-12-12", "20:00", None) == "2026-12-12T20:00"
    assert ex.start_at("2026-12-12", None, "19:00") == "2026-12-12T19:00"
    # after-midnight starts belong to the night of `date`: the real calendar day is the next one
    assert ex.start_at("2026-12-12", "00:30", None) == "2026-12-13T00:30"
    assert ex.start_at("2026-12-31", "01:00", None) == "2027-01-01T01:00"
    # morning shows from 6 am on are on `date` itself (GatherNYC 11 am Sunday concerts)
    assert ex.start_at("2026-12-27", "11:00", None) == "2026-12-27T11:00"
    assert ex.start_at("2026-12-27", None, None) is None


def test_name_rule():
    j = ex.is_just_performers
    assert j("Postergirl", ["postergirl", "Diamanta"])                        # subset, case
    assert j("Birdland Big Band", ["The Birdland Big Band"])                  # leading 'the'
    assert j("Jon Madof Trio with Yoshie Fruchter, Nate Rappaport",
             ["Jon Madof Trio", "Yoshie Fruchter", "Nate Rappaport"])        # concatenation
    assert j("Emma Ruth Rundle, Cinder Well", ["Emma Ruth Rundle", "Cinder Well"])
    assert j("Real Young + Lazy Horse", ["Real Young & Lazy Horse"])
    assert j("Beyoncé", ["Beyonce"])                                          # accents folded
    assert not j("Emily Braden Trio", ["Emily Braden", "Ron Affif"])          # extra word 'Trio'
    assert not j("Holiday Spectacular: Headcase, Blush", ["Blush"])
    assert not j("Jazz Brunch", [])
    assert j("", ["A"])


def test_cards_tolerant():
    cards = ex.parse_cards('[{"performer_id": "pf_1", "name": "X", "role": NaN}]')
    assert cards[0]["performer_id"] == "pf_1"
    assert ex.parse_cards(float("nan")) == []
    assert ex.parse_cards("not json") == []


def test_show_block_is_ready_to_display():
    import pandas as pd
    pts = pd.DataFrame([
        dict(event_id="e1", venue_id="v1", lat=40.7, lon=-74.0, event_name="Kenny Barron Trio", date="2026-12-12",
             start="7:30 pm", doors=None, times_text="7:30, 9:30 pm", performers="Kenny Barron Trio",
             performer_cards=None, ticket_url="dice.fm/x", info_url=None, price="$45–55", status=None,
             venue_name="Village Vanguard", venue_address="178 7th Ave S", venue_website=None, borough="Manhattan"),
        dict(event_id="e2", venue_id="v1", lat=40.7, lon=-74.0, event_name="Holiday Jam", date="2026-12-13",
             start=None, doors=None, times_text=None, performers="A · B · C · D", performer_cards=None,
             ticket_url=None, info_url=None, price=None, status=None, venue_name="Village Vanguard",
             venue_address="178 7th Ave S", venue_website=None, borough="Manhattan"),
    ])
    out = ex.build(pts, pd.DataFrame(columns=["performer_id"]), None, None)
    a, b = (e["show"] for e in out["events"])
    assert a["name"] is None and a["performers"] == "Kenny Barron Trio"     # name only repeats the performer
    assert a["time"] == "7:30 & 9:30 PM" and a["cardTime"] == "7:30 PM" and a["price"] == "$45–55"
    assert a["link"] == {"href": "https://dice.fm/x", "label": "tickets"}
    assert b["name"] == "Holiday Jam" and b["performers"] == "A, B, C + 1 more" and b["card"] == "A, B"
    assert b["time"] == "time not listed" and b["price"] == "price not listed" and b["link"] is None


def test_quiet_venues_need_two_music_listings_and_a_live_site():
    import pandas as pd

    row = dict(address="1 A St, New York, NY 10001", borough="Manhattan", lat=40.7, lon=-73.9, website=None, site_status="live")
    core = pd.DataFrame([dict(row, venue_id=i, name=i.upper()) for i in ("a", "b", "c", "d", "e")])
    core.loc[core.venue_id == "d", "site_status"] = "dead"
    src = {"a": '["songkick", "donyc"]', "b": '["venue_sites", "songkick"]', "c": '["donyc", "donyc_sitemap"]',
           "d": '["songkick", "dice"]', "e": '["songkick", "dice"]'}
    assert [v["id"] for v in ex.quiet_venues(core, src, {"e"})] == ["a"]
