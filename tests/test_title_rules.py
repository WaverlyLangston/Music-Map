"""ES9-ES13: missing names and performers (docs/rules.md)."""
import pandas as pd
import pytest

from musicmap.eventdisplay import title_rules as T
from musicmap.eventdisplay.build import against_venue_lineup, drop_title_scraps, not_playing


def p(name, conf, listed=False, scrap=False):
    return dict(name=name, conf=conf, listed=listed, scrap=scrap, key=name)


def test_weak_wording_never_hides_a_listed_act():
    out = drop_title_scraps([p("Veronica Swift: Love Inside Out", .34, scrap=True), p("Veronica Swift", .99, listed=True)], .6)
    assert [x["name"] for x in out] == ["Veronica Swift"]
    out = drop_title_scraps([p("An Evening", .06, scrap=True), p("Patti Smith", .99, listed=True)], .6)
    assert [x["name"] for x in out] == ["Patti Smith"]


def test_a_title_piece_or_flyer_reading_replaces_nothing():
    c = [p("Breaking Sound NYC", .17, scrap=True), p("Breaking", .75)]
    assert drop_title_scraps(c, .6) == c


def test_confident_longer_billing_stays():
    c = [p("Emmet Cohen", .9, listed=True), p("Emmet Cohen Trio", .95, listed=True)]
    assert drop_title_scraps(c, .6) == c


def test_people_and_pieces_that_are_not_playing():
    assert "randycoleman" in not_playing(["Randy Coleman Memorial Concert"])
    assert "ancestraltable" in not_playing(["Mary Prescott: 'Ancestral Table,' Night #1/2"])


@pytest.mark.parametrize("t,fit", [
    ("Citypop & Y2K J-Pop", "full"), ("Surf Rock Show!", "full"), ("Latin Wednesdays Live band and Great Latin Dj’s", "full"),
    ("90s Hip-Hop & R&B Night", "full"), ("House Music", "full"), ("House", "none_or_part"), ("Metal", "none_or_part"),
    ("Dub Trio", "none_or_part"), ("Slavic Soul Party", "none_or_part"), ("Elgar & Britten", "none_or_part"),
    ("One Hundred Miles - Bebop to Hip Hop", "none_or_part")])
def test_genre_reading(t, fit):
    got = T.genre_reading(t)["fit"]
    assert (got == "full") == (fit == "full")


def test_composers_are_not_performers():
    assert T.not_an_act("Elgar & Britten") == "composers"
    assert T.not_an_act("Citypop & Y2K J-Pop") == "genre words"
    assert T.not_an_act("Glass") is None and T.not_an_act("Barber") is None


@pytest.mark.parametrize("t,v,first", [
    ("Walter Blanding Quartet: Moonlight Melodies", "Dizzy's Club", "Walter Blanding Quartet"),
    ("Bluesday: Dave Stryker Trio", "Dizzy's Club", "Dave Stryker Trio"),
    ("InspiredWordNYC Presents Singer/Songwriter Adrienne Wells & Band at BMK", "Brooklyn Music Kitchen", "Adrienne Wells & Band"),
    ("DIRTY DESMONDS (in our front room)", "Barbès", "DIRTY DESMONDS"),
    ("GatherNYC: The Overlook Quartet Album Release – Say It", "JazzCultural", "The Overlook Quartet"),
    ("Where Worlds Collide: DR. ELVIS FRANCOIS & TOMY GÉ LIVE", "Chelsea Table & Stage", "DR. ELVIS FRANCOIS & TOMY GÉ"),
    ("Cautious Clay At Blue Note", "Blue Note Jazz Club", "Cautious Clay")])
def test_act_in_title(t, v, first):
    assert T.title_acts(t, [v])["acts"][0] == first


@pytest.mark.parametrize("t", ["LEGENDARY LOCALS - Open Mic night every Wednesday", "MAP Violin Studio Recital", "Breaking Sound NYC",
                               "Songbook Sundays: Lerner & Loewe", "The Music Of The Buena Vista Social Club A Tribute To Cuba"])
def test_titles_without_an_act(t):
    assert T.title_acts(t)["suspect"] == "no"


def test_group_size_is_kept_and_only_same_time_is_a_listing_error():
    o = pd.DataFrame([dict(event_id="a", source="venue_site", title="Jeb Patton Quartet", date="2027-01-21", start_local="2027-01-21T19:30:00", venue_raw="Mezzrow"),
                      dict(event_id="b", source="songkick", title="Jeb Patton Trio @ Mezzrow", date="2027-01-21", start_local="2027-01-21T19:30:00", venue_raw="Mezzrow"),
                      dict(event_id="c", source="songkick", title="Jeb Patton Trio @ Mezzrow", date="2027-01-21", start_local="2027-01-21T22:30:00", venue_raw="Mezzrow")])
    g = T.group_sizes(o, pd.DataFrame(dict(event_id=list("abc"), displayable=[True] * 3))).set_index("event_id").finding
    assert "listing error" in g["b"] and "its own show" in g["c"] and "a" not in g


