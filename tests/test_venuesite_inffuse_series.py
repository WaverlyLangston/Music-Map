"""inffuse v4: weekly nights that share an Eventbrite series link take the link of their own date."""
from types import SimpleNamespace

from musicmap.venuesite.plat import inffuse


class Ctx:
    def __init__(self, pages, series):
        self.pages, self.series, self.stats, self.calls = pages, series, {}, []

    def get(self, url, max_age_h=None, **kw):
        self.calls.append(url)
        b = self.pages.get(url)
        return SimpleNamespace(ok=b is not None, body=b or "")

    def get_json(self, url, params=None, **kw):
        sid = url.rstrip("/").split("/")[-2]
        return self.series.get(sid), None


PARENT = "https://www.eventbrite.com/e/111/"
VANITY = "https://sour-mouse-x.eventbrite.com"


def _kid(day, n):
    return {"start": {"local": f"{day}T20:30:00"}, "url": f"https://www.eventbrite.com/e/jam-{n}", "status": "live"}


def test_each_night_takes_its_own_series_date():
    ctx = Ctx({PARENT: '{"isSeries":true,"seriesId":"111"}', VANITY: '"isSeries":true,"seriesId":"222"',
               "https://www.eventbrite.com/e/333": '"isSeries":false'},
              {"111": {"events": [_kid("2027-01-04", 1), _kid("2027-01-11", 2)], "pagination": {}},
               "222": {"events": [_kid("2027-01-03", 9)], "pagination": {}}})
    items = [{"start": "2027-01-04T20:30:00-05:00", "ticket_url": PARENT},
             {"start": "2027-01-11T20:30:00-05:00", "ticket_url": PARENT},
             {"start": "2027-01-18T20:30:00-05:00", "ticket_url": PARENT},       # no series date that day: dropped
             {"start": "2027-01-03T20:00:00-05:00", "ticket_url": VANITY},
             {"start": "2027-01-05T20:00:00-05:00", "ticket_url": "https://www.eventbrite.com/e/333"},
             {"start": "2027-01-06T20:00:00-05:00", "ticket_url": None}]
    out = inffuse.series_links(ctx, items)
    assert [o["ticket_url"] for o in out] == ["https://www.eventbrite.com/e/jam-1", "https://www.eventbrite.com/e/jam-2",
                                             None, "https://www.eventbrite.com/e/jam-9",
                                             "https://www.eventbrite.com/e/333", None]
    assert ctx.stats["series_links"] == {"resolved": 3, "kept": 0, "dropped": 1}
    assert ctx.calls.count(PARENT) == 1          # each link page read once
