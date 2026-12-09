"""Venue-site batch: Wix sites and ticket widgets (Viewcy, VenuePilot, Eventbrite organizer, Zinc Bar)."""
import json
from pathlib import Path

from musicmap.venuesite.extract import build

FX = Path(__file__).parent / "fixtures/venuesites"


def _b(items, vid):
    return build(items, venue_id=vid, run_id="t", fetched_at="x", tier=2, adapter="t", adapter_version=1,
                 config_version=1, url_role="venue_calendar")[0]


def test_viewcy_sets_price_free():
    from musicmap.venuesite.plat.viewcy import items_from
    o = _b(items_from(json.loads((FX / "viewcy_courses.json").read_text()), "https://www.viewcy.com/api/o/x/courses"),
           "v_df6f501425d8")
    assert len(o) == 4
    m = o[0]
    assert (m["date"], m["start_local"], m["end_local"]) == ("2026-12-07", "19:00", "20:30")
    assert m["price_min"] == 20 and m["price_raw"] == "$20 suggested" and m["free"] is None
    assert m["title"] == "MUSICS" and m["ticket_url"] == "https://www.viewcy.com/event/musics_41"
    assert m["performers"] is None
    assert [(x["date"], x["start_local"]) for x in o[1:3]] == [("2026-12-07", "19:30"), ("2026-12-07", "21:00")]
    assert o[1]["price_min"] is None and o[1]["performers"] is None      # names only in the title: not split
    assert json.loads(o[1]["extras"])["ticket_prices"][0]["price"] == "27.08"
    assert o[3]["free"] is True and o[3]["start_local"] == "18:00"


def test_venuepilot_bitterend():
    from musicmap.venuesite.plat.venuepilot import items_from
    j = json.loads((FX / "venuepilot_bitterend.json").read_text())
    cfg = {"display_time": "start", "event_url": "https://bitterend.com/#/events/{id}"}
    o = _b(items_from(j["data"]["paginatedEvents"]["collection"], cfg, "https://bitterend.com/"), "v_2eb63c71f7e1")
    assert [(x["date"], x["start_local"], x["doors_local"]) for x in o] == [("2026-12-01", "19:30", "18:30"),
                                                                             ("2026-12-08", "19:00", "18:30")]
    assert o[0]["performers"] is None and o[0]["price_min"] is None and o[0]["age_restriction"] == "allages"
    assert o[0]["ticket_url"].startswith("https://tickets.venuepilot.com/e/") and o[0]["event_url"].endswith("/192367")
    p = json.loads(o[1]["performers"])
    assert [x["name"] for x in p] == ["Route One", "Seth David Branitz", "Terry Seidl"]   # v2: + support line
    assert o[1]["performers_raw"] == "w/Route One,Seth David Branitz,Terry Seidl"
    assert o[1]["age_restriction"] == "allages" or o[1]["age_restriction"] == "all ages"
    assert o[1]["status"] == "scheduled"


def test_eventbrite_org_cafewha():
    from musicmap.venuesite.plat.eventbrite_org import items_from
    j = json.loads((FX / "eventbrite_org_cafewha.json").read_text())
    o = _b(items_from(j["events"], {"venue_match": "wha"}, "https://www.eventbrite.com/o/cafe-wha-35169766023"),
           "v_e6e617700a49")
    assert len(o) == 2
    assert (o[0]["date"], o[0]["start_local"], o[0]["end_local"]) == ("2026-12-09", "18:30", None)
    assert o[0]["price_min"] == 38.49 and o[0]["title"] == "Lou Diamond Phillips with Cowboy Sweetheart"
    assert o[0]["performers"] is None and o[0]["ticket_url"].endswith("-2003979307053")
    assert o[1]["status"] == "sold_out" and o[1]["price_min"] == 0 and o[1]["price_max"] == 25.95
    assert o[1]["free"] is None and "?" not in o[1]["ticket_url"]


def test_zincbar_showtimes():
    from musicmap.venuesite.bespoke.zincbar import parse_event
    j = json.loads((FX / "tribe_zincbar.json").read_text())
    its = [i for e in j["events"] for i in parse_event(e, "https://www.zincbar.com/wp-json/tribe/events/v1/events")]
    o = _b(its, "v_eeb3b10ce2d4")
    assert [(x["title"], x["date"], x["start_local"]) for x in o] == [
        ("Marta Sánchez Quartet", "2026-12-09", "19:00"), ("Marta Sánchez Quartet", "2026-12-09", "20:30"),
        ("Bryan Eng Trio", "2026-12-09", "22:00"), ("Vandoren Holiday Sax Section", "2026-12-07", "19:00")]
    assert all(x["price_min"] == 35 for x in o) and o[0]["price_door"] == 35
    assert all(x["performers"] is None and x["ticket_url"] is None for x in o)
    assert o[0]["obs_id"] != o[1]["obs_id"]


def test_viewcy_inline_lineups():
    from musicmap.venuesite.plat.viewcy import inline_lineup
    f = lambda ls: [(x["name"], x["instrument"]) for x in inline_lineup(ls)]
    assert f(["With Olli Soikkeli - guitar; Eduardo Belo - bass and Brad Brose - guitar."]) == [
        ("Olli Soikkeli", "guitar"), ("Eduardo Belo", "bass"), ("Brad Brose", "guitar")]
    assert f(["Aurora Nealand (Misc reeds); Jared Engel (bass), Josh Dunn (guitar),"])[2] == ("Josh Dunn", "guitar")
    assert f(["Featuring Rodney Chapman / saxophones w/ Logan Clark / bass and Adam Wacks /drums"])[2] == ("Adam Wacks", "drums")
    assert f(["Nelson Matthew “Mateo” González : barriles", "Juan Gutiérrez : primo"])[0][0] == "Nelson Matthew “Mateo” González"
    assert f(["The Dirty Desmonds play hot jazz, and Living Language joins."]) == []
    assert f(["Brooklyn Maqam - Winter Series; The Open Mind - Live"]) == []
