import re
"""2026-12-30: running orders (Hart Bar), elsewhere.club page data, LunAtico lineups and two-show nights, title rules."""
import json
from pathlib import Path

import yaml

from musicmap.venuesite import adapters as AD
from musicmap.venuesite.bespoke import elsewhere as E
from musicmap.venuesite.extract import clean_name_with, title_split
from musicmap.venuesite.plat.slots import bill, timed_lineup
from musicmap.venuesite.plat.squarespace_events import comma_lineup, find_shows

CFG = Path(__file__).parent.parent / "config/venuesites"


def names(ps):
    return [p["name"] for p in ps]


def split(vid, title):
    spec = yaml.safe_load((CFG / f"{vid}.yaml").read_text())["title_performers"]
    return [(p["name"], "host" if p.get("host") else p["role"]) for p in title_split(clean_name_with(title, spec), spec)]


def test_running_orders():
    acts, first, doors = timed_lineup(["Celebrating 30 Years of Elliott Smith's Either/Or", "$10", "Doors at 7:30PM",
                                       "8:00pm - Seth Benjamin & the Philistines", "8:50pm - Bones Forever", "9:45pm - Lev Snowe", "10:45pm - Andrew Alarcon"])
    assert names(acts) == ["Seth Benjamin & the Philistines", "Bones Forever", "Lev Snowe", "Andrew Alarcon"] and (first, doors) == ("20:00", "19:30")
    acts, first, _ = timed_lineup(["7pm - doors", "7:15 - 7:45 - kid vivid", "8 - 8:30 - tonsil hockey", "8:45 - 9:15 - fire escape", "9:30 - 10 - better living"])
    assert names(acts) == ["kid vivid", "tonsil hockey", "fire escape", "better living"] and first == "19:15"
    acts, first, _ = timed_lineup(["$13", "Doors at 7:30PM", "8pm Dope Clara", "9 Sasha Paris Carter", "10 Sunflower Society", "11 Norah and Her Aura"])
    assert names(acts) == ["Dope Clara", "Sasha Paris Carter", "Sunflower Society", "Norah and Her Aura"]
    acts, _, _ = timed_lineup(["8PM- Matt Hannon @matthew.hannon2", "845PM- Ruthie", "930PM- Jamie Weil @jweil188", "8pm--Sift @ sift.band", "10pm Ritz (instagram.com/itsritzmusic)"])
    assert names(acts) == ["Matt Hannon", "Ruthie", "Jamie Weil", "Sift", "Ritz"]
    assert acts[0]["links"]["instagram"].endswith("/matthew.hannon2/") and acts[3]["links"]["instagram"].endswith("/sift.band/") and acts[4]["links"]["instagram"].endswith("/itsritzmusic/")
    acts, first, _ = timed_lineup(["10pm doors", "10pm-10:45 Daskreestof", "10:45-11:15 Grave", "11:15-12:00 Scam Likely", "12:45-1:15 4th DJ (will update asap.)", "1:15-2:00 Daskreestof"])
    assert names(acts) == ["Daskreestof", "Grave", "Scam Likely"] and first == "22:00"


def test_no_running_order_is_claimed_from_prose_or_prices():
    assert timed_lineup(["10 dollars", "$10 advance; $15 day of show", "10-3AM in the Upstairs cabin bar area", "Doors at 7PM", "10 presale / 15 at the door"])[0] == []
    assert timed_lineup(["7pm Only One Act"])[0] == []
    assert names(timed_lineup(["7pm- Nev", "8pm - Trinity Giselle", "9pm - Kitten princess", "10pm - pending"])[0]) == ["Nev", "Trinity Giselle", "Kitten princess"]


def test_title_names_lead():
    b = bill([{"name": "Max Rosen"}, {"name": "Hannah Goetz"}, {"name": "Ruby & Sasha"}], "TEALEAF PRESENTS: Ruby & Sasha / Hannah Goetz / Max Rosen")
    assert [(x["name"], x["role"]) for x in b] == [("Ruby & Sasha", "headliner"), ("Hannah Goetz", "support"), ("Max Rosen", "support")]
    assert {x["role"] for x in bill([{"name": "A"}, {"name": "Bones"}], "Dot Dash Presents")} == {"unknown"}


