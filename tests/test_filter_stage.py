"""One filter stage (rules FT1-FT8, 2026-12-30): collection tags, eventdisplay/filters.py decides."""
import csv
import json
from types import SimpleNamespace as NS

import pytest

from musicmap.eventdisplay import filters as FL
from musicmap.events import schema

DAY = schema.WINDOW[1].isoformat()
VEN = {"name": "Barbes", "address_raw": "376 9th St, Brooklyn, NY 11215", "zip": "11215"}


def built(title, desc="", source="donyc", music=True, venue=VEN, loc=False, **ev):
    res, why = schema.build(source, "listing", {"title": title, "description": desc, "date": DAY, **ev}, [], venue,
                            source_is_music=music, loc_required=loc)
    assert res, why
    return res[0]


def tags(*a, **k):
    return json.loads(built(*a, **k)["filter_tags"] or "[]")


def test_nothing_is_dropped_for_what_it_is():
    for t in ("Karaoke Tuesday", "Comedy Night", "Trivia", "DJ Objekt all night long", "Watercolor class"):
        built(t, music=False)


def test_new_york_and_the_window_still_decide_at_collection():
    ev = {"title": "Band", "date": DAY}
    assert schema.build("x", "listing", ev, [], {"city": "Hoboken", "zip": "07030"})[1] == "outside_nyc"
    assert schema.build("x", "listing", {**ev, "date": "2020-01-01"}, [], VEN)[1] == "date_outside_window"


def test_unknown_place_is_kept_and_tagged():
    e = built("Band", venue={"name": "Barbes"}, loc=True)
    assert [t["tag"] for t in json.loads(e["filter_tags"])] == ["location_unknown"]
    assert json.loads(e["extras"])["location_basis"] == "unknown"


def test_where_the_word_stands():
    assert tags("Night Owls", "Karaoke after the set by this band")[0]["where"] == "description"
    assert tags("Karaoke with the Night Owls")[0]["where"] == "title"
    assert not [t for t in tags("Sam Lee", "Sam Lee plays two sets") if t["tag"] == "theatre"]
    assert not [t for t in tags("Judy Collins at the Beacon Theatre") if t["tag"] == "theatre"]
    assert [t for t in tags("Hamlet", "a new play by A") if t["tag"] == "theatre"]


def keep(*listings):
    return FL.decide([t for _, t in listings], [s for s, _ in listings])


def test_one_listing_cannot_take_a_show_away():
    k, why = keep(("songkick", []), ("donyc", []), ("allevents", tags("Karaoke and Night Owls")))
    assert why is None and k == [True, True, False]
    k, why = keep(("nycjazzrecord", []), ("donyc", tags("Shelley Hirsch", "voice, comedy and more")))
    assert why is None and k == [True, False]


def test_karaoke_in_the_venues_own_title_is_out():
    assert keep(("songkick", []), ("donyc", []), ("venue_site", tags("Karaoke Funhouse")))[1]["tag"] == "karaoke"


def test_dj_night_alone_is_left_to_the_dj_rule():
    assert keep(("resident_advisor", tags("Galcher Lustwerk", "DJ night")))[0] == [True]


def test_venue_readers_tag():
    from musicmap.venuesite.collect import place_and_tag
    from musicmap.venuesite.tagging import is_tagged
    s = {"exclude_title_all": r"\bkaraoke\b|\bclosed\b", "exclude_title_place": r"@ the annex"}
    out = place_and_tag([{"title": "Band"}, {"title": "Karaoke"}, {"title": "Closed for the holiday"}, {"title": "X @ The Annex"}], s)
    assert [(x["title"], is_tagged(x)) for x in out] == [("Band", False), ("Karaoke", True)]


def test_eventbrite_dance_is_not_dj_dance():
    from musicmap.events.eventbrite_tags import tag
    assert "filed_as" not in tag("Toast & Jams", "", "Music / DJ/Dance / Party")[0]["tag"]
    assert tag("Swan", "", "Performing & Visual Arts / Dance / Performance")[0]["tag"] == "M4_filed_as_dance"


