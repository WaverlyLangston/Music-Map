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


def _aeg_event(title, supporting, supporting_text, presented=None):
    return {"eventId": 1, "venue": {"venueId": "1"}, "publishStatus": 1, "eventDateTime": "2026-12-10T20:00:00",
            "doorDateTime": "2026-12-10T19:00:00", "title": {"headliners": title, "headlinersText": title,
            "eventTitleText": title, "supporting": supporting, "supportingText": supporting_text,
            "presentedByText": presented}, "associations": {}}


def test_aeg_support_line_keeps_unlinked_acts_in_order():
    from musicmap.venuesite.plat import aeg
    sup = ('<a href="/artists/205995/trapped-under-ice-tickets">Trapped Under Ice</a>, Breakdown (Blacklisted '
           'Line-up), <a href="/artists/1113277/end-it-tickets">End It</a>, Raw Brigade, Iron Mind, Fröthing Mad')
    txt = "Trapped Under Ice, Breakdown (Blacklisted Line-up), End It, Raw Brigade, Iron Mind, Fröthing Mad"
    it = aeg.items_from([_aeg_event("Twenty Years of Flatspot Records", sup, txt)], {}, "u")[0]
    assert [p["name"] for p in it["performers"]] == ["Trapped Under Ice", "Breakdown", "End It", "Raw Brigade",
                                                      "Iron Mind", "Fröthing Mad"]


def test_aeg_title_headliner_and_presented_by_filter():
    from musicmap.venuesite.plat import aeg
    cfg = {"title_headliner_with_support": True, "exclude_presented_by": "twisted spine"}
    evs = [_aeg_event("Strings from Paris", "Aaron Paris", "Aaron Paris"),
           _aeg_event("Chuck Palahniuk: Galleria w/ Eric LaRocca", None, None, "The Twisted Spine Presents"),
           _aeg_event("MOD SUN: Don't Be A Poet Tour", "Public Works", "Public Works")]
    out = aeg.items_from(evs, cfg, "u")
    from musicmap.venuesite.tagging import is_tagged
    assert is_tagged(out.pop(1)) and len(out) == 2      # the author talk is tagged, not dropped (FT3)
    assert [(p["name"], p["role"]) for p in out[0]["performers"]] == [("Strings from Paris", "headliner"),
                                                                       ("Aaron Paris", "support")]
    assert [p["name"] for p in out[1]["performers"]] == ["Public Works"]


def test_wix_nights_from_date_text():
    from datetime import datetime
    from musicmap.venuesite.plat.wix_warmup import nights
    f = datetime(2027, 1, 7, 20, 0)
    assert [n.day for n in nights("January 7th-8th", f)] == [7, 8]
    assert [n.day for n in nights("January 7th & 9th", f)] == [7, 9]
    assert [(n.month, n.day) for n in nights("Jan 31 - Feb 1", datetime(2027, 1, 31, 19))] == [(1, 31), (2, 1)]
    assert nights("January 7th", f) == [f] and nights("February 2nd-3rd", f) == [f]
    assert all(n.hour == 20 for n in nights("January 7th-8th", f))


def test_date_lines_cards():
    from musicmap.venuesite.plat import date_lines
    page = ("<ul><li class='bmh-card'><div class='bmh-card-date'>December 14, 2026 &middot; 7:00 PM</div>"
            "<h3 class='bmh-card-title'>Salsa Night</h3><p>Doors open at 6:30 pm</p>"
            "<a href='https://ci.ovationtix.com/36821/performance/1'>Get Tickets</a></li>"
            "<li class='bmh-card'><div class='bmh-card-date'>December 15, 2026 &middot; 8:00 PM</div>"
            "<h3 class='bmh-card-title'>Jazz Trio</h3><a href='https://ci.ovationtix.com/36821/performance/2'>Get "
            "Tickets</a></li></ul>")
    cfg = {"urls": ["https://bronxmusichall.org/"], "card_rx": "<li class=.bmh-card.>",
           "date_line": r"^(?P<date>[A-Z][a-z]+ \d{1,2}, \d{4})\s*·\s*(?P<time>\d{1,2}:\d{2}\s*[AP]M)$",
           "title_offset": 1, "ticket_link_rx": r"ovationtix\.com/(?!trs/)",
           "doors_rx": r"doors open (?:at )?(\d{1,2}(?::\d{2})?\s*[ap]\.?m\.?)"}
    out = date_lines.collect(Ctx({"https://bronxmusichall.org/": page}), cfg)
    assert [(o["title"], o["ticket_url"][-1], o.get("doors_text")) for o in out] == [
        ("Salsa Night", "1", "6:30 pm"), ("Jazz Trio", "2", None)]


