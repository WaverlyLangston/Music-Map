"""Genre round (2026-12-20): Bowery Palace event-page merge (tw_wp detail) and Eventbrite series dates (v7)."""
from types import SimpleNamespace

from musicmap.venuesite import adapters
from musicmap.venuesite.plat import eventbrite_org

PAGE = """<div class="tw-section"><div class="tw-name event-title"> Dead Disco </div>
<div class="tw-attractions"> with <span>B Monea'</span> </div>
<div class="tw-venue-details"><span class="tw-venue-name"> Bowery Palace </span></div>
<div class="tw-date-time"><span class="tw-event-date">January 3</span><span class="tw-event-time">@ 8:00 PM</span>
<span class="tw-event-door-time-complete">(Doors: <span class="tw-event-door-time">7:00 PM</span>)</span></div>
<div class="tw-age-restriction">21 and up</div><span class="tw-price">$15.79</span></div>"""


class Ctx:
    def __init__(self, pages=None, json_pages=None):
        self.pages, self.json_pages, self.stats = pages or {}, json_pages or {}, {"errors": []}

    def get(self, url, **kw):
        b = self.pages.get(url)
        return SimpleNamespace(ok=b is not None, body=b or "", url=url, fetched_at="t")

    def get_json(self, url, params=None, **kw):
        return self.json_pages.get(url), SimpleNamespace(url=url, fetched_at="t")


def test_tw_detail_merge_fills_lineup_age_doors():
    u = "https://www.bowerypalace.com/tm-event/dead-disco/"
    items = [{"title": "Dead Disco", "date": "2027-01-03", "start": "2027-01-03T20:00", "event_url": u}]
    out = adapters._tw_detail_merge(Ctx({u: PAGE}), {"attractions_support": True}, items)
    it = out[0]
    assert [p["name"] for p in it["performers"]] == ["B Monea'"]
    assert it["performers"][0]["role"] == "support" and it["performers"][0]["act_list"]
    assert it["age_text"] == "21 and up" and "7:00" in it["doors_text"]


def test_series_expands_to_every_date():
    u = "https://www.eventbrite.com/e/michael-williams-tickets-1120281545259"
    page = '{"isOnline":false,"isSeries":true,"seriesId":"1120281545259","vertical":"ticket"}'
    kid = lambda i, d: {"id": i, "name": {"text": "Michael Williams"}, "url": f"https://www.eventbrite.com/e/mw-{i}",
                        "start": {"local": f"{d}T21:30:00"}, "end": {"local": f"{d}T23:00:00"}, "status": "live",
                        "ticket_availability": {"minimum_ticket_price": {"major_value": "10.00"}}}
    api = eventbrite_org.SERIES_API.format(sid="1120281545259")
    ctx = Ctx({u: page}, {api: {"events": [kid("1", "2027-02-13"), kid("2", "2027-02-20")], "pagination": {}}})
    parent = {"title": "Michael Williams", "event_url": u, "extras": {"venue": "Groove"}}
    other = {"title": "KEELIN", "event_url": "https://www.eventbrite.com/e/keelin"}
    out = eventbrite_org.expand_series(ctx, {"venue_match": "groove"}, [parent, other])
    assert [o.get("start") for o in out[:2]] == ["2027-02-13T21:30", "2027-02-20T21:30"]
    assert out[0]["event_url"] == "https://www.eventbrite.com/e/mw-1" and out[0]["price_min"] == 10.0
    assert out[2]["title"] == "KEELIN"


def test_livenation_event_facts_takes_own_block_only():
    from musicmap.venuesite.plat import livenation
    body = ('{\\"targetingArguments\\":{\\"genrename\\":\\"Metal\\",\\"segmentname\\":\\"Music\\"},\\"event\\":{'
            '\\"discovery_id\\":\\"k7vGF_f91zFK8\\",\\"tm_id\\":\\"00006545CAE084D0\\",\\"name\\":\\"TesseracT\\",'
            '\\"url\\":\\"https://www.ticketmaster.com/tesseract-new-york-new-york-01-07-2027/event/00006545CAE084D0\\",'
            '\\"genre\\":\\"Metal\\",\\"segment\\":\\"Music\\",\\"important_info\\":\\"Age Restriction: 16+ Unless '
            'Accompanied by a Guardian Doors open 7PM All set times\\",\\"artists\\":[]},\\"upsells\\":[{'
            '\\"discovery_id\\":\\"k7vGF_fbqJRCo\\",\\"url\\":\\"https://www.ticketmaster.com/coat-check/event/X\\"}]}')
    f = livenation.event_facts(body, "k7vGF_f91zFK8")
    assert f["ticket_url"].endswith("/event/00006545CAE084D0")
    assert (f["segment"], f["genre"]) == ("Music", "Metal")
    assert livenation.DOORS_RX.search(f["important_info"]).group(1) == "7PM"
    assert livenation.AGE_RX.search(f["important_info"]).group(1) == "16+"
    assert livenation.event_facts(body, "nope") == {}


def test_livenation_show_time():
    from musicmap.venuesite.plat import livenation
    m = livenation.SHOW_RX.search("DOORS - 7:00 PM SHOW - 8:00 PM Showtime is subject to change")
    assert m.group(1) == "8:00 PM"
    assert livenation.SHOW_RX.search("Doors open 7PM All set times and opening acts are subject to change") is None


def test_livenation_drops_second_listing(monkeypatch):
    from musicmap.venuesite.plat import livenation as L
    items = [{"title": "Almost Queen: A tribute", "start": "2026-12-15T19:00:00-05:00",
              "event_url": "https://www.livenation.com/event/k7vGF_K5YHBaG/x"},
             {"title": "Almost Queen - A tribute", "start": "2026-12-15T19:00:00-05:00",
              "event_url": "https://www.livenation.com/event/rZ7HnEZ1AfuebV/x"},
             {"title": "Other Show", "start": "2026-12-16T19:00:00-05:00",
              "event_url": "https://www.livenation.com/event/rZ7Hn_other/x"}]
    monkeypatch.setattr(adapters, "jsonld", lambda ctx, cfg: [dict(i) for i in items])
    body = ('\\"discovery_id\\":\\"k7vGF_K5YHBaG\\",\\"url\\":\\"https://www.ticketmaster.com/a/event/1\\",'
            '\\"segment\\":\\"Music\\",\\"important_info\\":\\"DOORS - 7:00 PM SHOW - 8:00 PM\\"')
    ctx = Ctx({items[0]["event_url"]: body, items[1]["event_url"]: "<html></html>", items[2]["event_url"]: "<html>"})
    out = L.collect(ctx, {})
    assert [o["title"] for o in out] == ["Almost Queen: A tribute", "Other Show"]
    assert out[0]["start"] == "2026-12-15T20:00" and ctx.stats["second_listings_dropped"]


def test_charge_applies_only_on_named_days():
    c = eventbrite_org.charge_applies
    t = "$10 Music Charge Fridays, Saturdays, and holiday Sundays"
    assert c(t, "2027-01-08") is True and c(t, "2027-01-10") is False and c(t, "2027-01-17") is None
    assert c("$15 music charge", "2027-01-10") is True
