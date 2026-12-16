"""Venue-site collectors for WordPress / custom sites (Blue Note, Vanguard, Django, Smoke, JALC, Pocket, Mercury)."""
import json
from datetime import date
from pathlib import Path

from musicmap.venuesite.extract import build

FX = Path(__file__).parent / "fixtures/venuesites"


def _b(items, vid="v_x", rooms=None):
    return build(items, venue_id=vid, run_id="t", fetched_at="x", tier=4, adapter="t", adapter_version=1,
                 config_version=1, url_role="venue_calendar", rooms=rooms)[0]


class P:
    def __init__(self, url, body):
        self.url, self.body, self.ok, self.fetched_at = url, body, body is not None, "2026-12-07T21:00:00+00:00"


class FakeCtx:
    def __init__(self, pages):
        self.pages, self.stats = pages, {"errors": []}

    def get(self, url, params=None, **kw):
        return P(url, self.pages.get(url))

    def get_json(self, url, params=None, **kw):
        b = self.pages.get(url)
        return (json.loads(b) if b else None), P(url, b)


def _names(o):
    return [p["name"] for p in json.loads(o["performers"])] if o["performers"] else []


def test_bluenote_calendar_and_event():
    from musicmap.venuesite.bespoke import bluenote as B
    cal = B.parse_calendar((FX / "bluenote_calendar.html").read_text(), 2026, 12)
    assert [(c["date"], c["times"]) for c in cal] == [(date(2026, 12, 12), ["11:30", "13:30"]),
                                                      (date(2026, 12, 12), ["19:00", "21:30"])]
    url = cal[1]["url"]
    ev = B.parse_event((FX / "bluenote_event.html").read_text(), url, date(2026, 12, 12))
    items = B.items_for(cal, {url: ev}, "https://www.bluenotejazz.com/nyc/shows/", {})
    o = _b(items, "v_64cc5ea0aaab")
    assert len(o) == 4
    botti = [x for x in o if x["title"] == "Chris Botti"]
    assert [(x["start_local"], x["doors_local"]) for x in botti] == [("19:00", "17:00"), ("21:30", "21:00")]
    assert botti[1]["ticket_url"].endswith("14237584?pl=bluenoteny") and botti[1]["source_event_id"] == "14237584"
    # Dec 12: Norris (Dec 10-27) plays, Stephenson (Dec 28-Jan 3) and Poland (Dec 19) don't, Varela (Dec 10-18) does
    assert _names(botti[0]) == ["Chris Botti", "Lee Pearson", "Phil Norris", "Fernando Varela"]
    assert json.loads(botti[0]["performers"])[0]["role"] == "headliner"
    assert botti[0]["price_min"] is None and "Minimum" in json.loads(botti[0]["extras"])["minimum"]
    cb = [x for x in o if x["title"] != "Chris Botti"]
    assert [x["start_local"] for x in cb] == ["11:30", "13:30"] and cb[0]["performers"] is None
    assert cb[0]["ticket_url"] is None


def test_vanguard_runs_mondays_and_nye():
    from musicmap.venuesite.bespoke import vanguard as V
    its = V.parse((FX / "vanguard.html").read_text(), "https://villagevanguard.com/", date(2026, 12, 7))
    o = _b(its, "v_e19d59485aaa")
    by = {}
    for x in o:
        by.setdefault(x["date"], []).append(x)
    assert [x["title"] for x in by["2026-12-07"]] == ["VANGUARD JAZZ ORCHESTRA"]
    assert all(d in by for d in ["2026-12-14", "2026-12-21", "2026-12-28"])
    assert all(by[f"2026-12-{d:02d}"][0]["title"].startswith("CHRISTIAN") for d in range(8, 14))
    assert by["2026-12-08"][0]["start_local"] is None and by["2026-12-08"][0]["price_min"] is None
    assert _names(by["2026-12-08"][0]) == ["Christian McBride", "Steve Wilson"]
    assert [(x["title"][:8], x["start_local"]) for x in by["2026-12-31"]] == [("New Year", "21:00"), ("New Year", "23:00")]
    assert [x["title"] for x in by["2026-12-30"]] == ["CHRIS POTTER QUARTET"]
    assert _names(by["2026-12-07"][0]) == ["Ted Nash", "Billy Drewes"]
    assert "2026-12-06" not in by and len(o) == 4 + 6 + 2 + 2   # Mondays, McBride, Potter 29-30, NYE x2