def test_dice_v7_page_order_and_free():
    from musicmap.venuesite.plat import dice_venue as dv
    ev = {"_lineup_list": [{"name": "Eli", "is_headliner": True}, {"name": "Mateo"}, {"name": "Ana"}]}
    assert [p["name"] for p in dv._lineup(ev, "")] == ["Eli", "Mateo", "Ana"]
    e = {"id": "1", "name": "Free Night", "perm_name": "x", "dates": {"event_start_date": f"{dv.WINDOW_START.isoformat()}T20:00:00-05:00"},
         "price": {"amount_from": 0, "currency": "USD"}}
    it = dv.item_of(e, None, "u", None)
    assert it["free"] is True and it["price_min"] is None
    e2 = {**e, "price": {"amount_from": 0, "amount_to": 2000}}
    assert dv.item_of(e2, None, "u", None)["free"] is None


def test_stone_calendar_parse():
    from musicmap.venuesite.plat import stone_calendar as sc
    h = ('<span class="date">1/6 Wednesday <span class="volunteer"></span></span><br> <span class="time">8:30 pm<br></span>'
         '<span class="calendarname">SOLO<br></span> <span class="text">Shelley Hirsch (voice)<br></span>'
         '<span class="description"></span><br><span class="date">1/7 Thursday</span><span class="time">8:30 pm</span>'
         '<span class="calendarname">TRIO</span><span class="text">Shelley Hirsch (voice) Hans Tammen (guitar) Ken Filiano (bass)</span>'
         '<span class="date">2/1 Monday</span><span class="time">8:30 pm</span><span class="calendarname">X</span>')
    it = sc.parse(h, 2027, 1, "u", None)
    assert [i["date"] for i in it] == ["2027-01-06", "2027-01-07"]
    assert [p["name"] for p in it[1]["performers"]] == ["Shelley Hirsch", "Hans Tammen", "Ken Filiano"]
    assert it[0]["time_text"] == "8:30 pm" and it[0]["title"] == "SOLO"


def test_p13_shows_parse():
    from musicmap.venuesite.plat import p13_shows as ps
    h = ("<ul class='the-shows'><li class='show-group mover show-2' data-eid='TWL6843876'><div class='listing-title'><h2>"
         "<a href='https://sonyhall.com/shows/?eid=TWL6843876'>Harlem Gospel Choir - Christmas Day Show </a></h2></div>"
         "<div class='date-display'><time datetime='2026-12-25'>Dec 25</time></div>"
         "<div class='tod'>DOORS 6:00pm <span>|</span> SHOW 8:00pm</div>"
         "<a href='https://www.ticketmaster.com/event/0000652ECFC2E245?brand=sonyhall'>get tickets</a></li></ul>")
    it = ps.parse_items(h, "u", None)[0]
    assert it["date"] == "2026-12-25" and it["time_text"] == "8:00pm" and it["doors_text"] == "6:00pm"
    assert it["ticket_url"].startswith("https://www.ticketmaster.com/event/") and it["source_event_id"] == "TWL6843876"


def test_p13_show_page_two_times():
    from musicmap.venuesite.plat import p13_shows as ps
    h = ("<div class='date-display'><span class='day'>Feb 3</span><span class='tod'>DOORS 6:00pm <span>|</span> SHOW 7:00pm</span>"
         "<div class='tickets-desktop'><a href='https://www.ticketmaster.com/event/A1'>get tickets</a></div></div>"
         "<div class='date-display'><span class='day'>Feb 3</span><span class='tod'>DOORS 9:00pm <span>|</span> SHOW 9:30pm</span></div>"
         "<div class='tickets-desktop'><a href='https://www.ticketmaster.com/event/A2'>get tickets</a></div>"
         "<p>Standing Room Only $39.50<br>$20 Minimum Per Person at Tables<br>All Ages for Entry</p>"
         "<ul class='attractions'><li><h2>The Sergio Mendes Band</h2></li></ul>")
    rows = ps.parse_show_page(h, {"date": "2027-02-03", "title": "X", "event_url": "u", "ticket_url": None})
    assert [(r["date"], r["time_text"], r["ticket_url"][-2:]) for r in rows] == [("2027-02-03", "7:00pm", "A1"), ("2027-02-03", "9:30pm", "A2")]
    assert rows[0]["price_min"] == 39.5 and rows[0]["age_text"] == "all ages" and rows[0]["performers"][0]["name"] == "The Sergio Mendes Band"
    assert ps._plat("https://feverup.com/m/1") == "fever"