def test_calendar_time_becomes_doors(monkeypatch):
    ics = ("BEGIN:VCALENDAR\nBEGIN:VEVENT\nDTSTART:20270201T003000Z\nDTEND:20270201T050000Z\nUID:x\nSUMMARY:Nussy Andrews\n"
           "DESCRIPTION:Nussy Andrews<br>$10<br>Doors at 7:30PM<br>8PM- Matt Hannon @matthew.hannon2<br>10:15PM- Nussy Andrews\nEND:VEVENT\nEND:VCALENDAR")
    from types import SimpleNamespace as NS
    ctx = NS(get=lambda u: NS(ok=True, body=ics, url=u, fetched_at=None))
    it = AD.ical(ctx, {"urls": ["https://x/basic.ics"], "lineup_slots": True})[0]
    assert it["doors"] == "2027-01-31T19:30:00" and it["start"] == "2027-01-31T20:00:00"
    assert [(p["name"], p["role"]) for p in it["performers"]] == [("Nussy Andrews", "headliner"), ("Matt Hannon", "support")]
    assert "performers" not in AD.ical(ctx, {"urls": ["https://x/basic.ics"]})[0]        # other calendars are unchanged


def test_elsewhere_page_data():
    ev = {"id": 2000289873859, "status": "visible", "slug": "2000289873859", "provider": "eventbrite", "start_date": "2027-01-02T00:00:00+00:00",
          "name": "Parlour Magic, Ryal, Gold Casio", "age_restriction": "16+", "address": "599 Johnson Avenue, Brooklyn, NY 11237",
          "ticket_url": "https://www.eventbrite.com/e/parlour-magic-tickets-2000289873859", "sold_out": False, "type": "live",
          "artists": ["Parlour Magic", "Ryal", "Gold Casio"], "venues": ["Zone One"]}
    late = {**ev, "id": 2, "start_date": "2027-01-02T05:30:00+00:00", "sold_out": True, "artists": [{"name": "Soul Summit"}]}
    away = {**ev, "id": 3, "address": "99 Scott Ave, Brooklyn, NY 11237"}
    html = '<script id="__NEXT_DATA__" type="application/json">' + json.dumps({"props": {"pageProps": {"initialEventData": {"events": [ev, late, away], "hasNextPage": True}}}}) + "</script>"
    evs, more = E.page_events(html)
    a, b = E.items_from(evs, E.URL)
    assert more and a["date"] == "2027-01-01" and a["doors"].endswith("T19:00:00") and "start" not in a and a["room"] == "Zone One"
    assert names(a["performers"]) == ["Parlour Magic", "Ryal", "Gold Casio"] and a["status_text"] is None
    assert b["date"] == "2027-01-01" and b["doors"] == "2027-01-02T00:30:00" and b["status_text"] == "sold out" and names(b["performers"]) == ["Soul Summit"]


def test_lunatico_lineups_and_two_shows():
    assert names(comma_lineup(["TBD, saxophone", "Hermon Mehari, trumpet", "Billy Mohler, bass", "Nate Wood, drums"])) == ["Hermon Mehari", "Billy Mohler", "Nate Wood"]
    assert comma_lineup(["Lunatico warmly welcomes the band, trumpet and all", "Hermon Mehari, trumpet"]) == []
    assert find_shows(["***$20 COVER***", "***TWO SEPARATE PERFORMANCES***", "***8PM & 10PM***"])[0] == ["20:00", "22:00"]
    assert find_shows(["TWO SHOWS: 8PM & 11PM (7PM & 10PM doors)"])[0] == ["20:00", "23:00"]
    assert find_shows(["TWO SHOWS", "7PM & 10PM DOORS"])[0] == []