def test_django_sets_and_lineup():
    from musicmap.venuesite.bespoke import django as D
    cards = D.parse_list((FX / "django_list.html").read_text(), "https://www.thedjangonyc.com/events/")
    assert [c["title"] for c in cards] == ["The New York Flamenco All-Stars", "Freddy DeBoe Band"]
    assert cards[0]["times"] == ["20:45", "22:15", "23:30"]
    lu = D.parse_lineup((FX / "django_event.html").read_text())
    assert [(p["name"], p["instrument"]) for p in lu] == [("Brandon Goldberg", "piano"), ("David Wong", "Bass"),
                                                          ("Aaron Kimmel", "drums")]
    o = _b(D.items_for(cards, {cards[1]["event_url"]: lu}, "u", None), "v_de0cae92a0f8")
    assert len(o) == 5
    fd = [x for x in o if x["title"] == "Freddy DeBoe Band"]
    assert [(x["date"], x["start_local"]) for x in fd] == [("2026-12-11", "23:00"), ("2026-12-11", "00:15")]
    assert fd[0]["ticket_url"] is None and "resy.com" in fd[0]["extras"] and fd[0]["price_min"] is None   # v1.1


def test_turntable_smoke():
    from musicmap.venuesite.plat import turntable as T
    base = "https://tickets.smokejazz.com"
    j = json.loads((FX / "turntable_smoke.json").read_text())
    o = _b(T.items_from(j["results"], base, base + "/api/performance/", None), "v_92be1e4af299")
    assert [(x["date"], x["start_local"]) for x in o] == [("2026-12-24", "20:00"), ("2026-12-24", "22:00")]
    assert o[0]["price_min"] == 25 and o[0]["price_max"] == 75 and o[0]["ticket_url"] == base + "/shows/13840/2026-12-24"
    assert _names(o[0]) == ["Steve Turre", "Vincent Herring", "Willie Jones III"]
    assert json.loads(o[0]["performers"])[0]["role"] == "headliner"
    assert o[1]["status"] == "sold_out" and o[0]["status"] == "scheduled"


def test_jalc_rooms_and_lineup():
    from musicmap.venuesite.bespoke import jalc as J
    cells = J.parse_calendar((FX / "jalc_calendar.html").read_text())
    perfs, title, _ = J.parse_lineup((FX / "jalc_ticketing.html").read_text())
    assert [(p["name"], p["instrument"]) for p in perfs] == [
        ("Ulysses Owens, Jr.", "music director drums"), ("Nathaniel Williford", "trumpet"),
        ("Michael Dease", "trombone"), ("Jason Hainsworth", "reeds"),
        ("Ted Nash", "music director, alto saxophone")]
    rooms = {"Dizzy's": "v_1998562feca1", "Main Stage Performances": "v_f58690b5041b"}
    o = _b(J.items_for(cells, {"21922": (perfs, title, None)}, "u", None), "v_f58690b5041b", rooms)
    assert [(x["venue_id"], x["date"], x["start_local"], x["end_local"]) for x in o] == [
        ("v_1998562feca1", "2026-12-12", "20:00", "21:10"), ("v_1998562feca1", "2026-12-12", "23:30", None),
        ("v_f58690b5041b", "2026-12-15", "19:00", None)]
    assert o[0]["ticket_url"] == "https://ticketing.jazz.org/21922/21929" and o[0]["source_event_id"] == "21929"
    assert json.loads(o[0]["performers"])[0]["role"] == "headliner" and o[1]["performers"] is None
    assert o[2]["title"].startswith("Big Band Holidays The Jazz") and o[0]["price_min"] is None


def test_pocket_prices_from_ticket_block():
    from musicmap.venuesite.bespoke import pocket as K
    cal = K.parse_calendar((FX / "pocket_calendar.html").read_text())
    url = "https://thepocketnyc.com/event/jane-monheit-christmas/"
    assert [(c["date"], c["time"], c["url"]) for c in cal] == [(date(2026, 12, 19), "19:00", url),
                                                               (date(2026, 12, 19), "21:00", url)]
    ev = K.parse_event((FX / "pocket_event.html").read_text())
    o = _b(K.items_for(cal, {url: ev}, "https://thepocketnyc.com/calendar/", None), "v_16dd8b8496f9")
    assert (o[0]["price_min"], o[0]["price_max"], o[0]["status"]) == (35, 60, "scheduled")
    assert o[1]["status"] == "sold_out" and o[0]["performers"] is None and o[0]["ticket_url"] == url


