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


def test_not_music_acts_only_when_alone():
    from musicmap.eventdisplay.fit import not_music
    assert not_music(pd.DataFrame({"name_raw": ["John Mulaney", "JOHN MULANEY"]})) == "comedy"
    assert not_music(pd.DataFrame({"name_raw": ["John Mulaney", "Dinosaur Jr."]})) == ""
    assert not_music(None) == ""


def test_two_sets_never_share_an_event_id():
    from collections import Counter
    from musicmap.eventdedupe.cluster import keep_ids
    # last time set A and the listing were e_A; now the listing sits with set B, which out-votes A for e_A
    ids = keep_ids({"A": "e_A", "B": "e_B"}, {"B": Counter({"e_A": 1, "e_B": 1}), "A": Counter({"e_A": 1})})
    assert ids["A"] != ids["B"]
    assert keep_ids({"A": "e_new"}, {"A": Counter({"e_old": 2})}) == {"A": "e_old"}
