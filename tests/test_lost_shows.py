"""Shows that fell off the map on 2026-12-31, and the rules that keep them: L1b, VS8c, ES5b, ES21, FT9, FT10, PB1."""
import importlib.util
from pathlib import Path

import pandas as pd

from musicmap.eventdisplay import build as B, fit as FIT, title_rules as T
from musicmap.eventdisplay.single_shows import promote
from musicmap.linking.outputs import off_by_an_hour


def ev(i, kind, start, performers, name="A show", venue="Terminal 5", date="2027-02-11", shown=True):
    return dict(event_id=i, event_kind=kind, start=start, performers=performers, name=name, venue_name=venue, date=date, displayable=shown,
                not_displayable_reasons="[]", n_sources=1)


def run(*rows):
    ed = pd.DataFrame(rows)
    return ed, promote(ed).set_index("event_id").did


def test_a_festival_label_does_not_hide_a_single_show():
    ed, did = run(ev("a", "parent_festival", "9 pm", "Alan Walker · Telykast"))
    assert ed.event_kind[0] == "performance" and "one show" in did["a"]
    # an early set: the later sets have the same players, not parts of them
    ed, _ = run(ev("a", "parent_festival", "6 pm", "James Carter · Stacy Dillard"), ev("b", "performance", "8 pm", "James Carter · Stacy Dillard"),
                ev("c", "performance", "10 pm", "James Carter · Stacy Dillard"))
    assert list(ed.event_kind) == ["performance"] * 3 and ed.displayable.all()


def test_containers_stay_off():
    ed, _ = run(ev("a", "parent_festival", "6 pm", "A Bee · C Dee · E Eff", name="Winter Jazzfest Manhattan Marathon"))
    assert ed.event_kind[0] == "parent_festival"
    ed, _ = run(ev("a", "parent_festival", "6 pm", "Ann Bee · Cat Dee · Eve Eff"), ev("b", "performance", "8 pm", "Ann Bee"), ev("c", "performance", "10 pm", "Cat Dee"))
    assert ed.event_kind[0] == "parent_festival"


def test_same_show_listed_twice_keeps_one_with_the_fuller_bill():
    ed, _ = run(ev("a", "parent_festival", "8 pm", "Shabaka · William Parker · Sylvie Courvoisier"), ev("b", "performance", "8 pm", "Wadada Leo Smith/Sylvie Courvoisier"))
    assert ed.event_kind[0] == "parent_festival"
    assert ed.performers[1] == "Shabaka · William Parker · Sylvie Courvoisier · Wadada Leo Smith"


def test_untimed_piece_gives_way():
    ed, _ = run(ev("a", "parent_festival", "6:30 pm", "Damon Locks · Jimetta Rose · Victor Campbell"), ev("b", "performance", None, "Victor Campbell"))
    assert list(ed.displayable) == [True, False] and "part_of:a" in ed.not_displayable_reasons[1]


def test_listing_an_hour_off_the_venues_own():
    P = pd.DataFrame([dict(event_id="own", venue_id="v", date="d", start="8 pm", performers="William Parker · Shabaka", _vs=True),
                      dict(event_id="agg", venue_id="v", date="d", start="7 pm", performers="William Parker", _vs=False),
                      dict(event_id="other", venue_id="v", date="d", start="7 pm", performers="Someone Else", _vs=False),
                      dict(event_id="late", venue_id="v", date="d", start="10 pm", performers="William Parker", _vs=False)])
    assert off_by_an_hour(P) == {"agg"}


def names_of(*rows):
    g = pd.DataFrame([dict(source=s, title=t, obs_id=str(i)) for i, (s, t) in enumerate(rows)])
    return B.choose_name(g, ["Roulette"], [])


def test_the_venues_own_long_title_is_trusted():
    t = "William Parker’s 75th Birthday Celebration: William Parker, Hamid Drake, SHABAKA / Wadada Leo Smith & Sylvie Courvoisier / Black Cherry & Shamanic Principle"
    r = names_of(("venue_site", t), ("nycjazzrecord", "Wadada Leo Smith/Sylvie Courvoisier"))
    assert r["display_value"] == "William Parker’s 75th Birthday Celebration" and r["confidence"] >= 0.8
    assert names_of(("allevents", t), ("nycjazzrecord", "Wadada Leo Smith/Sylvie Courvoisier"))["confidence"] < 0.7


def test_a_series_is_not_an_act():
    ts = ["Breaking Sound NYC at The Speakeasy 01/15"]
    assert T.is_series_billing("Breaking Sound NYC at Sanger Hall 01/10", ts) and T.is_series_billing("Breaking", ts)
    assert not T.is_series_billing("Breaking", ["Breaking Benjamin"]) and not T.is_series_billing("Sapphie", ts)