def test_tw_list_mercury():
    from musicmap.venuesite.plat import tw_list as W
    base = "https://mercuryeastpresents.com/mercurylounge"
    ev = "https://mercuryeastpresents.com/tm-event/chriswithawhy/"
    ctx = FakeCtx({base + "/": (FX / "twlist_mercury.html").read_text(), ev: (FX / "twlist_mercury_event.html").read_text()})
    its = W.collect(ctx, {"list_url": base, "keep_rooms": ["Mercury Lounge"], "max_pages": 2})
    o = _b(its, "v_71616b486c4f")
    assert len(o) == 1
    x = o[0]
    assert (x["date"], x["start_local"], x["doors_local"]) == ("2026-12-07", None, "18:00")
    assert (x["price_min"], x["price_max"], x["price_advance"], x["age_restriction"]) == (15, 20, 15, "18+")
    assert _names(x) == ["Chriswithawhy", "Kristen Ingrid"] and x["ticket_url"].endswith("00006562F232EF70")
    assert x["source_event_id"] == "00006562F232EF70" and x["room"] == "Mercury Lounge"


def test_pocket_embeds_to_headliner():
    from musicmap.venuesite.bespoke.pocket import parse_event, _with_embeds
    h = ('<main><div class="tpnyc-event-musician"><div class="tpnyc-event-musician__name">Emily King –</div>'
         '<div class="tpnyc-event-musician__credit">Guitar/Vocals</div><div class="tpnyc-event-musician__icons">'
         '<a href="https://www.instagram.com/emilykingmusic/?hl=en"></a></div></div>'
         '<div class="wp-block-thepocketnyc-event-embeds"><iframe src="https://open.spotify.com/embed/artist/'
         '6jlWj6y00bMQt8XoKuCjyZ?utm_source=oembed"></iframe></div></main>')
    e = parse_event(h)
    p = _with_embeds([{**m, "role": "headliner"} for m in e["musicians"]], e["embeds"])
    assert p[0]["links"] == {"instagram": "https://www.instagram.com/emilykingmusic/?hl=en",
                             "spotify": "https://open.spotify.com/artist/6jlWj6y00bMQt8XoKuCjyZ"}


def test_month_calls_cover_the_window(monkeypatch):
    """JALC and The Pocket show one month; the collectors ask each site's month call for the others."""
    import json as _j
    from types import SimpleNamespace as NS
    from musicmap import window
    from musicmap.venuesite.bespoke import jalc as J, pocket as K
    monkeypatch.setattr(window, "months", lambda: [(2026, 12), (2027, 1)])
    asked = []
    html = (FX / "pocket_calendar.html").read_text()

    class F:
        def post_json(self, url, payload, **kw):
            asked.append((url, payload["date"]))
            return NS(ok=True, status=200, body=_j.dumps({"html": html.replace("2026-12", "2027-01")}), from_cache=False,
                      blocked_by_robots=False, robots_disallowed=False, url=url, fetched_at="")
    stats = {"seconds": 0, "cache_hits": 0, "requests": 0, "bytes": 0, "robots_blocked": 0, "statuses": {}, "errors": []}
    ctx = NS(f=F(), stats=stats, pages={}, _note=lambda *a, **k: None, log=[], disallowed=[])
    top = '<a class="simple-events-top-bar__today-button" data-js="x" data-date="2026-12-01"></a>'
    got = K.months(ctx, NS(url="https://thepocketnyc.com/calendar/", body=top + html))
    assert asked == [("https://thepocketnyc.com/wp-json/simple-events/calendar", "2027-01-01")]
    assert {c["date"].month for c in got} == {12, 1}
    page = ('<div class="sugar-calendar-block" data-attributes="{&quot;calendars&quot;:[35]}" data-ogday="1" data-ogmonth="12" '
            'data-ogyear="2026"><form><input name="sc_calendars_filter" value="35"/></form></div>'
            '<script>var sugar_calendar_obj = {"ajax_url":"https://x/a.php","nonce":"n"};</script>')
    url, form = J.month_request(page, 2027, 1)
    assert url == "https://x/a.php" and form["calendar_block[month]"] == 1 and form["calendar_block[calendarsFilter][]"] == ["35"]