def test_stone_split_times():
    from musicmap.venuesite.plat import stone_calendar as sc
    assert sc.split_times("8:30 pm") == ["8:30 pm"]
    assert sc.split_times("8:30 & 10 pm") == ["8:30 pm", "10 pm"]
    assert sc.split_times("") == []


def test_stone_two_sets_one_night():
    from musicmap.venuesite.plat import stone_calendar as sc
    h = ('<span class="date">1/27 Wednesday</span><span class="time">8:30 pm</span><span class="calendarname">SOLO</span>'
         '<span class="text">Ned Rothenberg (reeds)</span><span class="time">10 pm</span><span class="calendarname">TRIO</span>'
         '<span class="text">Ned Rothenberg (reeds) Billy Martin (drums) Shahzad Ismaily (bass)</span>')
    it = sc.parse(h, 2027, 1, "u", None)
    assert [(i["title"], i["time_text"], len(i["performers"])) for i in it] == [("SOLO", "8:30 pm", 1), ("TRIO", "10 pm", 3)]


def test_seetickets_wl_parse():
    from musicmap.venuesite.plat import seetickets_wl as st
    lst = ('<div id="li701691" class="search-event"><div class="get-tickets-overlay"><a href="/event/kiwi-jr/701691?afflky=B" '
           'aria-label="Buy tickets for Kiwi Jr. on January 08 2027">GET TICKETS</a></div><div class="event-name">Kiwi Jr.</div></div>')
    c = st.cards(lst)[0]
    assert c["date"] == "2027-01-08" and c["id"] == "701691"
    ev = ('<meta name="description" content="Baby\'s Presents: Kiwi Jr.+ Doors @630pm~+ Show @7pm~~+ 21+~"/>'
          '<script type="application/ld+json">{"@type":"Event","name":"Kiwi Jr.","startDate":"2027-01-08T19:00",'
          '"offers":{"lowPrice":"$21.22","highPrice":"$21.22","priceCurrency":"USD"},'
          '"performer":[{"name":"Kiwi Jr."},{"name":"Lightheaded"},{"name":"Guyscrapers"}]}</script>'
          '<section class="event-hero"><div class="event-hero__title">Kiwi Jr.</div>'
          '<span><span class="doortime-label"> Doors: </span>6:30PM | </span></section>')
    it = st.event(ev, c, c["url"], None)
    assert it["start"] == "2027-01-08T19:00" and it["doors_text"] == "6:30PM" and it["price_min"] == 21.22
    assert it["age_text"] == "21+" and [p["name"] for p in it["performers"]] == ["Kiwi Jr.", "Lightheaded", "Guyscrapers"]


def test_seetickets_wl_v2_soldout_musicevent_listonly():
    from musicmap.venuesite.plat import seetickets_wl as st
    c = {"date": "2027-01-20", "url": "https://wl.seetickets.us/event/ruth-b/702997", "title": "Ruth B.", "id": "702997"}
    so = ('<section class="event-hero"><div class="event-hero__title">Ruth B.</div><time datetime="2027-01-20T19:00">x</time>'
          '<span class="doortime-label"> Doors: </span>6:30PM</section><p>Tickets are not available.</p><a>JOIN WAITLIST</a>')
    it = st.event(so, c, c["url"], None)
    assert it["start"] == "2027-01-20T19:00" and it["status_text"] == "sold out"
    me = '<script type="application/ld+json">{"@type":"MusicEvent","name":"Adult DVD","startDate":"2027-02-10T19:30"}</script>'
    assert st.event(me, c, c["url"], None)["start"] == "2027-02-10T19:30"
    assert st.event("<div>app</div>", c, c["url"], None)["start"] is None
    assert st.event("<p>Tue, Jan 12, 2027 - Tue, Jan 19, 2027</p>", c, c["url"], None) == {"skip": "runs over several days"}