@pytest.mark.parametrize("vid", ["v_f19f4b8179a5", "v_ad00b3f6578d"])
def test_union_hall_and_art_haus_come_out_the_same(vid):
    """Every listing their reader used to drop is set aside or untrusted here; the two music nights stay."""
    from musicmap.venuesite.settings import DATA
    for r in csv.DictReader(open(DATA / f"musicfilter/{vid}.csv")):
        t = [{"rule": "EB", "tag": r["reason"], "where": "listing", "verdict": r["decision"], "match": None}]
        k, why = FL.decide([t], ["venue_site"])
        if r["decision"] == "keep":
            assert k == [True] and not FL.untrusted(t)
        else:
            assert why or FL.untrusted(t), r


def test_old_rows_without_tags_are_read_from_their_fields():
    r = NS(source="donyc", title="Kate Kortum", subtitle=None, genre_raw=None, tags_raw=None, category_raw=None, filter_tags=None,
           description_excerpt="Kate plays two sets", exclusion_signals='["theatre"]', venue_raw="Birdland")
    assert FL.tags_of(r) == []


def test_the_venues_own_no_outweighs_other_sites():
    vf = [{"rule": "VF", "tag": "exclude_title_all", "where": "venue_reader", "verdict": "drop", "match": "Fashion Week"}]
    k, why = keep(("songkick", []), ("venue_site", vf))
    assert why is vf[0] and k == [False, False]
    weak = [{**vf[0], "tag": "include"}]                       # only "not on its music list": the listing goes, the show is judged
    k, why = keep(("songkick", []), ("venue_site", weak))
    assert why is None and k == [True, False]
    assert FL.lends_nothing(weak[0]) and not FL.lends_nothing({"rule": "FT6b", "tag": "silent_beside_others"})


def test_eventbrite_karaoke_in_a_description_is_no_verdict():
    from musicmap.events.eventbrite_tags import tag
    d = "The band plays live, a concert of originals. Karaoke after the set."
    assert tag("Night Owls Live Band", d, "Music / Rock / Concert")[0]["verdict"] == "keep"
    assert tag("Karaoke Night", d, "Music / Rock / Concert")[0]["tag"].startswith("M2_")


def test_online_copies_are_no_event_in_a_place():
    from musicmap.venuesite.collect import place_and_tag
    s = {"exclude_title_all": r"\bLIVESTREAM\b"}
    assert [x["title"] for x in place_and_tag([{"title": "LIVESTREAM | A Singer"}, {"title": "A Singer"}], s)] == ["A Singer"]


def test_a_party_name_is_not_an_act():
    from musicmap.eventdisplay.build import after_party_name, key
    have = {key("hazzi"), key("Tagof")}
    assert after_party_name("Ear, Nose, & Throat: hazzi, Tagof, bsm", have) == "hazzi, Tagof, bsm"
    assert after_party_name("Hazzi: an evening of songs, Tagof", have).startswith("Hazzi")
    assert after_party_name("NYD: Ritual: Hazzi, Tagof", have) == "Hazzi, Tagof"
    assert after_party_name('NYE: "Fabulous Apocalypse" ft. Hazzi, Tagof', have) == "Hazzi, Tagof"


def test_linkcheck_survives_an_empty_part_file(tmp_path, monkeypatch):
    import pandas as pd
    from musicmap.eventdisplay import actions as A
    monkeypatch.setattr(A, "OUT", tmp_path); monkeypatch.setattr(A, "LC_DIR", tmp_path / "link_checks")
    (tmp_path / "link_checks").mkdir()
    pd.DataFrame([]).to_parquet(tmp_path / "link_checks" / "part_13_of_14.parquet")
    pd.DataFrame([{"canon": "a", "outcome": "live"}]).to_parquet(tmp_path / "link_checks" / "part_01_of_12.parquet")
    pd.DataFrame([{"canon": "a", "url": "https://a", "host": "a", "shard": 0}]).to_parquet(tmp_path / "link_targets.parquet")
    A.linkcheck("linkcheck@0/6")                 # 'a' was opened before, so nothing is fetched and no empty file is left
    assert not (tmp_path / "link_checks" / "part_00_of_06.parquet").exists()


def test_package_wording_is_not_an_act():
    from musicmap.eventdisplay.build import valid_perf
    assert not valid_perf("5 Hour Premium Open Bar", [])
    assert not valid_perf("Sony Hall NYE 2027 Party", [])
    assert valid_perf("The New Year", []) and valid_perf("Party of the Sun", [])
