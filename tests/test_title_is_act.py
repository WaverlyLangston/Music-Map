"""ES12c (Waverly 2026-12-31): performers read from the event name, only where the venue titles its shows that way."""
import pandas as pd

from musicmap.eventdisplay import title_rules as T
from musicmap.eventdisplay.build import independent_sources as IND


def read(title, venue, sources=("venue_site",), measured=None):
    r = T.title_is_act(title, venue, [venue], sources, measured or {}, IND)
    return r and r["acts"]


def test_names_at_venues_that_title_with_the_act():
    assert read("Super Yamba", "Barbès") == ["Super Yamba"]
    assert read("Marcellus Hall & the Individuals", "Barbès") == ["Marcellus Hall & the Individuals"]
    assert read("FSN presents: MATTHEW JAMAL + HOLLAND ANDREWS", "Barbès") == ["MATTHEW JAMAL", "HOLLAND ANDREWS"]
    assert read("Minh Vo Live!", "Williamsburg Music Center") == ["Minh Vo"]
    assert read("Dal Pond x Frontlawn", "Stone Circle Theatre") == ["Dal Pond", "Frontlawn"]
    assert read("InspiredWordNYC Presents Singer/Songwriter Bennie Jaye at BMK", "Brooklyn Music Kitchen", ("eventbrite_api",)) == ["Bennie Jaye"]
    assert read("InspiredWordNYC Presents Singer/SongwriterTallulah at BMK", "Brooklyn Music Kitchen", ("eventbrite_api",)) == ["Tallulah"]


def test_event_wording_is_never_an_act():
    for t, v in [("Tone's Bluegrass Jam", "Sunny's"), ("The Music of Amy Winehouse", "City Winery"), ("Ladies of the 80s Night Out", "The Red Lion"),
                 ("Jazz Trio", "Freddy's Bar"), ("Matt DeMello's 40th Birthday Songwriter Showcase", "Freddy's Bar"), ("Trad Week Monday Session", "The Wolfhound"),
                 ("Matt Darriau: Paradox Trio", "Barbès"), ("Nic Pagano LGBTQIA+ Scholarship for Recovery Event", "City Winery"),
                 ("InspiredWordNYC Presents Saint Ann's School's Songwriting Club at BMK", "Brooklyn Music Kitchen"), ("Trivia Night", "An Beal Bocht Cafe")]:
        assert read(t, v) is None, t


def test_format_and_source_are_both_needed():
    assert read("Smoothies in the dark", "Wonderville") is None                    # marked no
    assert read("Synesthesia", "Some New Room") is None                            # format unknown
    assert read("Super Yamba", "Barbès", ("nycnoise",)) is None              # one listing site is not enough
    assert read("Super Yamba", "Barbès", ("nycnoise", "donyc")) == ["Super Yamba"]
    m = {T.key("Some New Room"): {"tested": 20, "right": 19, "wrong": ["x"]}}
    assert read("Keizo Fish", "Some New Room", measured=m) == ["Keizo Fish"]
    m = {T.key("Some New Room"): {"tested": 20, "right": 18, "wrong": ["x", "y"]}}
    assert read("Keizo Fish", "Some New Room", measured=m) is None
    assert read("Lakecia Benjamin, Sullivan Fortner, Tyreek McDole, Davell Crawford + Georgia Heers", "Some New Room") == \
        ["Lakecia Benjamin", "Sullivan Fortner", "Tyreek McDole", "Davell Crawford", "Georgia Heers"]


def test_measure_ignores_names_a_source_took_from_the_title():
    obs = pd.DataFrame([dict(obs_id=str(i), event_id=str(i), venue_raw="Room", title=t) for i, t in enumerate(["Ann Lee", "Bo Ray", "Dark Moon"])])
    perf = pd.DataFrame([dict(obs_id="0", name_raw="Ann Lee", name_basis="performer_field"), dict(obs_id="1", name_raw="Bo Ray", name_basis="title_split"),
                         dict(obs_id="2", name_raw="Someone Else", name_basis="venue_site_lineup")])
    assert T.measure_formats(obs, perf)[T.key("Room")] == {"tested": 2, "right": 1, "wrong": ["Dark Moon"]}


def test_surname_groups_stay_one_name_and_dated_answers_win():
    assert T.bare_title("Allison, Cardenas, Nash & Mednard") == ["Allison, Cardenas, Nash & Mednard"]
    assert T.bare_title("Chamaera, G.O.M.A., & nocturnal.you") == ["Chamaera", "G.O.M.A.", "nocturnal.you"]
    assert T.answer_for(["TBA (🌀 notaflof)"], "2027-02-12")["performers"] == "Luke Stewart"
    assert T.answer_for(["TBA (🌀 notaflof)"], "2027-03-01") is None