def test_arena_events_detail():
    from musicmap.venuesite.plat import arena_events as ae
    h = ('<li class="date"><span class="m-date__singleDate"><span class="m-date__month">January </span><span class="m-date__day">03</span>'
         '<span class="m-date__year">, 2027</span></span><span class="time"> 2:00PM</span></li>'
         '<li class="sale"><a class="tickets" href="http://www.ticketmaster.com/event/3000650BFC6E6E41">On Sale Now</a></li>'
         '<span class="doors-open"> 60 minutes prior</span><div class="event_header"><h1>Harlem Globetrotters</h1><h2>Rivalry Tour</h2></div>'
         '<div class="showings"><ul><li class="entry"><span class="m-date__month">January </span><span class="m-date__day"> 03</span>'
         '<span class="time">2:00PM</span></li><li class="entry"><span class="m-date__month">January </span><span class="m-date__day"> 03</span>'
         '<span class="time">7:00PM</span></li></ul></div>')
    r = ae.detail(h, "u", None)
    assert [(x["date"], x["time_text"]) for x in r] == [("2027-01-03", "2:00PM"), ("2027-01-03", "7:00PM")]
    assert r[0]["title"] == "Harlem Globetrotters" and r[0]["ticket_url"].startswith("http://www.ticketmaster.com/event/")
    assert ae.detail_links('<a href=\\"https:\\/\\/www.barclayscenter.com\\/events\\/detail\\/x-2027 \\">', "https://www.barclayscenter.com/events") == ["https://www.barclayscenter.com/events/detail/x-2027"]


def test_arena_doors_relative():
    from musicmap.venuesite.plat import arena_events as ae
    assert ae.doors_for(" 60 minutes prior to the scheduled start time", "7:00PM") == "6:00PM"
    assert ae.doors_for("1 hour prior", "8:00PM") == "7:00PM"
    assert ae.doors_for("Doors 6:30PM", "8:00PM") == "6:30PM"
    assert ae.doors_for(None, "8:00PM") is None


def test_seetickets_wl_v3_talent_and_details_age():
    from musicmap.venuesite.plat import seetickets_wl as st
    c = {"date": "2027-01-20", "url": "https://wl.seetickets.us/event/ruth-b/702997", "title": "Ruth B.", "id": "702997"}
    h = ('<meta name="description" content="Presents: x 21+"/><section class="event-hero"><div class="event-hero__title">Ruth B.</div>'
         '<time datetime="2027-01-20T19:00">x</time></section><p>Tickets are not available.</p><a>JOIN WAITLIST</a>'
         '<div id="talent"><h5 class="talent-list strong">Ruth B. </h5><p class="talent-list">Syd Hudson </p></div>'
         '<div class="event-details"><p>+ Doors @630pm</p><p>~~+ 18+</p></div>')
    it = st.event(h, c, c["url"], None)
    assert [p["name"] for p in it["performers"]] == ["Ruth B.", "Syd Hudson"] and it["age_text"] == "18+"
    h2 = '<div id="talent"><h5 class="talent-list">Thangorodrim / Hoarfrost / Naginah </h5></div><time datetime="2027-01-29T19:30">x</time>'
    assert [p["name"] for p in st.event(h2, c, c["url"], None)["performers"]] == ["Thangorodrim", "Hoarfrost", "Naginah"]


def test_seetickets_title_lineup():
    from musicmap.venuesite.plat import seetickets_wl as st
    assert st.title_lineup("VENUS X, MIKEQ & SPECIAL GUESTS") == ["VENUS X", "MIKEQ"]
    assert st.title_lineup("C86'd #26 - Alyvia, Wellness, Silk, Elegy For Lenore + More") == ["Alyvia", "Wellness", "Silk", "Elegy For Lenore"]
    assert st.title_lineup("PÚBLICA, KANAL NULA, SATURNISM, SPECIAL GUEST") == ["PÚBLICA", "KANAL NULA", "SATURNISM"]
    assert st.title_lineup("Surprise Headliner + Josephine Network + Kurt Baker & The 3 A.M's") == ["Josephine Network", "Kurt Baker & The 3 A.M's"]


def test_seetickets_location_kept():
    from musicmap.venuesite.plat import seetickets_wl as st
    c = {"date": "2027-01-08", "url": "u", "title": "X", "id": "1"}
    h = '<script type="application/ld+json">{"@type":"MusicEvent","name":"X","startDate":"2027-01-08T19:00","location":{"name":"Woodhaven House"}}</script>'
    assert st.event(h, c, "u", None)["extras"]["seetickets_location"] == "Woodhaven House"


