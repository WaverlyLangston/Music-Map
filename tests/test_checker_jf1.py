"""Defects the live-site checker found on 2026-12-16 (short HTML with each page's structure, not its prose)."""
from datetime import date

import yaml

from musicmap.venuesite.bespoke import jalc, pocket, vanguard
from musicmap.venuesite.plat import squarespace_events as SQ
from musicmap.venuesite.plat import tw_list


def _spec(v):
    return yaml.safe_load(open(f"config/venuesites/{v}.yaml"))["sources"][0].get("title_performers")


def _pocket(title, body):
    ev = pocket.parse_event(f'<div class="entry-content">{body}</div>')
    return [(p["name"], p["role"]) for p in pocket._perfs(title, ev["musicians"], _spec("v_16dd8b8496f9"))], ev


def test_pocket_presenter_is_not_the_act_and_doors_for_these_shows():
    body = ("<p>**Doors are at 8:30pm and 11:30pm for these shows**</p><p>Dezron Douglas – Bass<br>Donny McCaslin – Sax<br>"
            "Adam Rogers – Guitar<br>Joe Dyson – Drums</p>")
    for t in ("CEG Presents: Dezron Douglas & Kinship featuring Donny McCaslin, Adam Rogers, Joe Dyson (phish after-party 11:59pm)",
              "CEG Presents Dezron Douglas & Kinship featuring Donny McCaslin, Adam Rogers, Joe Dyson"):
        p, ev = _pocket(t, body)
        assert p[0] == ("Dezron Douglas", "headliner") and len(p) == 4 and [r for _, r in p].count("headliner") == 1, p
    assert ev["doors_list"] == ["20:30", "23:30"]
    cal = [{"date": date(2027, 1, 1), "time": t, "time_text": t, "title": "X", "url": "u"} for t in ("21:00", "23:59")]
    assert [i["doors_text"] for i in pocket.items_for(cal, {"u": ev}, "s", None)] == ["20:30", "23:30"]


def test_pocket_lineup_forms():
    p, _ = _pocket("Six Great Acts: Gail Boyd Artist Showcase",
                   "<p>Vanessa Rubin, Karrin Allyson and Camille Thurman with the Darrell Green Trio play.</p><p>vanessa rubin 6:00 – 6:45</p>"
                   "<p>karrin allyson 7:00 – 7:45</p><p>camille thurman with the darrell green trio&nbsp; 10:00 – 10:45</p>"
                   "<p>victor gould jam session 11:00</p>")
    assert p == [(n, "headliner") for n in ("Vanessa Rubin", "Karrin Allyson", "Camille Thurman with the Darrell Green Trio", "Victor Gould")]
    p, _ = _pocket("ROBERTA GAMBARINI with The Roni Ben-Hur Quartet", "<p>Roni Ben-Hur, guitar<br>Bruce Barth, piano</p>")
    assert p[0][1] == "headliner" and p[0][0].lower() == "roberta gambarini" and ("Bruce Barth", "band") in p
    assert [m["name"] for m in pocket.parse_event('<div class="entry-content"><p>Roni Ben-Hur, guitar<br>Al-Amin Z-piano<br>Ulysses Owens, Jr., drums</p></div>')["musicians"]] \
        == ["Roni Ben-Hur", "Al-Amin Z", "Ulysses Owens, Jr."]
    p, _ = _pocket("Dave Douglas", "<p>Vocals: Dominique Eade<br>Vocals: Aubrey Johnson</p><p>Trumpet: Dave Douglas<br>"
                   "Tenor and Clarinet: Nathan Nakadegawa-Lee<br>Piano and Keys: Gary Versace</p>")
    assert ("Dave Douglas", "headliner") in p and len(p) == 5 and ("Nathan Nakadegawa-Lee", "band") in p


