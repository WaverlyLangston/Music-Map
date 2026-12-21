"""ical: a Google Calendar rule with a local DTSTART (TZID) and a UTC UNTIL is expanded, not dropped (2026-12-21)."""
from datetime import date

from musicmap.venuesite import settings
from musicmap.venuesite.adapters import ical_items

ICS = """BEGIN:VCALENDAR
BEGIN:VEVENT
DTSTART;TZID=America/New_York:20260611T190000
DTEND;TZID=America/New_York:20260611T200000
RRULE:FREQ=MONTHLY;UNTIL=20270813T035959Z;BYDAY=2TH
EXDATE;TZID=America/New_York:20261112T190000
UID:x@google.com
SUMMARY:Live music Neighborhood Originals: Celeste Krishna
END:VEVENT
END:VCALENDAR
"""


def test_tzid_start_with_utc_until(monkeypatch):
    monkeypatch.setattr(settings, "WINDOW_START", date(2027, 1, 1))
    monkeypatch.setattr(settings, "WINDOW_END", date(2027, 2, 28))
    got = [(it["date"], it["start"]) for it in ical_items(ICS, "u")]
    assert ("2027-01-14", "2027-01-14T19:00:00") in got
    assert ("2027-02-11", "2027-02-11T19:00:00") in got
