import pandas as pd

from musicmap import genre as G
from musicmap.eventdisplay import runs as R

V = dict(venue_raw="The Jazz Gallery", source="venue_site")
PAGE = "https://jazzgallery.org/calendar/sorey-dec-16-19"
SALE = "https://ci.ovationtix.com/36369/production/1?performanceId=2"


def obs(nights, **kw):
    return pd.DataFrame([dict(V, event_id=f"e{i}", date=d, title="Tyshawn Sorey", source_url=PAGE, ticket_url=SALE, **kw)
                         for i, d in enumerate(nights)])


def rec(v, c, disp=None):
    return dict(value=v, display_value=disp or v, confidence=c, reason="")


def test_one_page_for_four_nights_is_a_run_and_lists_each_night():
    nights = [f"2026-12-{d}" for d in (16, 17, 18, 19)]
    o = obs(nights)
    P = R.Pages(o)
    g = R.groups(o, dict(zip(o.event_id, o.date)), P)
    assert len(g) == 1 and g[0]["kind"] == "run" and g[0]["events"] == ["e0", "e1", "e2", "e3"]
    k = R.page_of(PAGE)
    assert P.lists(k, "e3") and not P.is_calendar(k)
    assert P.wrong_night(SALE, R.page_of(SALE)) and not P.wrong_night(PAGE, k)   # one night's sale is not four nights' link


def test_weekly_night_is_not_a_run():
    o = obs(["2027-01-04", "2027-01-11"]).assign(source_url=None, ticket_url=None)
    assert R.groups(o, dict(zip(o.event_id, o.date)), R.Pages(o)) == []


def test_confidence_is_carried_but_never_over_a_different_value():
    recs = {"a": {"night": "2027-01-05", "rec": {"name": rec("X Trio", .95), "price": rec("$20", .99)}},
            "b": {"night": "2027-01-06", "rec": {"name": rec("X Trio", .6), "price": rec("$30", .5)}},
            "c": {"night": "2027-01-07", "rec": {"name": rec("Y Band", .6)}}}
    log = R.carry(recs, [{"kind": "run", "events": ["a", "b", "c"], "nights": [1, 2, 3], "paged": True}], {"name": .7, "price": .8})
    assert recs["b"]["rec"]["name"]["confidence"] == .9 and recs["b"]["rec"]["name"]["carried_from"] == "a"
    assert recs["c"]["rec"]["name"]["display_value"] == "Y Band"
    assert recs["b"]["rec"]["price"]["display_value"] == "$30"      # one confident night is not enough for a price
    assert [x["event_id"] for x in log] == ["b"]


def test_genre_words():
    assert G.settle(G.read_terms("An evening of Latin jazz and salsa", title=True))["family"].startswith("jazz")
    assert not G.read_terms("The Cafe Wha? House Band", title=True)
    assert not G.read_terms("Tyshawn Sorey live at the Jazz Gallery", ["The Jazz Gallery"])
    assert set(G.read_terms("a night of funk, soul and jazz")) == {"funk", "soul", "jazz"}
    assert G.settle(G.read_terms("jazz, rock, techno, salsa and bluegrass")) is None
    assert G.read_tags('["Indie & Alternative"]') == {"genre": "indie / alternative", "family": "rock"}