def test_pocket_act_after_the_colon():
    m = [{"name": "The Baylor Project", "instrument": None, "links": None}]
    p = pocket._perfs("9x GRAMMY Nominees & NAACP Image Award Winners: The Baylor Project", m, _spec("v_16dd8b8496f9"))
    assert [(x["name"], x["role"]) for x in p] == [("The Baylor Project", "headliner")]


VV = """<div class="event-details"><h2>Kris Davis Trio</h2><h3>January 12 - January 17</h3><div class="event-short-description">
<h4><strong>Kris Davis</strong> – Piano</h4><h4><strong>Robert Hurst</strong> – Bass</h4></div></div>
<div class="event-details"><h2>COMING SOON!</h2><div class="event-short-description"><h4>January 4-10<strong> Closed</strong></h4>
<p>The club will be closed January 4-10. We will reopen with the Vanguard Jazz Orchestra on Monday, January 11.</p><hr>
<h4>February 2-7<strong> Vanguard Jazz Orchestra</strong></h4><p>Celebrating 61 years of Monday nights!</p>
<h4>February 9-14<strong> Wycliffe Gordon &amp; his International All Stars</strong></h4><p>with Adrian Cunningham, Alvin Atkinson Jr.</p>
<h4>February 23-28<strong> Mark Turner Quintet: Autobiography</strong></h4><p>with Jason Palmer, Nasheet Waits</p></div></div>"""


def test_vanguard_coming_soon_and_nightly_times(monkeypatch):
    monkeypatch.setattr(vanguard, "WINDOW_START", date(2027, 1, 1))
    monkeypatch.setattr(vanguard, "WINDOW_END", date(2027, 2, 28))
    n = vanguard.faq_times("<h3>What time are the shows?</h3><p>8:00 p.m. and 10:00 p.m.</p><h3>WHAT TIME DO THE DOORS OPEN?</h3>")
    assert n == ["20:00", "22:00"]
    checked = [{"title": "Vanguard Jazz Orchestra", "dates": ["2027-01-11", "2027-01-18"], "checked": "2026-12-16", "ticket_url": "t"}]
    it = vanguard.parse(VV, "u", date(2026, 12, 16), n, checked)
    by = {}
    for i in it:
        by.setdefault(i["date"], []).append(i)
    assert all(len(v) == 2 for v in by.values())                      # two sets a night, nothing doubled
    assert len(by) == 2 + 6 + 18 and not any("2027-01-04" <= d <= "2027-01-10" for d in by)
    w = by["2027-02-09"][0]
    assert w["start"] == "2027-02-09T20:00:00"
    assert [(p["name"], p["role"]) for p in w["performers"]] == [("Wycliffe Gordon & his International All Stars", "headliner"),
                                                                ("Adrian Cunningham", "band"), ("Alvin Atkinson Jr.", "band")]
    assert by["2027-02-28"][0]["performers"][0]["name"] == "Mark Turner Quintet"


def test_jalc_lineup_in_divs_and_shared_billing():
    h = ('<div class="tn-event-detail__performance-details-container"><h3>PERFORMANCE LINEUP</h3> <div>Denise Thimes, vocals<br>'
         'George Cables, piano</div> <div>Rufus Reid, bass</div> <div>Roy McCurdy, drums</div><p></p> <h3>Notes</h3><p>Please note, x</p></div>')
    assert [p["name"] for p in jalc.parse_lineup(h)[0]] == ["Denise Thimes", "George Cables", "Rufus Reid", "Roy McCurdy"]
    t = "World on a String with Kate Kortum and David Marino"
    assert jalc.title_role("David Marino", 1, "Kate Kortum", t) == "headliner"
    assert jalc.title_role("Andrew Stephens", 2, "Kate Kortum", t) == "band"
    assert jalc.title_role("Geoffrey Keezer", 1, "Sachal Vasandani", "Sachal Vasandani with Special Guest Geoffrey Keezer") == "support"