def test_title_rules():
    tp, bb, hb, sl, mt = "v_eb5504575e94", "v_5a9f408a5be4", "v_351185187144", "v_5def65d87e62", "v_633db87e6a46"
    n = lambda v, t: [x[0] for x in split(v, t)]  # noqa: E731
    assert n(tp, "Until The Day Breathes / Thank You, Agamemnon / Yoshi Douglas") == ["Until The Day Breathes", "Thank You, Agamemnon", "Yoshi Douglas"]
    assert n(tp, "No Idols (Record Release / Scarab / Cicada / War Boy") == ["No Idols", "Scarab", "Cicada", "War Boy"]
    assert n(tp, "carmenesperanza EP release with Truman Flyer / Pippy /") == ["carmenesperanza", "Truman Flyer", "Pippy"]
    assert n(tp, "Cat Crash: Arun + Cecil’s Birthday Show with Rat Sauce / Film & Gender / Don’t Go Outside!") == ["Rat Sauce", "Film & Gender", "Don’t Go Outside!"]
    assert n(bb, "Kevin Mason & the Spookfish") == ["Kevin Mason & the Spookfish"] and n(bb, "Grit & Honey Bluegrass Band") == ["Grit & Honey Bluegrass Band"]
    assert n(bb, "Riverdale Jazz Series w/Rale Micic") == ["Rale Micic"]
    assert split(bb, "Open Mic w/ Eric Sullivan 9pm") == [("Eric Sullivan", "host")]
    assert n(bb, "Irish Trad Session w/Lindsey Ceitinn & Michelle Bergin 3:30-6:30pm") == ["Lindsey Ceitinn", "Michelle Bergin"]
    assert not any(n(bb, t) for t in ("Cafe opens at 3pm", "Super Bowl Party", "Monday Movie Night", "Storytelling Night", "Craft Club w/Caity Banga", 'PMTC Presents: "Calling Out the Muse"'))
    assert n(hb, "Collective Scream Presents: Xavier Ayy + The Homies / Young and Doomed / I May Never Return") == ["Xavier Ayy + The Homies", "Young and Doomed", "I May Never Return"]
    assert n(hb, "Nev /Trinity Giselle / Kitten Princess + More!") == ["Nev", "Trinity Giselle", "Kitten Princess"]
    assert n(hb, "The Well Presents - Johnny Zarfati, Paul Babe, John Dorney, and Lucas Lusher") == ["Johnny Zarfati", "Paul Babe", "John Dorney", "Lucas Lusher"]
    assert n(hb, "Liam Guttman + More!") == ["Liam Guttman"] and n(hb, "Pink Alligator Disco!") == []
    assert n(sl, "Copper Cross + Friends") == ["Copper Cross"] and n(sl, "At Risk + The Realm of Possibility") == ["At Risk", "The Realm of Possibility"] and n(sl, "Breaking Sound Presents") == []
    assert n(mt, "Grand Gesture, Alex Pastel Hell, Flight Feathers") == ["Grand Gesture", "Alex Pastel Hell", "Flight Feathers"] and n(mt, "Mardi Gras Party") == []


def test_review_of_the_first_run():
    acts, _, _ = timed_lineup(["7:30 pm - Michael Rider", "8:30 pm - Urban Orangutan", "9:30 pm - The Road to Ruin", "10:30 pm - The Veligers", "11pm Already Late"])
    assert names(acts) == ["Michael Rider", "Urban Orangutan", "The Road to Ruin", "The Veligers", "Already Late"]
    acts, first, doors = timed_lineup(["$5 cover before 2:30 AM", "Doors at Midnight", "12:20AM Drag Performance by Corma", "1AM Live Set by Cori Bratz", "1:30AM DJ Nu Dez"])
    assert names(acts) == ["Cori Bratz", "DJ Nu Dez"] and (first, doors) == ("00:20", "00:00")
    ics = ("BEGIN:VCALENDAR\nBEGIN:VEVENT\nDTSTART:20270110T043000Z\nUID:x\nSUMMARY:Late one\n"
           "DESCRIPTION:$10 advance / $15 day of show<br>12:20am A Band<br>1am B Band\nEND:VEVENT\nEND:VCALENDAR")
    from types import SimpleNamespace as NS
    it = AD.ical(NS(get=lambda u: NS(ok=True, body=ics, url=u, fetched_at=None)), {"urls": ["https://x/basic.ics"], "lineup_slots": True, "price_from_description": True})[0]
    assert "doors" not in it and it["start"] == "2027-01-10T00:20:00"
    assert it["price_text"] == "$10 advance / $15 day of show"
    assert split("v_351185187144", "Celebrating 30 Years of Elliott Smith's Either/Or") == []
    e = "v_eb0c184e86fe"
    assert [x[0] for x in split(e, "Talon (EP Release Party), Stupid Lucky, Mareko and the Slore")] == ["Talon", "Stupid Lucky", "Mareko and the Slore"]
    assert [x[0] for x in split(e, 'hellotones "El Hijo de PueblaYork" - Gio Sandz, Marvelito')] == ["hellotones", "Gio Sandz", "Marvelito"]
    assert split(e, "Marian Hill ACT TWO: THE TOUR, Terror Jr") == []
    assert [x[0] for x in split("v_f2e9032588bb", "Seth Trachy Quartet ft. Gabriel Guerrero | Jay Sawyer | Tim Norton")] == ["Seth Trachy", "Gabriel Guerrero", "Jay Sawyer", "Tim Norton"]


