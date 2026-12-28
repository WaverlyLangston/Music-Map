import importlib
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _run(code, **env):
    e = {k: v for k, v in os.environ.items() if not k.startswith(("MUSICMAP_START", "MUSICMAP_END", "VENUESITE_"))}
    return subprocess.run([sys.executable, "-c", code], cwd=ROOT, env={**e, **env}, capture_output=True, text=True,
                          check=True).stdout.strip()


SHOW = ("from musicmap import window as w; from musicmap.events import schema as s; "
        "from musicmap.venuesite import settings as v; "
        "print(w.START, w.END, len(w.days()), len(w.months()), w.label(), s.WINDOW == (v.WINDOW_START, v.WINDOW_END))")


def test_every_pipeline_reads_the_config_file():
    c = json.loads((ROOT / "config/window.json").read_text())
    out = _run(SHOW).split()
    assert out[:2] == [c["start"], c["end"]] and out[-1] == "True"


def test_environment_overrides():
    env = {"MUSICMAP_START": "2027-01-01", "MUSICMAP_END": "2027-02-28"}
    assert _run(SHOW, **env) == "2027-01-01 2027-02-28 59 2 2027-01_2027-02 True"
    assert _run(SHOW, VENUESITE_START="2026-12-01", VENUESITE_END="2026-12-31") == "2026-12-01 2026-12-31 31 1 2026-12 True"


def test_jazz_record_dates_take_the_year_from_the_weekday():
    c = importlib.import_module("musicmap.events.collectors")
    assert c._njr_date("Tuesday", "December", "1") == "2026-12-01"
    assert c._njr_date("Friday", "January", "1") == "2027-01-01"
    assert c._njr_date("Monday", "January", "1") is None or not c._njr_date("Monday", "January", "1").startswith("2027")


def test_description_dates_keep_the_month():
    a = importlib.import_module("musicmap.eventdisplay.actions")
    assert a.month_days("Jan 14 and February 3rd, then 2/5") == [(1, 14), (2, 3), (2, 5)]


def test_archived_nights_fill_the_gap_before_the_window():
    sys.path.insert(0, str(ROOT / "scripts"))
    x = importlib.import_module("export_app_data")
    ev = lambda i, d: {"id": i, "v": "v1", "date": d, "pids": [None]}  # noqa: E731
    live = {"events": [ev("a", "2027-01-02")], "venues": [], "performers": {}, "range": {}}
    old = {"events": [ev("b", "2026-12-20"), ev("c", "2026-12-01"), ev("d", "2027-01-05")], "venues": [{"id": "v1"}],
           "performers": {}}
    assert x.add_archived(live, [old], "2026-12-16", "2027-01-01") == 1
    assert [e["id"] for e in live["events"]] == ["b", "a"] and live["venues"] == [{"id": "v1"}]


YEARLESS = ("from musicmap.venuesite.extract import parse_start as p; "
            "print(*[p(x)[0] for x in ('Fri Jan 15', 'January 15 8:00 pm', 'Dec 31', 'Sunday, November 1', 'Feb 6', "
            "'Thu Jan 15', 'Jan 15, 2026', '2027-02-01T20:00')])")


def test_a_date_without_a_year_fits_a_window_across_new_year():
    out = _run(YEARLESS, MUSICMAP_START="2026-12-27", MUSICMAP_END="2027-02-28").split()
    assert out == ["2027-01-15", "2027-01-15", "2026-12-31", "2026-11-01", "2027-02-06",
                   "2026-01-15",      # January 15 was a Thursday in 2026: an old listing
                   "2026-01-15", "2027-02-01"]


def test_a_date_without_a_year_in_a_one_year_window():
    out = _run(YEARLESS, MUSICMAP_START="2027-01-01", MUSICMAP_END="2027-02-28").split()
    assert out[:3] == ["2027-01-15", "2027-01-15", "2026-12-31"] and out[4] == "2027-02-06"
