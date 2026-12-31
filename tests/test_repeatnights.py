from datetime import date

from musicmap.repeatnights import schedule as S

CFG = {"max_age_days": 60, "named_window_min": 120, "extra_kinds": []}


def slot(**kw):
    base = dict(venue_id="v_x", venue_name="X", days="Tue", weeks="all", start="20:00", end="", title="Live jazz",
                act="", genre="jazz", kind="live", price="", source_url="https://x", source_kind="venue_site",
                page_is_venue="yes", last_confirmed="2026-12-31", starts_on="", ends_on="", off="", status="active")
    base.update(kw)
    return S.Slot(base)


def test_expand_weekly_and_horizon():
    n = S.expand(slot(), date(2026, 12, 31), date(2027, 2, 28), CFG)
    assert [x["date"] for x in n][:2] == ["2027-01-05", "2027-01-12"]
    assert n[-1]["date"] <= "2027-03-01"  # 60 days after 2026-12-31 is 2027-03-01
    short = S.expand(slot(last_confirmed="2026-12-01"), date(2026, 12, 31), date(2027, 2, 28), CFG)
    assert short[-1]["date"] == "2027-01-26"  # stops 60 days after it was last seen


def test_week_of_month_and_off():
    n = S.expand(slot(days="Thu", weeks="1st;last"), date(2027, 1, 1), date(2027, 1, 31), CFG)
    assert [x["date"] for x in n] == ["2027-01-07", "2027-01-28"]
    n = S.expand(slot(off="2027-01-05..2027-01-12"), date(2027, 1, 1), date(2027, 1, 31), CFG)
    assert "2027-01-05" not in [x["date"] for x in n] and "2027-01-12" not in [x["date"] for x in n]


def test_checks():
    assert S.check(slot(), CFG) == []
    assert any("RN1" in p for p in S.check(slot(kind="open_mic"), CFG))
    assert any("RN2" in p for p in S.check(slot(page_is_venue="unsure"), CFG))
    assert any("RN4" in p for p in S.check(slot(start=""), CFG))


def test_named_show_wins_and_late_sets():
    n = S.expand(slot(start="23:00"), date(2027, 1, 5), date(2027, 1, 12), CFG)
    named = [{"id": "e1", "v": "v_x", "date": "2027-01-05", "startAt": "2027-01-05T22:30"},
             {"id": "e2", "v": "v_x", "date": "2027-01-12", "startAt": "2027-01-12T00:30"}]  # late set, night of Jan 12
    kept, hidden = S.dedupe(n, named, 120)
    assert [h["date"] for h in hidden] == ["2027-01-05", "2027-01-12"]
    assert kept == []


def test_calendar_wins_only_when_dense():
    n = S.expand(slot(start="19:00"), date(2027, 1, 5), date(2027, 1, 26), CFG)  # 4 Tuesdays
    dense = [{"id": f"e{i}", "v": "v_x", "date": d, "startAt": d + "T22:00"} for i, d in
             enumerate(["2027-01-05", "2027-01-12", "2027-01-19", "2027-01-26"])]
    kept, hidden = S.dedupe(n, dense[1:], 120)  # calendar lists 3 of 4 nights, none at 19:00
    assert kept == [] and {h["hidden"][:3] for h in hidden} == {"RN9"}
    kept, hidden = S.dedupe(n, dense[3:], 120)  # only one listing: sparse, keep the slot
    assert len(kept) == 4


def test_labels():
    n = S.expand(slot(kind="jam"), date(2027, 1, 5), date(2027, 1, 5), CFG)
    assert n[0]["labels"] == "repeat_night;singalong_openmic_jam"
    assert S.to_app_event(n[0])["labels"] == ["repeat_night", "singalong_openmic_jam"]
    assert S.expand(slot(), date(2027, 1, 5), date(2027, 1, 5), CFG)[0]["labels"] == "repeat_night"
    assert S.check(slot(kind="singalong"), {**CFG, "extra_kinds": ["singalong"]}) == []