def test_duplicates_need_the_same_start():
    cols = dict(date="2027-01-21", venue_name="Mezzrow", displayable=True, performers_basis="listed", n_sources=1)
    ed = pd.DataFrame([dict(event_id="a", name="Jeb Patton Quartet", performers="Jeb Patton", start="7:30 pm", name_basis="title", **cols),
                       dict(event_id="b", name="Jeb Patton Trio", performers="Jeb Patton Trio", start="7:30 pm", name_basis="performers", **cols),
                       dict(event_id="c", name="Jeb Patton Trio", performers="Jeb Patton Trio", start="10:30 pm", name_basis="performers", **cols)])
    assert T.hold_duplicates(ed) == {"b": "a"}


def test_series_key():
    assert T.series_key("fly baby fly, #2/7") == T.series_key("fly baby fly, #7/7") and T.series_key("Top 40") == "top40"


def test_venue_lineup_beats_pieces_of_a_title():
    t = ["Fat Tuesday with Alphonso Horne and the Gotham Kings"]
    assert against_venue_lineup(["Fat Tuesday", "Alphonso Horne and the Gotham Kings"], ["Alphonso Horne"], t) == {"Fat Tuesday"}
    assert against_venue_lineup(["Robert Hurst Quartet"], ["Robert Hurst"], ["Robert Hurst Quartet"]) == set()
    assert against_venue_lineup(["Godwin Louis"], ["Kalí Rodríguez-Peña"], ["Kalí Rodríguez-Peña with Godwin Louis"]) == set()


def test_second_set_follows_the_first():
    c = dict(date="2027-01-11", name="Kota & Friends", name_basis="title")
    ed = pd.DataFrame([
        dict(c, event_id="a", start="8 pm", venue_name="Blue Note Jazz Club", performers="KOTA The Friend", displayable=True, not_displayable_reasons="[]", sources='["songkick", "venue_site"]'),
        dict(c, event_id="b", start="10:30 pm", venue_name="Blue Note", performers=None, displayable=False, not_displayable_reasons='["missing:performers", "fit:borderline"]', sources='["venue_site"]'),
        dict(c, event_id="c", start="11 pm", venue_name="Blue Note", performers=None, displayable=False, not_displayable_reasons='["curated_hide"]', sources='["venue_site"]'),
        dict(c, event_id="d", start="10 pm", venue_name="Smalls", performers=None, displayable=False, not_displayable_reasons='["fit:borderline"]', sources='["venue_site"]')])
    assert T.other_sets(ed) == [(1, 0)]


# ES12b: strict title reading (Waverly 2026-12-20). Cases from the title review sheet and the other events at its venues.
BILLED = {"savionglover": {"e_other"}}


@pytest.mark.parametrize("title,venue,act", [
    ("Ron Jackson Quartet", "The Django", "Ron Jackson Quartet"),
    ("Fanoos Ensemble APAP Showcase", "DROM", "Fanoos Ensemble"),
    ("Roy Hargrove Big Band Monthly Residency", "The Jazz Gallery", "Roy Hargrove Big Band"),
    ("Savion Glover", "Blue Note", "Savion Glover"),                  # billed as a performer at another event
])
def test_strict_title_reading_takes(title, venue, act):
    r = T.strict_title_act(title, [venue], BILLED, {"e_self"})
    assert r and r["act"] == act


@pytest.mark.parametrize("title,venue", [
    ("Caribbean Currents", "Chelsea Table & Stage"),                  # a show name that looks like a name
    ("Kino Disk: Eden Aurelius [Live], Psalm Star Electric [Live]", "Public Records"),
    ("Turn the Music Up: The Azar Lawrence Experience Celebrates John Coltrane", "Dizzy's Club"),
    ("Jazz Academy Youth Orchestra and Big Band", "Dizzy's Club"),    # two acts
    ("Black Iris Quartet: Nir Felder × Ben Wendel", "Blue Note Jazz Club"),  # band word, but the title is split
    ("Brian Drye", "Barbès"),                                         # billed elsewhere only at this same event
    ("Monday Night LIVE Showcase & Open Mic", "Brooklyn Music Kitchen"),
    ("Grace’s 30th Birthday Bash: Grace Mincks, Claire Shutters", "Nublu 151"),
])
def test_strict_title_reading_refuses(title, venue):
    billed = {"briandrye": {"e_self"}}
    assert T.strict_title_act(title, [venue], billed, {"e_self"}) is None