def test_tw_list_acts_outside_the_artist_list():
    b = tw_list.also_billed
    assert b("Jake Minch", "Jake Minch w/ Alix Page [Ages 16+, $25 Advance]", ["Jake Minch"]) == ["Alix Page"]
    assert b("Cloverdale Records: Low Gap, Jack Barksdale, Tori Miller", "", ["Low Gap", "Jack Barksdale"]) == ["Tori Miller"]
    assert b("DCBday", "x [Ages 18+] Featured Musicians Include: Prison (NYC / Drag City) Lottie's (NYC) with Additional Special Guests",
             ["DCBday"]) == ["Prison", "Lottie's"]
    assert b("The Schwegs, Cenote", "", ["The Schwegs"]) == ["Cenote"]
    assert b("Thao", "Thao [18+]", ["Thao", "V.V. Lightbody"]) == []


def test_price_with_one_decimal():
    from musicmap.events.price import parse
    p = parse("$29.5 Advance, $35 Day of Show")
    assert (p["min"], p["max"]) == (29.5, 35.0)


def test_wonderville_lineups_next_to_links():
    n = lambda lines, t="": [p["name"] for p in SQ.link_lineup(lines, t)]  # noqa: E731
    assert n(["Burn Kit", "https://www.instagram.com/b?x=1", "https://open.spotify.com/artist/6Y?si=1", "Cocaine Mitch",
              "https://www.instagram.com/c"]) == ["Burn Kit", "Cocaine Mitch"]
    assert n(["Come hang!", "Schrodinger’s Cats - instagram.com/schrodingers.cats.music", "Lexaverse - instagram.com/lexaverse.mp3"]) \
        == ["Schrodinger’s Cats", "Lexaverse"]
    blurb = "Splices juke, footwork and ghetto house with gospel and ballroom into long sets."
    assert n(["Lineup", "Lita Da Doll", blurb, "Instagram: @x https://www.instagram.com/x/", "Petal", blurb, "The details", "Wonderville", blurb]) \
        == ["Lita Da Doll", "Petal"]
    assert n(["Upstart Crows: anxious rock.", "The King's Opera: bangers."], "Weird Rock: Upstart Crows, The King's Opera") \
        == ["Upstart Crows", "The King's Opera"]
    assert n(["A night of fun.", "Doors at 8"], "Party: one, two") == []


def test_tw_list_cancelled_and_full_bill_from_the_title():
    assert tw_list.button_status("Cancelled button tw-buy-tix-btn tw_cancelled") == "cancelled"
    assert tw_list.button_status("Sold Out tw_soldout") == "sold out" and tw_list.button_status("Buy Tickets tw_onsale") is None
    b = lambda t, *n: [(p["name"], p["role"]) for p in tw_list.title_bill(t, [{"name": x, "role": "x"} for x in n])]  # noqa: E731
    assert b("Two Headed Girl, Sky Castles, At Risk, Desk Job", "At Risk", "Sky Castles") == [
        ("Two Headed Girl", "headliner"), ("Sky Castles", "support"), ("At Risk", "support"), ("Desk Job", "support")]
    assert b("Earth, Wind & Fire", "Earth, Wind & Fire") == [("Earth, Wind & Fire", "x")]


def test_jalc_equal_billing_and_title_spelling():
    t = "James Carter, Cyrus Chestnut, Reginald Veal, and Ali Jackson"
    assert jalc.title_spelling("Cyrus Chestrnut", t) == "Cyrus Chestnut" and jalc.title_spelling("Reginal Veal", t) == "Reginald Veal"
    assert jalc.title_spelling("Russell Hall", t) == "Russell Hall"
    assert [jalc.title_role(n, 1, "James Carter", t) for n in ("Cyrus Chestnut", "Reginald Veal", "Ali Jackson")] == ["headliner"] * 3
    assert jalc.title_role("Dan Nimmer", 1, "Ann Lee", "Ann Lee, vocals with Dan Nimmer and Bo Li") == "band"
