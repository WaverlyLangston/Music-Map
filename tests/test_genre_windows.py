import pandas as pd

from musicmap import genre, window


def test_overlapping_window_gives_only_its_other_nights(tmp_path):
    a, z = window.START.isoformat(), window.END.isoformat()
    for d in ("events", "evidence"):
        (tmp_path / d).mkdir()
    def put(name, rows):
        pd.DataFrame(rows, columns=["event_id", "date"]).to_parquet(tmp_path / "events" / f"{name}.parquet")
        pd.DataFrame(rows, columns=["event_id", "date"])[["event_id"]].to_parquet(tmp_path / "evidence" / f"{name}.parquet")
    put("old", [("e1", "2020-01-01"), ("e2", a), ("e3", z)])
    put("now", [("e2", a), ("e4", z)])
    E, V = genre.every_window(tmp_path, "now")
    assert sorted(V.event_id) == ["e1", "e2", "e4"] and sorted(E.event_id) == ["e1", "e2", "e4"]
