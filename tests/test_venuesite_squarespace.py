"""Squarespace-family venue sites: platform module squarespace_events + Five Spot bespoke parser (fixtures trimmed)."""
import json
from pathlib import Path

from musicmap.venuesite.extract import build
from musicmap.venuesite.plat import squarespace_events as S
from musicmap.venuesite.bespoke.fivespot import parse_page as fivespot

FX = Path(__file__).parent / "fixtures/venuesites"


def _b(items, vid):
    return build(items, venue_id=vid, run_id="t", fetched_at="x", tier=2, adapter="squarespace_events",
                 adapter_version=1, config_version=1, url_role="venue_calendar")[0]


def _names(o):
    return [p["name"] for p in json.loads(o["performers"])] if o["performers"] else []


def test_jazzgallery_multiday_sets_and_tickets():
    evs = S.parse_list((FX / "sqs_jazzgallery_list.html").read_text(), "https://jazzgallery.org/calendar")
    assert [e["dates"] for e in evs][:3] == [["2026-12-09", "2026-12-10"], ["2026-12-23"], ["2026-12-03"]]
    d = S.parse_event_page((FX / "sqs_jazzgallery_event.html").read_text(),
                           "https://jazzgallery.org/calendar/hannah-marks-dec-9-10-2026")
    evs[0]["body_html"] = d["body_html"]
    cfg = {"sets_from": ["excerpt", "body"], "lineup_from": ["excerpt", "body"], "price_from": ["excerpt", "body"]}
    o = _b(S.expand(evs[0], cfg, "x"), "v_f6c17b25d381")
    assert [(x["date"], x["start_local"]) for x in o] == [("2026-12-09", "19:00"), ("2026-12-09", "21:00"),
                                                           ("2026-12-10", "19:00"), ("2026-12-10", "21:00")]
    assert [x["ticket_url"][-8:] for x in o] == ["11880955", "11880956", "11880957", "11880958"]
    assert all(x["ticket_platform"] == "ovationtix" and x["price_min"] is None and x["free"] is None for x in o)
    assert _names(o[0]) == ["Hannah Marks", "Matt Mitchell", "Gregg Belisle-Chi", "Tom Rainey"]
    assert o[0]["title"] == "TJG Residency Commission '26 presents Hannah Marks"
    t = _b(S.expand(evs[1], cfg, "x"), "v_f6c17b25d381")
    assert len(t) == 2 and t[0]["ticket_url"] is None
    assert _names(t[0]) == ["Theo Bleckmann", "Mim Crellin", "Sabeth Perez", "Imani Rousselle", "Rosie Bullen",
                            "Becca Stevens", "Matthew Sheens", "Morten Duun", "Devon Gates", "Nathan Ellman-Bell"]
    r = _b(S.expand(evs[2], cfg, "x"), "v_f6c17b25d381")
    assert _names(r[0]) == ["Bruce Williams", "Mark Gross", "Anibal Martinez", "Wayne Tucker", "Tom Guarna",
                            "Will Hill", "Danton Boller", "Willie Jones"]


def test_lunatico_summary_and_jsonld_event_page():
    s = S.parse_summary((FX / "sqs_lunatico_summary.html").read_text(), "https://www.barlunatico.com/music")
    assert [x["date_text"] for x in s] == ["December 7, 2026", "December 14, 2026", "January 4, 2027"]
    d = S.parse_event_page((FX / "sqs_lunatico_event.html").read_text(), "https://www.barlunatico.com/calendar/x")
    ev = {"title": d["title"], "url": d["url"], "dates": d["dates"], "times": d["times"], "body_html": d["body_html"],
          "source_url": "https://www.barlunatico.com/music"}
    o = _b(S.expand(ev, {"sets_from": ["body"], "lineup_from": ["body"], "price_from": ["body"]}, "x"), "v_f2e9032588bb")
    assert [(x["date"], x["start_local"]) for x in o] == [("2026-12-14", "21:00"), ("2026-12-14", "22:15")]
    assert o[0]["price_min"] == 10 and o[0]["free"] is None and "SUGGESTED DONATION" in o[0]["price_raw"]
    assert _names(o[0]) == ["Ara Dinkjian", "Ismail Lumanovski", "Tamer Pinarbasi"] and o[0]["ticket_url"] is None


def test_terrablues_featuring_lineup():
    evs = S.parse_list((FX / "sqs_terrablues_list.html").read_text(), "https://www.terrablues.com/events")
    o = _b([i for e in evs for i in S.expand(e, {"lineup_from": ["excerpt"], "price_from": ["excerpt"]}, "x")],
           "v_27ba10192c2a")
    assert [(x["date"], x["start_local"], x["end_local"]) for x in o] == [
        ("2026-12-07", "19:00", "21:30"), ("2026-12-07", "22:00", "23:55"), ("2026-12-24", "22:00", "23:55")]
    assert _names(o[0]) == [] and o[0]["title"] == "David “Doc” French Acoustic"
    assert _names(o[1]) == ["Jr Mack", "SaRon Crenshaw", "Steve Kirsty", "Barry Harrison"]
    assert _names(o[2]) == ["Kelton Cooper", "Adjua Ajamu"]
    assert all(x["price_min"] is None and x["ticket_url"] is None for x in o)