def test_dice_v8_section_header_time():
    from musicmap.venuesite.plat import dice_venue as dv
    d = dv.WINDOW_START.isoformat()
    ev = {"id": "1", "name": "Brooklyn Music Lab Winterfest", "perm_name": "x",
          "dates": {"event_start_date": f"{d}T18:00:00-05:00"}, "price": {"amount_from": 2000},
          "_lineup_list": [{"type": "section_header", "time": f"{d}T19:00:00-05:00", "title": "Performance"},
                           {"type": "artist", "name": "Janis Siegel", "is_headliner": True}]}
    it = dv.item_of(ev, ev, "u", None)
    assert it["start"].startswith(f"{d}T19:00") and it["doors"].startswith(f"{d}T18:00")
    assert [p["name"] for p in it["performers"]] == ["Janis Siegel"]
    assert dv._lineup({"summary_lineup": {"top_artists": [{"name": "Show"}]}}, "") == []



def test_shrine_v3_sets_and_cells():
    from datetime import date
    from musicmap.venuesite.plat import shrine_calendar as sc
    a = sc.one_set(date(2027, 1, 2), "12am-3:45am: Dj Birane - Afro Fusion")
    assert a["date"] == "2027-01-03" and a["start"] == "2027-01-03T00:00:00-05:00" and a["end"] == "2027-01-03T03:45:00-05:00"
    b = sc.one_set(date(2026, 12, 23), "7pm-8pm - Christopher Pannella")
    assert b["start"] == "2026-12-23T19:00:00-05:00" and b["title"] == "Christopher Pannella"
    c = sc.one_set(date(2027, 1, 23), "10-12am LIC Groove")
    assert c["start"] == "2027-01-23T22:00:00-05:00" and c["end"] == "2027-01-24T00:00:00-05:00"
    from musicmap.venuesite.extract import parse_start
    assert parse_start(a["start"])[1] == "00:00"
    h = ('<table><tr><td><span class="dy">December 31</span><p><a id="t1">12am: DJ Alino</a></p></td>'
         '<td><span class="dy">January 1</span><p>9pm: Thomas Milovac</p></td></tr></table>')
    cs = sc.cells(h, date(2026, 12, 31))
    assert [d.isoformat() for d, _ in cs] == ["2026-12-31", "2027-01-01"] and cs[1][1][0][0] == "9pm: Thomas Milovac"



def test_dice_v8_performing_time():
    from musicmap.venuesite.plat import dice_venue as dv
    d = dv.WINDOW_START.isoformat()
    ev = {"id": "2", "name": "APAP Showcase - Mireya Ramos", "perm_name": "y",
          "dates": {"event_start_date": f"{d}T21:00:00-05:00"},
          "_lineup_list": [{"name": "Mireya Ramos", "is_headliner": False, "performing_time": f"{d}T21:30:00-05:00"}]}
    it = dv.item_of(ev, ev, "u", None)
    assert it["start"].startswith(f"{d}T21:30") and it["doors"].startswith(f"{d}T21:00")



def test_dice_v8_named_section_headers_stay_acts():
    from musicmap.venuesite.plat import dice_venue as dv
    ev = {"_lineup_list": [{"type": "section_header", "title": "Sayward", "time": "x"},
                           {"type": "section_header", "title": "Maddie Pizzarelli"}, {"type": "section_header", "title": "Performance"}]}
    assert [p["name"] for p in dv._lineup(ev, "Sayward, Maddie Pizzarelli")] == ["Sayward", "Maddie Pizzarelli"]



def test_dice_v8_doors_close_is_not_start():
    from musicmap.venuesite.plat import dice_venue as dv
    d = dv.WINDOW_START.isoformat()
    ev = {"id": "3", "name": "NYMS NEW YEAR 2027", "perm_name": "z", "dates": {"event_start_date": f"{d}T19:00:00-05:00"},
          "_lineup_list": [{"type": "artist", "name": "Nicky Bagels"},
                           {"type": "section_header", "title": "Doors Close", "time": f"{d}T22:00:00-05:00"}]}
    it = dv.item_of(ev, ev, "u", None)
    assert it["start"].startswith(f"{d}T19:00") and [p["name"] for p in it["performers"]] == ["Nicky Bagels"]


