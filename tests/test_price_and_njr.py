"""Price text parsing / comparison (rules P1-P3) and the NYC Jazz Record calendar line rules (E-NJR1-3)."""
from musicmap.events.collectors import njr_items, njr_times
from musicmap.events.price import covers, display, fill, parse


def test_parse_ranges_and_free():
    assert parse("$45-55") == {"min": 45.0, "max": 55.0}
    assert parse("$20–$30") == {"min": 20.0, "max": 30.0}
    assert parse("$3.50") == {"min": 3.5, "max": 3.5}
    assert parse("Free")["free"] and parse("No cover")["free"]
    assert parse("$15+") == {"min": 15.0, "max": None, "plus": True}
    assert parse("21+ $10") == {"min": 10.0, "max": 10.0}
    assert parse("tba") is None


def test_fill_keeps_numbers_and_skips_ra_zero():
    assert fill(12.0, 12.0, None, "$40") == (12.0, 12.0, None)
    assert fill(None, None, None, "$45-55") == (45.0, 55.0, None)
    assert fill(None, None, None, "0", "resident_advisor") == (None, None, None)


def test_range_covers_value():
    assert covers((45, 55), (50, 50)) == (45, 55)
    assert covers((50, 50), (45, 55)) == (45, 55)
    assert covers((40, 40), (45, 55)) is None
    assert covers((20, 30), (25, 40)) is None
    assert display(45, 55) == "$45–55" and display(0, 0) == "Free" and display(15, None, plus=True) == "$15+"


def test_njr_times():
    assert njr_times("6, 7:30, 9, 10:30 pm") == ["18:00", "19:30", "21:00", "22:30"]
    assert njr_times("11:30 pm, 12:15 am") == ["23:30", "00:15"]


def test_njr_semicolon_acts_are_separate_performances():
    items = njr_items("Tomohiro Mori; Edsel Gomez Trio", "5, 7 pm", None, "2026-12-01")
    assert [(i["ev"]["title"], i["ev"]["start"]) for i, _ in items] == [
        ("Tomohiro Mori", "2026-12-01T17:00:00"), ("Edsel Gomez Trio", "2026-12-01T19:00:00")]


def test_njr_one_act_many_sets_and_quoted_name():
    (item, perfs), = njr_items('"Monk at 109": Kenny Barron, Buster Williams', "7:30, 9:30 pm", "$45-55", "2026-12-01")
    assert item["ev"]["title"] == "Monk at 109"
    assert item["ev"]["extras"]["set_times"] == ["19:30", "21:30"]
    assert [p["name"] for p in perfs] == ["Kenny Barron", "Buster Williams"]
    assert all(p["role_stated"] == "performer (equal billing)" for p in perfs)


def test_njr_unpaired_times_first_act_gets_first_time():
    items = njr_items("A1; B2; C3", "7, 9 pm", "$20", "2026-12-01")
    assert [i["ev"]["start"] for i, _ in items] == ["2026-12-01T19:00:00", None, None]
    assert all(i["ev"]["extras"]["time_pairing"] == "unpaired" for i, _ in items)


def test_njr_one_time_many_acts_goes_to_first_act():
    items = njr_items("Alpha Trio; Beta Duo", "7:30 pm", None, "2026-12-01")
    assert [i["ev"]["start"] for i, _ in items] == ["2026-12-01T19:30:00", None]


def test_ticketweb_title_cleaned():
    from musicmap.events.collectors import clean_platform_title
    assert clean_platform_title("Tickets for Chris Botti | TicketWeb - Blue Note Jazz Club in New York, US") == "Chris Botti"
    assert clean_platform_title("Chris Botti") == "Chris Botti"


def test_njr_quoted_name_then_with_drops_the_joining_word():
    (_, perfs), = njr_items('"Christmas" with Jane Monheit', "7, 9 pm", None, "2026-12-19")
    assert [p["name"] for p in perfs] == ["Jane Monheit"]
    (item, perfs), = njr_items('"Under the Mistletoe: A Late-Night Christmas in New York" with Corinne', "9:30 pm",
                               None, "2026-12-23")
    assert item["ev"]["title"] == "Under the Mistletoe: A Late-Night Christmas in New York"
    assert [p["name"] for p in perfs] == ["Corinne"]
    (_, perfs), = njr_items('"Ugly Holiday Sweater Party" with Marcus Printup Group + Riza Printup', "7 pm", None,
                            "2026-12-23")
    assert [p["name"] for p in perfs] == ["Marcus Printup Group + Riza Printup"]


def test_njr_unquoted_name_starting_with_with_is_kept():
    (_, perfs), = njr_items("With Others Trio", "8 pm", None, "2026-12-01")
    assert [p["name"] for p in perfs] == ["With Others Trio"]
