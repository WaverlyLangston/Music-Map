"""Venue-site extraction: fixture tests per adapter / bespoke parser."""
import json
from pathlib import Path

from musicmap.venuesite.extract import build, times_in, parse_start
from musicmap.venuesite.bespoke.smallslive import parse_event

FX = Path(__file__).parent / "fixtures/venuesites"
ROOMS = {"Smalls": "v_1e5d1aaec4a2", "Mezzrow": "v_d4aa008dacfb", "Jazzcultural": "v_6f7aaaaff6e6"}


def _b(items, vid="v_1e5d1aaec4a2"):
    return build(items, venue_id=vid, run_id="t", fetched_at="x", tier=4, adapter="t", adapter_version=1,
                 config_version=1, url_role="venue_calendar", rooms=ROOMS)[0]


def test_times():
    assert times_in("Sets at 7:30 PM & 9:00 PM") == ["19:30", "21:00"]
    assert times_in("8:30, 10:30 pm") == ["20:30", "22:30"]
    assert times_in("From 11:55 PM - 4:00 AM") == ["23:55", "04:00"]
    assert parse_start("2026-12-05T02:00:00Z") == (__import__("datetime").date(2026, 12, 4), "21:00")


def test_smallslive_two_sets():
    its = parse_event((FX / "smallslive_kanan.html").read_text(), "https://www.smallslive.com/events/34592-x/",
                      "2026-12-07T21:00:00+00:00")
    o = _b(its)
    assert [x["start_local"] for x in o] == ["18:00", "19:30"]
    assert all(x["venue_id"] == "v_d4aa008dacfb" and x["date"] == "2026-12-29" for x in o)
    assert o[0]["ticket_url"].endswith("14388284") and o[1]["ticket_url"].endswith("14388564")
    p = json.loads(o[0]["performers"])
    assert [x["name"] for x in p] == ["Michael Kanan", "Bill Crow", "Steve Little"] and p[0]["role"] == "headliner"
    assert o[0]["price_min"] is None and o[0]["free"] is None


def test_smallslive_after_midnight_range():
    its = parse_event((FX / "smallslive_jam.html").read_text(), "https://www.smallslive.com/events/34443-x/",
                      "2026-12-07T21:00:00+00:00")
    o = _b(its)
    assert len(o) == 1 and o[0]["date"] == "2026-11-30" and o[0]["start_local"] == "23:55"
    assert o[0]["end_local"] == "04:00" and o[0]["free"] is None and o[0]["venue_id"] == "v_1e5d1aaec4a2"


def test_tw_wp_sets():
    from musicmap.venuesite.adapters import _tw_sections
    its = _tw_sections((FX / "tw_wp_birdland.html").read_text(), "https://www.birdlandjazz.com/tm-event/x/", 2026,
                       "2026-12-07T21:00:00+00:00")
    o = _b(its, vid="v_6ce4f88a0047")
    assert [(x["date"], x["start_local"], x["doors_local"]) for x in o] == [("2026-12-08", "19:00", "17:30"),
                                                                             ("2026-12-08", "21:30", "21:00")]
    assert o[0]["price_min"] is None and o[1]["price_min"] == 56.06 and o[1]["price_max"] == 66.36
    assert [p["name"] for p in json.loads(o[0]["performers"])] == ["Emmet Cohen", "Ron Carter"]
    assert o[1]["ticket_url"].startswith("https://www.ticketweb.com/") and o[0]["age_restriction"] == "10+"
    assert o[0]["age_raw"] == "Ages 10+"


def test_all_configs_load():
    import yaml
    for f in (Path(__file__).parents[1] / "config/venuesites").glob("v_*.yaml"):
        c = yaml.safe_load(f.read_text())
        assert c["venue_id"] == f.stem and c.get("sources") is not None or c.get("status") == "failed", f.name


def test_lead_roles_follow_the_title():
    from musicmap.venuesite.extract import lead_roles
    r = lambda names, t: [p["role"][0] for p in lead_roles([{"name": n} for n in names], t)]  # noqa: E731
    assert r(["Chris Potter", "Dezron Douglas", "Johnathan Blake"], "Johnathan Blake Trion+1 featuring Chris Potter") == ["b", "b", "h"]
    assert r(["Fred Hersch", "Thomas Morgan"], "FRED HERSCH / THOMAS MORGAN") == ["h", "h"]
    assert r(["Riko Sasaki", "Kenny Barron"], "KENNY BARRON QUARTET") == ["b", "h"]
    assert r(["Louis Hayes"], "The Music of Horace Silver featuring NEA Jazz Master Louis Hayes") == ["h"]
    assert r(["Ted Nash", "Rich Perry"], "VANGUARD JAZZ ORCHESTRA") == ["u", "u"]


def test_wonderville_dates_are_not_bills():
    import yaml
    from pathlib import Path
    from musicmap.venuesite.extract import title_split
    spec = yaml.safe_load((Path(__file__).resolve().parents[1] / "config/venuesites/v_f4c45726e245.yaml").read_text())["title_performers"]
    n = lambda t: [p["name"] for p in title_split(t, spec)]  # noqa: E731
    assert n("DRMAGDN - Sat 1/16 - Wonderville BKLN - 8pm-1am") == ["DRMAGDN"]
    assert n("A Band / B Band / C Band") == ["A Band", "B Band", "C Band"]
    assert n("Weird Theater Kid Rock: Upstart Crows") == []