def test_lpr_page_rows():
    from musicmap.venuesite.plat import lpr_events as le
    h = ('<div class="date_time_info"><p><span>Fri January 29th, 2027</span></p><p><span>7:30PM</span></p></div>'
         '<div class="event_space"><div><p>Main Space</p></div></div><div class="event_extra_info"><p>Minimum Age: 18+</p>'
         '<p>Doors Open: 6:30PM</p><p>Show Time: 7:30PM</p><p>Event Ticket: $25-$50</p><p>Day of Show: $30-$50</p></div>'
         "<a href='/?genres=art-rock'><h5 class='catTitle'>art rock</h5></a><a href='https://kydlabs.com/b/BUa85947af'>LPR Presents</a>"
         "<div class='footer_buy_link'><a href='https://kyd.to/bMOjNDXO'> purchase tickets </a></div>")
    r = le.page_rows(h, "The David Bowie Engagement", "u", None)[0]
    assert (r["date"], r["time_text"], r["doors_text"], r["age_text"], r["price_min"], r["price_max"], r["room"]) == \
        ("2027-01-29", "7:30PM", "6:30PM", "18+", 25.0, 50.0, "Main Space")
    assert r["ticket_url"] == "https://kyd.to/bMOjNDXO" and r["genre_text"] == "art rock"



def test_lpr_faq_is_not_sold_out():
    from musicmap.venuesite.plat import lpr_events as le
    h = ('<div class="date_time_info"><span>Fri January 29th, 2027</span><span>7:30PM</span></div>'
         '<p>If you are looking for a ticket to a sold out show, add your info to the Waitlist.</p>')
    assert le.page_rows(h, "The David Bowie Engagement", "u", None)[0]["status_text"] is None
    assert le.page_rows(h, "SOLD OUT: Cloud Nothings", "u", None)[0]["status_text"] == "sold out"


def test_apollo_cards_and_details():
    from musicmap.venuesite.plat import apollo_events as ap
    lst = ('<div role="listitem"><h3>MLK Young Changemakers</h3>'
           '<div fs-cmsfilter-type="date" fs-cmsfilter-field="dateFilter" fs-cmsfilter-range="from">2027-01-18</div>'
           '<div fs-cmsfilter-field="dateFilter" fs-cmsfilter-range="to">2027-01-18</div>'
           '<div fs-cmsfilter-field="categories">Free Events</div><a href="/event/mlk-young-changemakers" class="event-calendar_button">View Event</a></div>')
    c = ap.cards(lst, "https://www.apollotheater.org/ticket-and-events")[0]
    assert c["from"] == c["to"] == "2027-01-18" and c["url"].endswith("/event/mlk-young-changemakers") and c["categories"] == ["Free Events"]
    ev = ('<h1>Best of The Apollo</h1><div class="event-details_container"><div class="event-details_list-details"><div>Doors Open<br/></div><div>6:00 PM </div></div>'
          '<div class="event-details_list-details"><div>Show Starts</div><div>7:00 PM </div></div>'
          '<div class="event-details_list-details w-condition-invisible"><div>Ages</div><div></div></div>'
          '<div class="event-details_list-details"><div>Where</div><div>The Howard Theatre, Washington, D.C.</div></div></div>'
          '<a data-analytics="buy-ticket" href="https://www.ticketmaster.com/event/1">Buy</a>')
    d = ap.details(ev)
    assert d["doors open"] == "6:00 PM" and d["show starts"] == "7:00 PM" and "ages" not in d and d["where"].startswith("The Howard")


def test_petes_calendar_parse():
    from musicmap.venuesite.plat import petes_calendar as pc
    h = ('<div class="CalendarStyles-module__tmvpPa__styledDate">January 2nd (Saturday)</div>'
         '<div class="CalendarStyles-module__tmvpPa__event"><div class="CalendarStyles-module__tmvpPa__styledContentContainer">'
         '<a href="https://www.instagram.com/looselipscomedy/"><h3 class="CalendarStyles-module__tmvpPa__styledTitle">Loose Lips Mic</h3></a>'
         '<p class="CalendarStyles-module__tmvpPa__styledContent">3:30pm</p>'
         '<p class="CalendarStyles-module__tmvpPa__styledContent">Loose Lips is a comedy open mic</p></div></div>'
         '<div class="CalendarStyles-module__tmvpPa__event"><h3 class="CalendarStyles-module__tmvpPa__styledTitle">Ivan Rene</h3>'
         '<p class="CalendarStyles-module__tmvpPa__styledContent">10pm</p></div>')
    r = pc.parse(h, "u", None)
    assert [(x["date"], x["time_text"], x["title"]) for x in r] == [("2027-01-02", "3:30pm", "Loose Lips Mic"), ("2027-01-02", "10pm", "Ivan Rene")]
    assert r[0]["description"].startswith("Loose Lips") and pc.day_of("January 1st (Friday)").isoformat() == "2027-01-01"