def features(title, acts, venue_music, source="venue_site"):
    FIT.VSTATS.clear()
    FIT.VSTATS[B.key("Some Room")] = venue_music
    g = pd.DataFrame([dict(obs_id="1", source=source, title=title, subtitle=None, genre_raw=None, tags_raw=None, category_raw=None, description_excerpt=None,
                           venue_raw="Some Room", exclusion_signals=None, dj_evidence=None, event_id="e")])
    pf = pd.DataFrame([dict(obs_id="1", source=source, name_raw=a, performer_key=a, purl="https://open.spotify.com/artist/" + a, link_evidence=None, role="headliner",
                            name_basis="venue_site_lineup", link_basis="link") for a in acts])
    return FIT.features(pd.Series(dict(event_id="e")), g, pf, [], {})[0]


def test_countdown_and_film_wording():
    assert not features("Countdown Coltrane Festival", ["Mark Turner"], (92, 92))["grey"]
    assert features("Countdown to midnight", ["Mark Turner"], (5, 92))["grey"]
    assert features("Throw the Dogs: Film Benefit Show", ["a", "b", "c"], (30, 33))["neg_text"] == 0
    assert features("Film and Gender, XUR", ["a", "b"], (1, 33), "ohmyrockness")["neg_text"] == 0
    assert features("Film screening", ["a"], (30, 33))["neg_text"] == 1                # one name: may be the film
    assert features("Film screening", ["a", "b"], (3, 33))["neg_text"] == 1            # not a music room


def test_lost_show_report():
    s = importlib.util.spec_from_file_location("cm", Path(__file__).resolve().parents[1] / "scripts/compare_map.py")
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    e = lambda i, d, t: dict(id=i, v="v", date=d, startAt=t, show={"name": i, "time": t})  # noqa: E731
    old = dict(venues=[dict(id="v", name="Room")], events=[e("past", "2026-01-01", "1"), e("gone", "2027-01-02", "2"), e("renamed", "2027-01-03", "3"), e("kept", "2027-01-04", "4")])
    new = dict(venues=[], events=[e("new id", "2027-01-03", "3"), e("kept", "2027-01-04", "5")])
    r = m.lost(old, new, "2026-12-31", {"gone": "held: x"})
    assert [(x["name"], x["why"]) for x in r] == [("gone", "held: x")]


def test_long_own_titles_are_shortened():
    f = B.short_own_title
    assert f("National Sawdust and New Sounds Live Present: Silkroad Up-Close featuring Kaoru Watanabe and Layale Chaker") == \
        "Silkroad Up-Close featuring Kaoru Watanabe and Layale Chaker"
    assert f("STANDARDS, REIMAGINED - DEVON GATES - Kevin Oliver Jr. - Hannah Mayer - Janae Yates - Set and Session") == "STANDARDS, REIMAGINED"
    assert f("Collective Scream Presents: Xavier Ayy + The Homies / Young and Doomed / I May Never Return").startswith("Xavier Ayy")
    c = "COUNTDOWN COLTRANE FESTIVAL: A Supreme Blue: Inspired by “A Love Supreme” and “Kind of Blue”"
    assert f(c) == c


def test_the_festival_is_not_its_own_performer():
    ed, did = run(ev("a", "parent_festival", "9 pm", "Reggae Fest", name="Reggae Fest"), ev("b", "parent_festival", "4 pm", "Agape Winter Festival · Ben Klock", venue="X"))
    assert list(ed.event_kind) == ["parent_festival", "performance"] and ed.performers[1] == "Ben Klock"


def test_each_set_keeps_its_own_time():
    from musicmap.eventdisplay.single_shows import clock_minutes, trim_set_times
    assert clock_minutes("6, 8:30 & 10 pm") == [1080, 1230, 1320] and clock_minutes("11 am & 1 pm") == [660, 780]
    ed = pd.DataFrame([{**ev("a", "performance", "6 pm", "James Carter"), "times_text": "6 & 8 pm"}, {**ev("b", "performance", "8 pm", "James Carter"), "times_text": None}])
    assert trim_set_times(ed) == 1 and ed.times_text.isna().all()
    ed = pd.DataFrame([{**ev("a", "performance", "6 pm", "James Carter"), "times_text": "6 & 8 pm"}])
    assert trim_set_times(ed) == 0


def test_act_after_a_series_name():
    assert T.act_after_series("Winter Jazzfest: Skylar Tang") == "Skylar Tang"
    for t in ("Winter Jazzfest", "Winter Jazzfest: Next Jazz Legacy", "Winter JazzFest: “Spirits of Coltrane”: Ravi Coltrane", "Something Else: Ann Lee"):
        assert T.act_after_series(t) is None, t
