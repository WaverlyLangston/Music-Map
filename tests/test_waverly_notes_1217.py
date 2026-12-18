"""Waverly's notes on the title-review sheet, 2026-12-17: performers that were in the text but never read."""
from musicmap.events import schema as S
from musicmap.venuesite.bespoke.bluenote import _lineup_parens
from musicmap.venuesite.extract import title_split
from musicmap.venuesite.plat.squarespace_events import handle_lineup
from musicmap.venuesite.plat.viewcy import title_is_act


def names(x):
    return [p["name"] for p in x]


def test_blue_note_name_and_instrument_in_brackets():
    t = "Featuring\nFrancois Wiss (Guitar & Vocals)\nBryan Vargas (Guitar & Vocals)\nJose Ramon Rosario (Percussion & Vocals)\n$20 Minimum"
    assert names(_lineup_parens(t)) == ["Francois Wiss", "Bryan Vargas", "Jose Ramon Rosario"]
    assert _lineup_parens("She toured with John Doe (guitar) for years. Later Jane Roe (piano) joined the label.") == []


def test_blue_note_lineup_outside_a_paragraph():
    from datetime import date
    from bs4 import BeautifulSoup
    from musicmap.venuesite.bespoke.bluenote import lineup
    for h in ("<div>Featuring<br>Francois Wiss (Guitar &amp; Vocals)<br>Bryan Vargas (Guitar &amp; Vocals)</div>",
              "<div><p>Featuring<br/>Francois Wiss (Guitar &amp; Vocals)<br/>\nBryan Vargas (Guitar &amp; Vocals)</p></div>",
              "<div><p>Featuring</p><p>Francois Wiss (Guitar &amp; Vocals)</p><p>Bryan Vargas (Guitar &amp; Vocals)</p></div>"):
        assert names(lineup(BeautifulSoup(h, "lxml").div, date(2027, 1, 23), "X")) == ["Francois Wiss", "Bryan Vargas"]


def test_wonderville_handles():
    t = ["Normal Guy @normalguymakesmusic & NOMAD @stupidblackid are heading back. With DORIS @frankdorrey & Greyhound @wontbleeedme."]
    assert names(handle_lineup(t)) == ["Normal Guy", "NOMAD", "DORIS", "Greyhound"]


def test_freddys_music_suffix():
    spec = {"patterns": [r"^(?P<headliner>.+?)\s+[-–—]\s+music$"]}
    assert names(title_split("Nose - Music", spec)) == ["Nose"] and title_split("Open Mic - Comedy", spec) == []


def test_barbes_title_needs_its_description():
    assert title_is_act("ANBESSA ORCHESTRA", "Anbessa Orchestra is a seven piece group that draws its inspiration") == "Anbessa Orchestra"
    assert title_is_act("Record Fair", "Record Fair is a day of vinyl.") is None
    assert title_is_act("Slavic Night", "A band plays all night.") is None


def test_eventbrite_role_lines_and_repeated_list():
    t = "A journey\nPianist: Assel Jean-Pierre Jr.\nVocalist: Sheimyrah Mighty\nCreative Director & Executive Producer: C. W."
    assert S.lineup_from_text(t) == ["Assel Jean-Pierre Jr.", "Sheimyrah Mighty"]
    assert S.title_list_confirmed("2/14, Live You & Computer at littlefield", "rock featuring 2/14, Live You, and Computer.") == ["2/14", "Live You", "Computer"]
    assert S.title_list_confirmed("Dinner, Drinks & Jazz", "Dinner, drinks and more") == []


def test_letter_o_typed_for_zero():
    from musicmap.events import price
    assert price.parse("$2O suggested")["min"] == 20.0 and price.parse("$5 or more")["min"] == 5.0 and price.parse("$2 off")["min"] == 2.0
