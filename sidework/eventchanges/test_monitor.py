"""Offline tests for the event change monitor: two made-up snapshots with known edits.

Run: python -m pytest sidework/eventchanges/test_monitor.py   (or python sidework/eventchanges/test_monitor.py)
"""
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import monitor as m  # noqa: E402


def vs_row(run, fetched, sid, date, start="20:00", title="Band A", perf=("Band A",), price=(20, 20), status="scheduled",
           ticket="https://tix.example/e/1?utm=x", ver=1, in_window=True):
    return {"obs_id": f"{run}{sid}{date}", "run_id": run, "fetched_at": fetched, "venue_id": "v_test", "room": None,
            "source_url": "https://venue.example", "url_role": "venue_site", "tier": 1, "adapter": "ical",
            "adapter_version": ver, "config_version": 1, "source_event_id": sid, "event_url": None,
            "ticket_url": ticket, "ticket_platform": None, "date": date, "start_local": start, "doors_local": None,
            "end_local": None, "price_min": price[0], "price_max": price[1], "free": None,
            "performers": json.dumps([{"name": p} for p in perf]), "title": title, "description_hash": "h",
            "age_restriction": None, "status": status, "in_window": in_window}


OLD_T, NEW_T = "2027-01-01T12:00:00+00:00", "2027-01-02T12:00:00+00:00"


def snapshots(ver_new=1):
    old = pd.DataFrame([
        vs_row("1", OLD_T, "a", "2027-01-10"),                                  # time changes
        vs_row("1", OLD_T, "b", "2027-01-11", perf=("X", "Y")),                 # performer swap
        vs_row("1", OLD_T, "c", "2027-01-12"),                                  # vanishes
        vs_row("1", OLD_T, "d", "2027-01-13", status="scheduled"),              # sells out
        vs_row("1", OLD_T, "e|Band E", "2027-01-14", title="Band E", ticket="https://tix.example/e/5"),  # moved date
        vs_row("1", OLD_T, "f", "2027-01-20", price=(15, 15)),                  # price change
        vs_row("1", OLD_T, "g", "2027-01-02"),                                  # show day, disappears
        vs_row("1", OLD_T, "z", "2027-01-25"),                                  # unchanged, sets the covered range
    ])
    new = pd.DataFrame([
        vs_row("2", NEW_T, "a", "2027-01-10", start="21:00"),
        vs_row("2", NEW_T, "b", "2027-01-11", perf=("X", "W")),
        vs_row("2", NEW_T, "d", "2027-01-13", status="sold_out"),
        vs_row("2", NEW_T, "e2|Band E", "2027-01-16", title="Band E", ticket="https://tix.example/e/5/"),
        vs_row("2", NEW_T, "f", "2027-01-20", price=(18, 18)),
        vs_row("2", NEW_T, "h", "2027-01-15"),                                  # late addition
        vs_row("2", NEW_T, "i", "2027-02-20"),                                  # beyond the old range
        vs_row("2", NEW_T, "z", "2027-01-25"),
    ])
    new["adapter_version"] = ver_new
    return m.venuesite_rows(old), m.venuesite_rows(new)


def test_types():
    old, new = snapshots()
    rows, comp = m.compare(old, new, "venuesites", "v_test", "Test", code_check=lambda a, b: False)
    got = sorted((r["change_type"], r["key"].split("|")[0]) for r in rows)
    assert ("start_changed", "a") in got
    assert ("performer_added", "b") in got and ("performer_removed", "b") in got
    assert ("listing_removed", "c") in got
    assert ("status_scheduled_to_sold_out", "d") in got
    assert ("date_changed", "e2") in got and not any(k == "e" for _, k in got)
    assert ("price_changed", "f") in got
    assert ("listing_removed_show_day", "g") in got
    assert ("new_listing", "h") in got
    assert ("new_listing_beyond_prev_range", "i") in got
    assert not any(k == "z" for _, k in got)
    assert all(r["flag"] == "" for r in rows)
    lead = {r["key"].split("|")[0]: r["lead_days"] for r in rows}
    assert lead["a"] == 8                       # detected 2027-01-02 (New York), show 2027-01-10
    assert comp["matched"] == 6 and comp["removed"] == 2 and comp["new_listings"] == 2


def test_collector_change_flags():
    old, new = snapshots(ver_new=2)
    rows, comp = m.compare(old, new, "venuesites", "v_test", "Test", code_check=lambda a, b: False)
    assert rows and all("collector_changed" in r["flag"] for r in rows)
    old, new = snapshots()
    rows, _ = m.compare(old, new, "venuesites", "v_test", "Test", code_check=lambda a, b: True)
    assert all("collector_changed" in r["flag"] for r in rows)


def test_normalising():
    assert m.norm_time("2027-01-01T19:30:00") == "19:30" and m.norm_time("7:05") == "07:05"
    assert m.norm_url("https://www.tix.example/e/1/?utm=x#a") == "tix.example/e/1"
    assert m.norm_status("EventScheduled, SoldOut") == "sold_out"
    assert m.norm_status("EventCancelled, SoldOut") == "cancelled"
    assert m.norm_status("EventScheduled, InStock") == "scheduled"
    assert m.norm_price(20, None) == "20.0-"


if __name__ == "__main__":
    for t in (test_types, test_collector_change_flags, test_normalising):
        t()
        print("ok", t.__name__)