def test_eventbrite_for_sale_range():
    from musicmap.venuesite.plat.eventbrite_org import for_sale_range
    j = {"ticket_classes": [
        {"on_sale_status": "SOLD_OUT", "variants": [{"total_cost": {"major_value": "23.18"}}]},
        {"on_sale_status": "AVAILABLE", "variants": [{"total_cost": {"major_value": "33.85"}}]},
        {"on_sale_status": "AVAILABLE", "donation": True, "cost": {"major_value": "5.00"}},
        {"on_sale_status": "AVAILABLE", "cost": {"major_value": "40.00"}, "fee": {"major_value": "4.92"}}]}
    assert for_sale_range(j) == (33.85, 44.92)
    assert for_sale_range({"ticket_classes": [{"on_sale_status": "SOLD_OUT", "cost": {"major_value": "9"}}]}) is None


def test_citywinery_items():
    from musicmap.venuesite.plat.citywinery_events import items_from
    evs = [{"_id": "a", "name": "Band  X", "start": "2027-01-15T01:00:00.000Z", "locationName": "Main Stage, City Winery NYC",
            "attributes": {"primary_genre": "Rock"}, "seoSettings": {"tags": ["Main Stage", "Rock"]}, "startingPrice": 45.6,
            "saleStatus": "soldOut", "url": "band-x-1"},
           {"_id": "b", "name": "Comic", "start": "2027-01-16T01:00:00.000Z", "locationName": "The Loft at City Winery NYC",
            "attributes": {"primary_genre": "Comedy"}, "seoSettings": {"tags": ["Comedy"]}},
           {"_id": "c", "name": "Pier show", "start": "2027-01-16T01:00:00.000Z", "locationName": "City Vineyard",
            "attributes": {"primary_genre": "Rock"}}]
    it = items_from(evs, {"rooms": "City Winery NYC", "exclude_genres": r"^comedy$"}, "u")
    from musicmap.venuesite.tagging import is_tagged
    assert is_tagged(it.pop(1))                 # the comedy night is tagged, not dropped (FT3)
    assert len(it) == 1 and it[0]["start"] == "2027-01-14T20:00-05:00" and it[0]["date"] == "2027-01-14"
    assert it[0]["room"] == "Main Stage" and it[0]["status_text"] == "sold out" and it[0]["title"] == "Band X"
    assert it[0]["ticket_url"] == "https://tickets.citywinery.com/event/band-x-1"
    sing = {"_id": "d", "name": "Singer", "start": "2027-01-02T23:00:00.000Z", "locationName": "Main Stage, City Winery NYC",
            "attributes": {"primary_genre": "R&B-Soul"}, "seoSettings": {"tags": ["Comedy"]}}
    talk = {"_id": "e", "name": "Diaries", "start": "2027-01-02T23:00:00.000Z", "locationName": "The Loft at City Winery NYC",
            "attributes": {"primary_genre": "Rock", "secondary_genre": "Podcast"}}
    got = items_from([sing, talk], {"rooms": "City Winery NYC", "exclude_genres": r"^(?:comedy|podcast)$"}, "u")
    assert [x["title"] for x in got if not is_tagged(x)] == ["Singer"]


def test_dice_card_prices():
    from musicmap.venuesite.plat.dice_venue import card_prices
    h = ('<a href="https://dice.fm/event/6b0198c6f8420a0001e87649?lng=en-US" class="x">Reggaeton</a><span class="d">Sat</span>'
         '<span class="EventParts__EventPrice-sc-1 h">From free</span>'
         '<a href="https://dice.fm/event/6b1fc831a84b100001e76340?lng=en-US" class="x">Party</a><span class="EventParts__EventPrice-sc-1 h">Free</span>')
    assert card_prices(h) == {"6b0198c6f8420a0001e87649": "From free", "6b1fc831a84b100001e76340": "Free"}


