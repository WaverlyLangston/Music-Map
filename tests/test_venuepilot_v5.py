"""VenuePilot v5 support_forms: extended (The Bitter End, Waverly 2026-12-21): support lines read into the bill."""
import json

from musicmap.venuesite.extract import build
from musicmap.venuesite.plat.venuepilot import bill_from, items_from, title_act

CFG = {"display_time": "start", "support_forms": "extended", "event_url": "https://bitterend.com/#/events/{id}"}


def _ev(i, name, support, arts=()):
    return {"id": i, "name": name, "date": "2027-01-19", "startTime": "21:30:00", "doorTime": "21:00:00",
            "support": support, "announceArtists": [{"name": a, "website": f"https://{a[:3].lower()}.example"} for a in arts],
            "ticketsUrl": f"https://tickets.venuepilot.com/e/x-{i}", "status": None, "minimumAge": 0}


def _perf(ev, cfg=CFG):
    o = build(items_from([ev], cfg, "https://bitterend.com/"), venue_id="v_2eb63c71f7e1", run_id="t", fetched_at="x",
              tier=2, adapter="venuepilot", adapter_version=5, config_version=2, url_role="venue_calendar")[0]
    return [(p["name"], p["role"]) for p in json.loads(o[0]["performers"])] if o[0]["performers"] else []


def test_wfw_prefix_splits_in_billing_order():
    assert _perf(_ev(1, "Fredi Shehadi Live", "W/FW/Josh Dion,Tony Mason,Rebecca Haviland,Michael Visceglia,"
                                              "Pat Firth,Nicholas Biello")) == [
        ("Fredi Shehadi", "headliner"), ("Josh Dion", "support"), ("Tony Mason", "support"),
        ("Rebecca Haviland", "support"), ("Michael Visceglia", "support"), ("Pat Firth", "support"),
        ("Nicholas Biello", "support")]


def test_hyphen_list_after_a_lead_in():
    assert [n for n, _ in _perf(_ev(2, "Freedy Johnston", "HOLIDAY SHOW w/ Brian Doherty-Jared Michael Nickerson-"
                                                          "Dave Schramm-Mark Spencer"))] == [
        "Freedy Johnston", "Brian Doherty", "Jared Michael Nickerson", "Dave Schramm", "Mark Spencer"]
    assert bill_from("X", "w/ Jean-Luc Ponty")[1]["name"] == "Jean-Luc Ponty"      # one hyphenated name stays whole


def test_other_shapes():
    assert [n for n, _ in _perf(_ev(3, "Brooklyn Sugar Co", "W/ Special Guest Martin Rivas"))] == ["Brooklyn Sugar Co", "Martin Rivas"]
    assert [n for n, _ in _perf(_ev(4, "Niall Connolly Band", "featuring Len Monachello and Chris Foley"))] == [
        "Niall Connolly Band", "Len Monachello", "Chris Foley"]
    assert [n for n, _ in _perf(_ev(5, "Andrew Synowiec Band", "W Clint de Ganon, Naom Tanzer"))] == [
        "Andrew Synowiec Band", "Clint de Ganon", "Naom Tanzer"]
    assert [n for n, _ in _perf(_ev(11, "Jeff Franzel Trio", "W Eric Halverson, Adam Armstrong. Featuring Eva Slossberg"))] == [
        "Jeff Franzel Trio", "Eric Halverson", "Adam Armstrong", "Eva Slossberg"]
    # 'and the' inside a band name is not a separator; a series title is not an act (billing rule gives roles)
    assert _perf(_ev(6, "John Platt's On Your Radar", "W/ Eddie D. and the Guarantee, Blue Wilder, Bob Westcott")) == [
        ("Eddie D. and the Guarantee", "headliner"), ("Blue Wilder", "support"), ("Bob Westcott", "opener")]


def test_non_lineups_give_nothing():
    assert _perf(_ev(12, "Black Hole Organ Trio", "Album Release Show")) == [("Black Hole Organ Trio", "headliner")]
    for t, s in [("Richie Cannata's Monday Night Jam", "Holiday Edition"), ("Sasha Dobson", "End of the year special w/ SPECIAL GUESTS!"),
                 ("Strange Land", "for Mardis Gras & Fat Tuesday"), ("Love, Burt", "The Songs of Burt Bacharach")]:
        if t in ("Sasha Dobson", "Strange Land"):
            assert _perf(_ev(7, t, s)) == [(t, "headliner")]      # a title that reads as an act still leads
            continue
        assert _perf(_ev(7, t, s)) == []
    assert title_act("Richie Cannata's Monday Night Jam") is None and title_act("Heroes For Ghosts Pink Floyd Tribute") is None


def test_announced_artists_keep_links_and_accents_fold():
    o = items_from([_ev(8, "Hannah Bakke", "w/ Cate Rè", arts=["Hannah Bakke", "Cate Re"])], CFG, "u")[0]["performers"]
    assert [(p["name"], p["role"]) for p in o] == [("Hannah Bakke", "headliner"), ("Cate Rè", "support")]
    assert all(p.get("links") for p in o)


def test_unsplittable_line_is_one_bill_string():
    assert _perf(_ev(9, "Wayne Krantz", "W/ Josh Dion on drums 2nd set, Noam Tanzer")) == [
        ("Wayne Krantz w/ Josh Dion on drums 2nd set, Noam Tanzer", "headliner")]


def test_other_venues_keep_v4_reading():
    cfg = {k: v for k, v in CFG.items() if k != "support_forms"}
    assert _perf(_ev(10, "Fredi Shehadi Live", "W/FW/Josh Dion,Tony Mason"), cfg) == []


def test_two_act_title_with_one_announced():
    assert _perf(_ev(13, "Natalie Wilson & Dennis", "Dennis Record Release Show", arts=["Natalie Wilson"])) == [
        ("Natalie Wilson", "headliner"), ("Dennis", "headliner")]
    assert _perf(_ev(14, "Jo Brook & Morgan Morse", None)) == []            # nothing announced: no split
