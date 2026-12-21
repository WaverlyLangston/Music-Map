"""JALC v4, Main Stage only (2026-12-21 checker): 'LINEUP:' paragraph and bold title acts; Dizzy's unchanged."""
import json

from musicmap.venuesite.bespoke import jalc as J
from musicmap.venuesite.extract import build

ROOMS = {"Dizzy's": "v_1998562feca1", "Main Stage Performances": "v_f58690b5041b"}
ELIO = """<div class="tn-event-detail__performance-details-container"><p class="tn-event-detail__description"><h3>About</h3>
<p><em>Florentina</em> is a new suite by pianist and composer <strong>Elio Villafranca</strong>.</p>
<div data-wfmutate="column"><p><strong><u>LINEUP:</u></strong><strong><br />Elio Villafranca</strong>, composer, piano<br />
<strong>Pedrito Martinez</strong>, lead percussion, vocals<strong><br />The Manhattan School of Music Chamber Choir, directed by
Dr. Deborah Simpkin King</strong>, vocals<br /><strong>E. J. Strickland</strong>, drums</p></div></p></div>"""
REEVES = """<div class="tn-event-detail__performance-details-container"><p class="tn-event-detail__description">
<p>NEA Jazz Master and vocalist&nbsp;<strong>Dianne Reeves</strong>&nbsp;sets the mood.</p></p></div>"""
PROSE = """<div><p>Pianist <strong>Marcus Roberts</strong> and <strong>Someone Else</strong> play.</p></div>"""


def _cell(title, room, prod, start="2027-02-12T19:30:00"):
    return {"title": title, "start": start, "end": None, "time_raw": "7:30", "ticket_url": f"https://ticketing.jazz.org/{prod}/1",
            "perf_id": prod + "1", "production": prod, "room": room}


def _run(cells, ms):
    items = J.items_for(cells, {}, "u", None, None, ms)
    o = build(items, venue_id="v_f58690b5041b", run_id="t", fetched_at="x", tier=4, adapter="bespoke", adapter_version=4,
              config_version=4, url_role="venue_calendar", rooms=ROOMS)[0]
    return [[(p["name"], p["role"]) for p in json.loads(x["performers"])] if x["performers"] else [] for x in o]


def test_lineup_paragraph():
    perfs, bold = J.main_stage_lineup(ELIO)
    assert [(p["name"], p["instrument"]) for p in perfs] == [
        ("Elio Villafranca", "composer, piano"), ("Pedrito Martinez", "lead percussion, vocals"),
        ("The Manhattan School of Music Chamber Choir", "directed by Dr. Deborah Simpkin King, vocals"),
        ("E. J. Strickland", "drums")]
    got = _run([_cell("Elio Villafranca: Florentina", "Main Stage Performances", "20703")],
               {"20703": J.main_stage_lineup(ELIO)})
    assert got[0][0] == ("Elio Villafranca", "headliner") and got[0][1][1] == "band"


def test_bold_title_act_only():
    ms = {"1": J.main_stage_lineup(REEVES), "2": J.main_stage_lineup(PROSE), "3": J.main_stage_lineup(REEVES)}
    got = _run([_cell("Dianne Reeves", "Main Stage Performances", "1"),
                _cell("Unity Jazz Festival", "Main Stage Performances", "2"),
                _cell("Dianne Reeves", "Dizzy's", "3")], ms)
    assert got == [[("Dianne Reeves", "headliner")], [], []]       # festival: prose names not guessed; Dizzy's untouched
    assert J.title_act("Emmet Cohen and Friends", {"Emmet Cohen"}) == "Emmet Cohen"
    assert J.title_act("Eliane Elias: Jobim Centennial Celebration", {"Eliane Elias"}) == "Eliane Elias"
    assert J.title_act("Wynton Marsalis Quintet", {"Wynton Marsalis Quintet", "Marcus Roberts"}) == "Wynton Marsalis Quintet"
