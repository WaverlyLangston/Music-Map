from types import SimpleNamespace as NS

import pandas as pd

from musicmap.eventdisplay.build import choose_date
from musicmap.linking.outputs import own_calendar_silent
from musicmap.venuesite.adapters import html_fields


def test_untimed_listing_the_venue_itself_does_not_show():
    P = pd.DataFrame([("a", "v", "2027-01-02", "7 pm", True), ("b", "v", "2027-01-20", "7 pm", True), ("c", "v", "2027-01-10", None, False),
                      ("d", "v", "2027-02-10", None, False), ("e", "w", "2027-01-10", None, False), ("f", "v", "2027-01-11", None, False)],
                     columns=["event_id", "venue_id", "date", "start", "_vs"])
    assert own_calendar_silent(P, {"f": 2}) == {"c"}      # d is past the venue's own list, w has none, f has two sources


def test_songkick_dawn_entry_has_no_confirmed_date():
    g = lambda h, *src: pd.DataFrame([dict(obs_id=s, source=s, date="2026-12-30", start_local=f"2026-12-30T{h}:00", title="Ripe") for s in src])
    ev = NS(event_id="e", date="2026-12-29", date_conflict=False)
    assert choose_date(ev, g("03:30", "songkick"), [], set())[1]
    ev.date = "2026-12-30"
    assert not choose_date(ev, g("20:00", "songkick"), [], set())[1]


def test_start_from_the_event_link():
    it = html_fields('<div><h3>Joe Taino</h3><p>January 16, 3:00 pm</p><a href="/events/joe/?id=7&date=2027-01-16&begin=14:30:00">more</a></div>', "https://x.nyc/",
                     dict(title="h3", date="p", event_url="a", start_from_url=r"date=(?P<date>\d{4}-\d\d-\d\d)&begin=(?P<time>\d\d:\d\d)"))
    assert it["start"] == "2027-01-16T14:30" and "date" not in it
