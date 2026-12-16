import pandas as pd


def test_night_of_after_midnight_sets():
    from musicmap.eventdisplay.build import _night
    assert _night("2027-01-02", "2027-01-02T00:15:00") == "2027-01-01"
    assert _night("2027-01-02", "2027-01-02T20:00:00") == "2027-01-02"
    assert _night("2027-01-02", "2027-01-02T00:00:00") == "2027-01-02"        # date-only placeholder
    assert _night("2027-01-02", None) == "2027-01-02"


def test_bare_ensemble_words_are_not_acts():
    from musicmap.eventdisplay.build import valid_perf
    assert not any(valid_perf(n, []) for n in ("quintet", "Duo", "Two Duos", "Solo", "$15 ADV", "$20 DOS", "Support by",
                                                "Solo Piano"))
    assert valid_perf("The Band", []) and valid_perf("Duo Doyna", []) and valid_perf("Kronos Quartet", [])


def test_ruled_out_events_are_single_decisions_not_a_filter():
    from musicmap.eventdisplay.fit import ruled_out
    act = pd.DataFrame({"name_raw": ["John Mulaney", "JOHN MULANEY"]})
    assert ruled_out(act, "2027-01-12") == "comedy"
    assert ruled_out(act, "2027-03-12") == ""                       # same act, another night: judged afresh
    assert ruled_out(pd.DataFrame({"name_raw": ["John Mulaney", "Dinosaur Jr."]}), "2027-01-12") == ""
    assert ruled_out(None, "2027-01-12") == ""


def test_two_sets_never_share_an_event_id():
    from collections import Counter
    from musicmap.eventdedupe.cluster import keep_ids
    # last time set A and the listing were e_A; now the listing sits with set B, which out-votes A for e_A
    ids = keep_ids({"A": "e_A", "B": "e_B"}, {"B": Counter({"e_A": 1, "e_B": 1}), "A": Counter({"e_A": 1})})
    assert ids["A"] != ids["B"]
    assert keep_ids({"A": "e_new"}, {"A": Counter({"e_old": 2})}) == {"A": "e_old"}


def test_confirmed_performers_carry_over(tmp_path):
    from musicmap.performers.build import carry_over
    def tabs(pid, ev, date, link):
        return {"performers": pd.DataFrame([{"performer_id": pid, "display_name": pid, "n_events": 1,
                                             "first_seen": date, "last_seen": date}]),
                "performer_names": pd.DataFrame([{"performer_id": pid, "name": pid}]),
                "performer_links": pd.DataFrame([{"performer_id": pid, "url_norm": link}]),
                "performer_descriptions": pd.DataFrame([{"performer_id": pid, "hash": link, "reason": "best"}]),
                "performer_events": pd.DataFrame([{"performer_id": pid, "event_id": ev, "date": date}])}
    a, b = tabs("A", "e1", "2026-12-05", "a.com"), tabs("B", "e2", "2026-12-06", "b.com")
    (tmp_path / "2026-12").mkdir()
    for k in a:
        pd.concat([a[k], b[k]]).to_parquet(tmp_path / "2026-12" / f"{k}.parquet")
    out = carry_over(tabs("A", "e3", "2027-01-09", "a2.com"), "2027-01", tmp_path)
    P = out["performers"].set_index("performer_id")
    assert list(P.index) == ["A", "B"] and P.loc["A", "n_events"] == 2
    assert (P.loc["A", "first_seen"], P.loc["A", "last_seen"]) == ("2026-12-05", "2027-01-09")
    d = out["performer_descriptions"]
    assert list(d[(d.performer_id == "A") & (d.reason == "best")]["hash"]) == ["a2.com"]


def test_people_a_night_honours_are_not_on_stage():
    from musicmap.eventdisplay.build import honorees, valid_perf
    h = honorees(["Juilliard Jazz Orchestra | The Music of Charles Mingus, Gil Evans, and Gerry Mulligan"])
    assert h == {"charlesmingus", "gilevans", "gerrymulligan"}
    assert honorees(["The Music of Avril Lavigne with Meghan Rose"]) == {"avrillavigne"}
    assert "davidjanewayquintet" not in honorees(["A Tribute to Jazz from Detroit: David Janeway Quintet"])
    assert honorees(["Celebrating 20 years of Yo La Tengo"]) == set()
    assert not valid_perf("His Orchestra", []) and not valid_perf("Plus Special Guests", []) and valid_perf("Her Saving", [])


def test_series_name_before_a_comma_bill_is_not_part_of_the_act():
    from musicmap.eventdisplay.build import unseries
    t = ["Cloverdale Records: Low Gap, Jack Barksdale, Tori Miller", "Emo Revival: TWIABP, Snowing, Combat"]
    assert unseries("Cloverdale Records: Low Gap", t) == "Low Gap"
    assert unseries("Emo Revival: TWIABP", t) == ""
    assert unseries("Godspeed: Live", ["Godspeed: Live"]) == "Godspeed: Live"
