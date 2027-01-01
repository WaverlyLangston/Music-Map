"""Faults found when the listings were collected again (2027-01-01): flyer acts left behind, online copies, TicketWeb page titles."""
import json

import pandas as pd

from musicmap.eventdisplay import filters as FL
from musicmap.eventdisplay.text import clean_title


def test_a_listing_collected_again_keeps_the_acts_of_its_flyer(tmp_path, monkeypatch):
    from musicmap.events import images, schema
    monkeypatch.setattr(schema, "OBS", tmp_path)
    for d in ("events", "performers", "image_extract"):
        (tmp_path / d).mkdir()
    img, h = "https://img/a.jpg", schema.h
    pd.DataFrame([
        {"event_obs_id": h("dice", "1", "new"), "source": "dice", "source_event_id": "1", "title": "Cerato at the Hotel", "extras": json.dumps({"image_url": img})},
        # another night with the same picture was never read itself: it gets nothing
        {"event_obs_id": h("dice", "2", "new"), "source": "dice", "source_event_id": "2", "title": "Someone Else", "extras": json.dumps({"image_url": img})},
    ]).to_parquet(tmp_path / "events/dice.parquet")
    pd.DataFrame([{"event_obs_id": h("dice", "1", "old"), "source": "dice", "run_id": "old", "image_url": img,
                   "performers": json.dumps([{"name": "Cerato", "conf": 90, "in_title": True, "all_dictionary_words": False}])}]
                 ).to_parquet(tmp_path / "image_extract/dice.parquet")
    pd.DataFrame(columns=schema.PERF_COLS).astype("string").to_parquet(tmp_path / "performers/dice.parquet")
    assert images.carry_over("dice")["listings"] == 1
    p = pd.read_parquet(tmp_path / "performers/dice__img.parquet")
    assert list(p.event_obs_id) == [h("dice", "1", "new")] and list(p.name_raw) == ["Cerato"]
    assert images.carry_over("dice")["listings"] == 0          # twice changes nothing


def test_an_online_copy_does_not_take_the_show_off():
    vf = [{"rule": "VF", "tag": "exclude_title_all", "where": "venue_reader", "verdict": "drop", "match": "LIVESTREAM"}]
    keep, why = FL.decide([[], vf], ["venue_site", "venue_site"])
    assert keep == [True, False] and why is None
    assert FL.decide([vf], ["venue_site"])[0] == [False]        # only the stream: still no show
    other = [{**vf[0], "match": "FASHION WEEK"}]
    assert FL.decide([[], other], ["songkick", "venue_site"])[0] == [False, False]


def test_ticketweb_page_titles_read_as_the_show():
    assert clean_title("Tickets for Live Bluegrass Jam | TicketWeb - Lucinda's in New York, US") == "Live Bluegrass Jam"
    assert clean_title("Tickets for Chris Botti") == "Chris Botti"


def test_improv_spaces_presents_music():
    from types import SimpleNamespace as NS
    tag = json.dumps([{"rule": "M3", "tag": "comedy", "where": "description", "match": "improv", "live": True}])
    r = dict(source="eventbrite_api", title="Rock City Falls Trio", subtitle=None, category_raw="Music / Jazz / Concert or Performance", filter_tags=tag)
    assert FL.tags_of(NS(**r, description_excerpt="Improv Spaces and Continuum Culture & Arts present the trio")) == []
    assert FL.tags_of(NS(**r, description_excerpt="an improv show with a house team"))[0]["tag"] == "comedy"
    from musicmap.eventdisplay.fit import COMIC_RX
    assert not COMIC_RX.search("Improv Spaces present the trio") and COMIC_RX.search("an improv team")


def test_a_listing_set_aside_lends_no_name_or_time():
    obs = pd.DataFrame({"obs_id": ["a", "b", "c"], "event_id": ["e", "e", "f"], "title": ["A Singer", "LIVESTREAM | A Singer", "Alone"]})
    perf = pd.DataFrame({"obs_id": ["a", "b", "c"], "name_raw": ["A Singer", "Livestream", "Alone"]})
    vf = {"rule": "VF", "tag": "exclude_title_all", "match": "LIVESTREAM"}
    o, p, groups = FL.drop_set_aside(obs, perf, [None, vf, vf])
    assert list(o.obs_id) == ["a", "c"] and list(p.obs_id) == ["a", "c"]
    assert list(groups["e"].title) == ["A Singer"] and "f" in groups