def _ical(title, desc, start="20270108T003000Z"):
    from types import SimpleNamespace as NS
    ics = f"BEGIN:VCALENDAR\nBEGIN:VEVENT\nDTSTART:{start}\nUID:x\nSUMMARY:{title}\nDESCRIPTION:{desc}\nEND:VEVENT\nEND:VCALENDAR"
    return AD.ical(NS(get=lambda u: NS(ok=True, body=ics, url=u, fetched_at=None)), {"urls": ["https://x/basic.ics"], "lineup_slots": True, "price_from_description": True})[0]


def test_checker_findings_hart_bar():
    it = _ical("Big Rip", "$10<br>doors 730pm<br>Music by:<br>Big Rip @ bigripnyc<br>Billygoat @ billygoatsounds<br>Hit<br>Hortense Lite @ hortense_nyc")
    assert it["start"] is None and it["date"] == "2027-01-07" and it["doors"] == "2027-01-07T19:30:00"          # doors only: no start claimed
    assert names(it["performers"]) == ["Big Rip", "Billygoat", "Hit", "Hortense Lite"]
    it = _ical("Paint Horse tape release show", "$12<br>730pm DOORS<br>Paint Horse: @paint.horse<br>Druga Duga: @drugaduga<br>The Pixies 2: @braincologne")
    assert names(it["performers"]) == ["Paint Horse", "Druga Duga", "The Pixies 2"]
    it = _ical("Old Table", "Old Table<br>10 dollars<br>Old Table<br>Hoca<br>Christ Devil<br>No Flowerama")
    assert names(it["performers"]) == ["Old Table", "Hoca", "Christ Devil", "No Flowerama"] and it["price_text"] == "$10"
    it = _ical("We're All Weird Here", "$13<br>Doors at 7:30PM<br>8pm Dope Clara<br>9 Sasha Paris Carter", "20270126T233000Z")
    assert it["doors"] == "2027-01-26T19:30:00" and it["start"] == "2027-01-26T20:00:00"                        # the text beats the calendar's 6:30
    it = _ical("Jayla", "10 presale / 15 at the door<br>6pm doors<br>Sounds by:<br>Jayla<br>Cece Keating<br>& MORE TBA!<br>https://www.eventbrite.com/e/jayla-tickets-2007756542867", "20270103T230000Z")
    assert it["price_text"] == "$10 presale / $15 at the door" and it["ticket_platform"] == "eventbrite" and names(it["performers"]) == ["Jayla", "Cece Keating"]
    assert _ical("Next To You", "10-3AM in the Upstairs cabin bar area", "20270117T033000Z")["start"] == "2027-01-16T22:00:00"
    assert _ical("Farewell", "Suggested donation $10<br>7pm DOORS<br>7:30 pm - A Band<br>8:30 pm - B Band", "20270111T000000Z")["price_text"] == "Suggested donation $10"
    assert "performers" not in _ical("Warm Leatherette", "My Darx, its the roll call for Warm Leatherette! No requests until you brought us a shot.")


def test_checker_findings_lunatico():
    got = comma_lineup(["Xiomara Laugart-Vocals", "Axel Tosca -Musical Director & Pianist", "Felipe Fournier-Drums", "Panagiotis Andreou -Bass"])
    assert {"Xiomara Laugart", "Felipe Fournier", "Panagiotis Andreou"} <= set(names(got))
    assert names(comma_lineup(["“Moist” Paula Henderson ~ Baritone Sax", "Brian Richburg Jr. ~ Drums", "Steven Bernstein - slide trumpet"])) == ["“Moist” Paula Henderson", "Brian Richburg Jr.", "Steven Bernstein"]
    assert find_shows(["NEW YEAR'S EVE", "8PM SHOW (7PM DOORS)", "11PM SHOW (10PM DOORS)"])[0] == ["20:00", "23:00"]


