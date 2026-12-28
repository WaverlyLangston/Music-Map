"""Page fragments read on 2026-12-28 for the refresh's group B venues."""
import os
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
from musicmap.venuesite.adapters import expand_weekly  # noqa: E402
from musicmap.venuesite.plat import _util as U, date_lines, text_lines  # noqa: E402


class P:
    ok, fetched_at, url = True, "2026-12-28", "https://x.org/p"

    def __init__(self, body): self.body = body


class Ctx:
    def __init__(self, pages): self.pages, self.stats = pages, {}
    def get(self, u, **k): return P(self.pages.get(u, next(iter(self.pages.values()))))


def cfg(f):
    return yaml.safe_load((ROOT / "config/venuesites" / Path(f).name).read_text())["sources"][0]


def test_trinity_reads_time_admission_link_and_the_second_section():
    b = ('<p>Concerts at Trinity</p><p>Wonder &amp; Light - Saturday, December 19 at 4pm</p><li><p>Tickets from $20; advance '
         'purchase on <span><a href="https://www.eventbrite.com/e/wonder-1">Eventbrite.</a></span></p></li>'
         '<p>New Amsterdam String Band - Sunday, February, 7 at 4pm</p><li>$15 admission; <a href="https://5bmf.org/">details</a></li>')
    a, n = text_lines.collect(Ctx({"u": b}), {**cfg("custom/configs/v_6e3b29884ee3.yaml"), "urls": ["u"]})
    assert (a["title"], a["time_text"], a["ticket_url"]) == ("Wonder & Light", "4pm", "https://www.eventbrite.com/e/wonder-1")
    assert (n["title"], n["time_text"], n["price_text"]) == ("New Amsterdam String Band", "4pm", "$15 admission")


def test_advent_lineup_and_free():
    b = ('<p>2026-2027 season</p><p><a href="/january-2027">JAN 11: </a></p><p><a href="/january-2027">Harlem Quartet</a></p>'
         '<p><a href="/january-2027"> &amp; Aldo López-Gavilán, piano</a></p>')
    c = {**cfg("custom/configs/v_a6e6238f1ec0.yaml"), "urls": ["u"]}
    x = text_lines.collect(Ctx({"u": b}), c)[0]
    assert [p["name"] for p in x["performers"]] == ["Harlem Quartet", "Aldo López-Gavilán"] and x["price_text"] == "Free"
    assert [p["name"] for p in U.lineup_of("Ariadne Greif, soprano, Seth Parker Woods, cello , & Conor Hanick, piano")] == [
        "Ariadne Greif", "Seth Parker Woods", "Conor Hanick"]


def test_css_presenter_doors_and_admission():
    b = ('<h2>Upcoming Music Events</h2><h2><strong>North/South Consonance</strong><br><em>Robert Martin @ 75!</em></h2>'
         '<p>Monday, January 11 — 7:00 PM</p><p>About.</p><p>Doors open at 6:40pm</p><p>Admission: Free</p>')
    x = date_lines.collect(Ctx({"u": b}), {**cfg("custom/configs/v_f2847b0a29ca.yaml"), "urls": ["u"]})[0]
    assert (x["title"], x["doors_text"], x["price_text"]) == ("North/South Consonance: Robert Martin @ 75!", "6:40pm", "Free")


def test_smoky_marys_takes_the_link_on_the_show_line():
    b = ('<p>February 11, 2027 - <a href="https://m.com/quince">Miller Theatre/Quince Ensemble</a></p>'
         '<p>February 20, 2027 - <a href="https://www.nyro.org/">New York Repertory Orchestra</a></p>')
    x = text_lines.collect(Ctx({"u": b}), {**cfg("custom/configs/v_a5f335684ccc.yaml"), "urls": ["u"]})
    assert [(i["title"], i["ticket_url"]) for i in x] == [("Miller Theatre/Quince Ensemble", "https://m.com/quince"),
                                                          ("New York Repertory Orchestra", "https://www.nyro.org/")]


def test_weekly_nights_fill_the_window():
    code = ("from musicmap.venuesite.adapters import expand_weekly as e;"
            "r=e([{'title':'LoFi','date':'Every Monday','event_url':'u'},{'title':'One','date':'Saturday, January 2, 2027'}]);"
            "import datetime as d; w=[x for x in r if x['title']=='LoFi'];"
            "print(len(r)-len(w), all(d.date.fromisoformat(x['date']).weekday()==0 for x in w), w[-1]['date'])")
    out = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True,
                         env={**os.environ, "MUSICMAP_START": "2026-12-27", "MUSICMAP_END": "2027-02-28"})
    assert out.stdout.split() == ["1", "True", "2027-02-22"], out.stderr


def test_h0l0_lineup_lines_and_utc_start():
    import json
    from musicmap.venuesite.extract import parse_start
    from musicmap.venuesite.plat import next_data
    ev = lambda t, d, desc: {"id": "1", "attributes": {"Title": t, "EventDateTime": d, "Description": desc, "Link": "https://ra.co/events/1"}}
    body = '<script id="__NEXT_DATA__" type="application/json">' + json.dumps({"props": {"pageProps": {"data": [
        ev("SHOCK VALUE", "2026-12-31T03:00:00.000Z", "SOLTERA\nLCN \nNick León"), ev("NYE", "2027-01-01T02:00:00.000Z", "A long blurb about the night.")]}}}) + "</script>"
    a, b = next_data.collect(Ctx({"u": body}), {**cfg("v_5dc906215dc9.yaml"), "urls": ["u"]})
    assert [p["name"] for p in a["performers"]] == ["SOLTERA", "LCN", "Nick León"] and "performers" not in b
    assert str(parse_start(a["start"])[0]) == "2026-12-30" and parse_start(a["start"])[1] == "22:00"