def test_barbayeux_title_sets_and_no_cover():
    evs = S.parse_list((FX / "sqs_barbayeux_list.html").read_text(), "https://www.barbayeux.com/jazz")
    cfg = {"sets_from": ["title"], "price_from": ["excerpt"], "price_default": "No cover"}
    o = _b([i for e in evs for i in S.expand(e, cfg, "x")], "v_1205f1b20c0b")
    assert [(x["date"], x["start_local"]) for x in o] == [("2026-12-08", "20:00"), ("2026-12-11", "20:00"),
                                                           ("2026-12-11", "21:30"), ("2026-12-05", "18:00")]
    assert all(x["free"] is True and x["price_min"] == 0 for x in o)
    assert o[1]["price_raw"].startswith("No cover. One Drink minimum") and o[0]["price_raw"] == "No cover"
    assert all(x["performers"] is None for x in o)


def test_lineup_line_forms():
    L = S.parse_lineup
    assert [p["name"] for p in L(["Jordan McLean: trumpet, percussion, synthesisers",
                                  'Dave "Smoota" Smith: trombone, synthesisers'])] == ["Jordan McLean",
                                                                                       'Dave "Smoota" Smith']
    assert [p["name"] for p in L(["Ara Dinkjian ~ Oud", "“Mesmerizing.” - Village Voice"])] == ["Ara Dinkjian"]
    assert S.html_lines("<p>A B <em>-bass</em>﻿<br>﻿C D <em>-piano</em></p>") == ["A B -bass", "C D -piano"]


def test_fivespot_blocks():
    its = fivespot((FX / "fivespot_upcoming.html").read_text(), "https://www.fivespotjazz.com/upcomingshows",
                   "2026-12-07T21:00:00+00:00")
    o = _b(its, "v_08435fd0cd15")
    assert [x["date"] for x in o] == ["2026-12-07", "2026-12-14", "2026-12-21", "2026-12-28", "2026-12-09",
                                      "2026-12-11", "2026-12-31"]
    mon, ben, dh, nye = o[0], o[4], o[5], o[6]
    assert (mon["start_local"], mon["end_local"], mon["doors_local"], mon["free"]) == ("19:00", "22:00", "17:30", True)
    assert _names(mon) == ["Jihee Heo"] and mon["ticket_url"] is None
    assert _names(ben) == ["Ben Barnett", "Ray Gallon", "Clovis Nicholas", "Chris Latona"]
    assert ben["title"] == "BEN BARNETT QUARTET" and ben["price_min"] is None and ben["start_local"] == "20:00"
    assert dh["status"] == "sold_out" and dh["start_local"] == "19:00"
    assert _names(dh) == ["Tatiana Eva-Marie", "the Blue LLama Jazz Club House Band"]    # per-venue title pattern
    assert nye["ticket_url"].startswith("https://www.eventbrite.com/e/") and nye["price_min"] == 45
    assert _names(nye) == ["Diana “Gitesha” Hernandez", "Lucy Galliher", "Mark Everett Nelms", "Cam Yen",
                           "Kai Mandelbaum"]


def test_fivespot_links_group_subtitle():
    html = """<main>
    <div class="sqs-block sqs-block-html"><p><strong>DEC 08 (TUE.) [MOMENTUM]</strong></p>
    <p>Joy Hanson - Vocals</p><p>Kobi Abcede - Drums</p>
    <p>🔗<a href="https://www.momentum-collective.com/">MOMENTUM WEBSITE</a></p>
    <p>8PM-10PM (Doors Open: 5:30PM)</p></div>
    <div class="sqs-block sqs-block-button"><a href="https://resy.com/cities/new-york-ny/venues/five-spot-jazz?date=2026-12-08&seats=2">RESV.</a></div>
    <div class="sqs-block sqs-block-html"><p><strong>DEC 10 (THUR.) [JIM SNIDERO QUARTET]</strong></p>
    <p>RECORD RELEASE "HOUSE OF TRANE"</p>
    <p>Jim Snidero - Alto Saxophone 🔗<a href="https://jimsnidero.com/">W</a><a href="https://jimsnidero.com/">eb</a>
    🔗<a href="https://www.instagram.com/jimsnidero/?hl=en">I</a><a href="https://www.instagram.com/jimsnidero/?hl=en">G</a></p>
    <p>Stefan Karlsson - Piano 🔗<a href="https://stefankarlssonjazz.com/">Web</a></p>
    <p>8PM-10PM (Doors Open: 5:30PM)</p></div>
    <div class="sqs-block sqs-block-html"><p><strong>DEC 11 (FRI.) [Double Header: Tatiana Eva-Marie, and the Blue LLama Jazz Club House Band]</strong></p></div>
    <div class="sqs-block sqs-block-html"><p>🔗<a href="https://bluellamaclub.com/">Blue LLama Website</a></p><p>7PM–11PM</p></div>
    </main>"""
    its = fivespot(html, "https://www.fivespotjazz.com/upcomingshows", "2026-12-07T21:00:00+00:00")
    mo, js, dh = its
    assert mo["event_name"] == "MOMENTUM"
    assert [(p["name"], p["role"], p.get("group")) for p in mo["performers"]] == [
        ("MOMENTUM", "headliner", True), ("Joy Hanson", "band", None), ("Kobi Abcede", "band", None)]
    assert mo["performers"][0]["links"] == {"website": "https://www.momentum-collective.com/"}
    assert js["event_name"] == 'JIM SNIDERO QUARTET – RECORD RELEASE "HOUSE OF TRANE"'
    assert js["performers"][0]["links"] == {"website": "https://jimsnidero.com/",
                                            "instagram": "https://www.instagram.com/jimsnidero/?hl=en"}
    assert js["performers"][1]["links"] == {"website": "https://stefankarlssonjazz.com/"}
    assert [p["name"] for p in dh["performers"]] == ["Tatiana Eva-Marie", "the Blue LLama Jazz Club House Band"]
    assert dh["performers"][1]["links"] == {"website": "https://bluellamaclub.com/"} and dh["start"].endswith("19:00:00")