def test_checker_findings_elsewhere():
    e = "v_eb0c184e86fe"
    n = lambda t: [x[0] for x in split(e, t)]  # noqa: E731
    assert n("4 Year Anniversary BIAS: CAM GIRL, KA WAI, NARI, OOMFCON") == ["CAM GIRL", "KA WAI", "NARI", "OOMFCON"]
    assert n("Elsewhere New Year's Eve: San Pacho, Ben Miller, MARTA, Soraya + more") == ["San Pacho", "Ben Miller", "MARTA", "Soraya"]
    assert n("Armana Khan & Friends w/ Amarji King, SRI, 444 + Spiral Sisters") == ["Armana Khan", "Amarji King", "SRI", "444", "Spiral Sisters"]
    assert n("Conrad Taylor, Flash Gea, BKG: SANGARANG, DIANTORO, JAXX B2B MILES GREY") == ["Conrad Taylor", "Flash Gea", "SANGARANG", "DIANTORO", "JAXX B2B MILES GREY"]
    assert n("Club Paraíso: Rave Del Mundo") == []


def test_all_ages_in_a_bio_is_not_an_age_policy():
    from musicmap.venuesite.extract import build
    kw = dict(venue_id="v", run_id="r", fetched_at="", tier=2, adapter="a", adapter_version=1, config_version=1, url_role="venue_calendar")
    it = {"title": "Quartet", "start": "2027-01-25T21:00:00", "source_url": "u"}
    assert not build([{**it, "description": "They teach students of all ages."}], **kw)[0][0]["age_restriction"]
    assert build([{**it, "description": "All ages welcome."}], **kw)[0][0]["age_restriction"]


def test_second_review():
    it = _ical("Nev /Trinity Giselle / Kitten Princess + More!", "10 presale 15 at door<br>6:00pm doors<br>7pm- Nev<br>8pm - Trinity Giselle", "20270117T230000Z")
    assert it["doors"] == "2027-01-17T18:00:00" and it["start"] == "2027-01-17T19:00:00"
    it = _ical("Warm Leatherette", "NO COVER<br>Sounds by:<br>🦇Ivy Oh<br>🦇Supes Base")
    assert names(it["performers"]) == ["Ivy Oh", "Supes Base"]
    from musicmap.venuesite.extract import build
    spec = yaml.safe_load((CFG / "v_351185187144.yaml").read_text())["title_performers"]
    it = _ical("Resonance NYD: Oscil / Uttaraa / Alter", "Join us<br>Sounds by:<br>Uttaraa<br>Alter", "20270102T030000Z")
    o = build([it], venue_id="v", run_id="r", fetched_at="", tier=2, adapter="ical", adapter_version=2, config_version=1, url_role="venue_calendar", title_performers=spec)[0][0]
    ps = o["performers"] if isinstance(o["performers"], list) else json.loads(o["performers"])
    assert names(ps) == ["Oscil", "Uttaraa", "Alter"]
    assert E.price_of([{"fees": 587, "total": 2087, "face_value": 1500}]) == "$20.87" and E.price_of([{"total": 2000}, {"total": 3044}]) == "$20-$30.44" and E.price_of([]) is None


def test_third_review():
    assert names(_ical("Ethical Drift", "Ethical Drift spinning 10-3AM in the upstairs cabin bar area!!", "20270228T030000Z")["performers"]) == ["Ethical Drift"]
    got = comma_lineup(["Binky Griptite ~ guitar, voice", "”Moist” Paula Henderson ~ baritone sax", "Jeremy Kay ~ bass"])
    assert names(got)[1] == "”Moist” Paula Henderson"
    got = comma_lineup(["John Ellis ~ Reeds", "Chris Morrissey ~ Bass", "Dan Rieser ~ Drums", "& feat. The Gentle Reminders: Vanisha Gould | Sami Stevens"])
    assert names(got)[-2:] == ["Vanisha Gould", "Sami Stevens"]
    from musicmap.venuesite.plat.squarespace_events import expand
    ev = {"title": "New Year's Eve w/Saha Gnawa", "url": "https://x/y", "dates": ["2026-12-31"], "times": ["8:30pm", "11:59pm"], "body_html":
          "<p>***Tickets for our New Year’s Eve shows are SOLD OUT***<br>8PM SHOW * TICKET HOLDER INFO *<br>7PM DOORS * $35 FOOD &amp; DRINK MINIMUM<br>"
          "11PM SHOW * TICKET HOLDER INFO *<br>10PM DOORS * $35 FOOD &amp; DRINK MINIMUM</p>"}
    a, b = expand(ev, {"sets_words": True, "sets_from": ["body"]}, None)
    assert (a["start"][11:16], a["doors"][11:16], b["start"][11:16], b["doors"][11:16], a["status_text"]) == ("20:00", "19:00", "23:00", "22:00", "sold out")
    c = expand(ev, {"sets_from": ["body"]}, None)
    assert len(c) == 1 and not c[0]["status_text"]                     # venues without the option are unchanged