def test_kyd_page_fields():
    from musicmap.venuesite.plat.kyd_org import page_fields
    b = ('"ticket_types":[{"id":"TT1","name":"VIP","sold_out":true,"display_price":"$42.90","hidden":false,"x":1},'
         '{"id":"TT2","name":"GA","sold_out":false,"display_price":"$23.40","hidden":false},'
         '{"id":"TT3","name":"Livestream","sold_out":false,"display_price":"$14.30","hidden":false}]').replace('"', '\\"')
    f = page_fields(b)
    assert f["price_min"] == 23.40 and f["price_max"] == 23.40 and "doors_text" not in f and "status_text" not in f
    so = page_fields('{"id":"TT1","name":"GA","sold_out":true,"display_price":"$20.00","hidden":false}')
    assert so["price_min"] == 20.0 and so["status_text"] == "sold out"


def test_kyd_shown_start():
    from musicmap.venuesite.plat.kyd_org import shown_start
    assert shown_start(r'display_start_at\":\"Fri, Jan 29 at 7:00PM\"', 2027) == ("2027-01-29", "7:00PM")


def test_roulette_page_fields():
    from musicmap.venuesite.plat.roulette_events import page_fields
    b = ('<div class="single-event-main"><div class="single-event-tickets"><span>$30 advance</span><span>$35 doors</span>'
         '<span>$25 STUDENT/SENIOR (w/ ID)</span><span>doors 7pm</span></div>'
         '<a class="single-purchase" href="https://ci.ovationtix.com/36368/production/1295147">Buy</a></div>')
    f = page_fields(b)
    assert (f["price_min"], f["price_max"], f["doors_text"]) == (30.0, 35.0, "7pm") and f["ticket_url"].endswith("1295147")
    g = page_fields('<div class="single-event-tickets"><span>Free w/ RSVP</span></div><p>Tickets are currently sold out.</p>'
                    '<a href="https://ci.ovationtix.com/36368/production/1293544">RSVP HERE</a>')
    assert g["free"] is True and g["status_text"] == "sold out" and g["ticket_url"].endswith("1293544")


def test_roulette_ranges_and_bare_doors():
    from musicmap.venuesite.plat.roulette_events import page_fields
    f = page_fields('<div class="single-event-tickets"><span>$55-65 advance</span><span>$65-75 doors</span><span>doors 7</span></div>')
    assert (f["price_min"], f["price_max"], f["doors_text"]) == (55.0, 75.0, "7pm")


def test_nationalsawdust_page():
    from musicmap.venuesite.plat.nationalsawdust import event_from_page
    b = ('<h1>Magos Herrera presents Jobim</h1><div class="details"><div class="event-details-copy">LIVE AT NATIONAL SAWDUST'
         ' // DOORS AT 6:30PM</div><div class="event-details-copy">January 11, 2027</div><div class="event-details-copy">7:30 pm'
         '</div><a href="https://ci.ovationtix.com/36490/production/1298363" class="link_default register">BUY</a>'
         '<div class="event-details-copy w-condition-invisible">This event has passed</div></div>')
    it = event_from_page(b, "u")
    assert it["date"] == "January 11, 2027" and it["time_text"] == "7:30 pm" and it["doors_text"] == "6:30PM"
    assert it["ticket_url"].endswith("1298363") and it["title"].startswith("Magos")


def test_pacha_objects():
    import json
    from musicmap.venuesite.plat.pacha_nyc import event_objects, item_of
    obj = {"event_id": "y0", "name": "SOSA", "slug": "sosa-02-01-2027", "start_date": "2027-01-02T22:00:00-05:00",
           "date": "Sat, 2 Jan 2027 | 22:00 - 04:00", "artists": [{"name": "SOSA"}], "age": 21, "iswaitlist": True,
           "iframe": "https://fourvenues.com/iframe/pacha-new-york/9XQ9",
           "prices": {"general_access": 100, "general_access_sold_out": False, "vip_experiences": 250, "vip_experiences_sold_out": False}}
    payload = '1:' + json.dumps([obj])
    html = '<script>self.__next_f.push([1,' + json.dumps(payload) + '])</script>'
    os_ = event_objects(html)
    assert len(os_) == 1
    it = item_of(os_[0], "u")
    assert it["date"] == "2027-01-02" and it["time_text"] == "22:00" and it["performers"] == ["SOSA"]
    assert it["status_text"] == "sold out" and it["age_text"] == "21+" and (it["price_min"], it["price_max"]) == (100, 250)
