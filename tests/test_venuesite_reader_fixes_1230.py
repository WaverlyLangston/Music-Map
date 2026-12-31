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
    assert timed_lineup(["12:20AM Drag Performance by Corma", "1AM Live Set by Cori Bratz", "1:30AM DJ Nu Dez"])[0] == []
    ics = ("BEGIN:VCALENDAR\nBEGIN:VEVENT\nDTSTART:20270110T043000Z\nUID:x\nSUMMARY:Late one\n"
           "DESCRIPTION:$10 advance / $15 day of show<br>12:20am A Band<br>1am B Band\nEND:VEVENT\nEND:VCALENDAR")
    from types import SimpleNamespace as NS
    it = AD.ical(NS(get=lambda u: NS(ok=True, body=ics, url=u, fetched_at=None)), {"urls": ["https://x/basic.ics"], "lineup_slots": True, "price_from_description": True})[0]
    assert it["doors"] == "2027-01-09T23:30:00" and it["start"] == "2027-01-10T00:20:00"
    assert it["price_text"] == "$10 advance / $15 day of show"
    assert split("v_351185187144", "Celebrating 30 Years of Elliott Smith's Either/Or") == []
    e = "v_eb0c184e86fe"
    assert [x[0] for x in split(e, "Talon (EP Release Party), Stupid Lucky, Mareko and the Slore")] == ["Talon", "Stupid Lucky", "Mareko and the Slore"]
    assert split(e, 'hellotones "El Hijo de PueblaYork" - Gio Sandz, Marvelito') == [] and split(e, "Marian Hill ACT TWO: THE TOUR, Terror Jr") == []
    assert [x[0] for x in split("v_f2e9032588bb", "Seth Trachy Quartet ft. Gabriel Guerrero | Jay Sawyer | Tim Norton")] == ["Seth Trachy Quartet", "Gabriel Guerrero", "Jay Sawyer", "Tim Norton"]