def test_midnight_doors_reach_the_row():
    from musicmap.venuesite.extract import times_in
    it = _ical("Nü Girl Order", "$5 cover before 2:30 AM<br>Doors at Midnight<br>12:20AM Drag Performance by Corma<br>1AM Live Set by Cori Bratz<br>1:30AM DJ Nü Dez", "20270110T043000Z")
    assert times_in(it["doors_text"])[0] == "00:00" and it["start"][11:16] == "00:20"


def test_venuepilot_acts_in_the_text():
    from musicmap.venuesite.plat.venuepilot import items_from, lineup_in_text
    nye = "<p>We’re starting 2027 with a bang</p><p>LINEUP</p><p>BAYLI (LIVE)</p><p>SEVYN 0000</p><p>CLUB ECOLOGY (DJ SET)</p><p>12/31/2026</p><p>Market Hotel</p>"
    assert names(lineup_in_text(nye, [], "Market Hotel")) == ["BAYLI", "SEVYN 0000", "CLUB ECOLOGY"]
    party = "<p>Playing Britney Spears, Rihanna and more! sounds by DJ N0ST4LG1A</p><p>Friday January 1st</p>"
    assert names(lineup_in_text(party, [])) == ["DJ N0ST4LG1A"]
    arts = [{"name": "dupontpavilion"}, {"name": "The Dallas Cowboys"}, {"name": "Josephine's Next Million Miles"}]
    txt = "<p>DupontPavillion</p><p>The Dallas Cowboys</p><p>The Speeches</p><p>Josephine's Next Million Miles</p>"
    assert names(lineup_in_text(txt, arts)) == ["dupontpavilion", "The Dallas Cowboys", "The Speeches", "Josephine's Next Million Miles"]
    prose = "<p>BMB Live x Trans-Pecos Present</p><p>Lightris w/ Sero</p><p>7pm</p>"
    assert names(lineup_in_text(prose, [{"name": "Lightris"}, {"name": "Sero"}])) == ["Lightris", "Sero"]
    ev = [{"id": 1, "name": "X", "date": "2027-01-01", "startTime": "23:00:00", "doorTime": "23:00:00"}]
    assert items_from(ev, {}, "u")[0]["doors"] is None and items_from(ev, {"doors_equal": True}, "u")[0]["doors"] == "2027-01-01T23:00:00"


def test_an_beal_bocht_and_soho_titles():
    import yaml
    from musicmap.venuesite.extract import title_split
    ab = yaml.safe_load(open("config/venuesites/v_5a9f408a5be4.yaml"))["title_performers"]
    assert names(title_split("Johnny Seven's NYE Extravaganza!", ab)) == ["Johnny Seven"]
    assert names(title_split("Fandango w/Greg Insero", ab)) == ["Greg Insero"]
    assert re.sub(ab["strip"], "", "Cafe opens at 3pm") == "Cafe opens at 3pm" and re.sub(ab["strip"], "", "Open Mic w/ Eric Sullivan 9pm") == "Open Mic w/ Eric Sullivan"
    so = yaml.safe_load(open("config/venuesites/v_5def65d87e62.yaml"))["title_performers"]
    assert names(title_split("Wacko & Friends", so)) == ["Wacko"]


def test_soho_live_act_introduced_in_the_text():
    from musicmap.venuesite.plat.venuepilot import items_from
    ev = [{"id": 1, "name": "Corleones House", "date": "2027-01-22", "startTime": "19:30:00", "description": "<p>Lavelle is a rock/r&amp;b artist. Leading the way</p>",
           "announceArtists": [{"name": "Tyler Miller"}, {"name": "Lolly"}]}]
    assert names(items_from(ev, {"lineup_bio": True}, "u")[0]["performers"]) == ["Tyler Miller", "Lolly", "Lavelle"]
    assert len(items_from(ev, {}, "u")[0]["performers"]) == 2


def test_time_machine_appetizer_is_a_band():        # Waverly, 2026-12-31
    import yaml
    from musicmap.venuesite.extract import title_split
    c = yaml.safe_load(open("config/venuesites/v_5a9f408a5be4.yaml"))
    assert names(title_split("Time Machine Appetizer", c["title_performers"])) == ["Time Machine Appetizer"]
    assert not re.search(c["sources"][0]["exclude_title_all"], "Time Machine Appetizer", re.I)
