import pandas as pd

from musicmap.collect.upsert import merge
from musicmap.dedupe import cluster


def F(rows):
    return pd.DataFrame(rows, columns=["obs_id", "source", "source_record_id", "name", "address_raw", "fetched_at"])


OLD = F([("a", "s", "1", "Bar", "1 X St", "2026-12-02"), ("b", "s", "2", "Hall", "2 X St", "2026-12-02"),
         ("c", "s", "3", "Gone", "3 X St", "2026-12-02"), ("d", "s", "4", "Twin", "4 X St", "2026-12-02"),
         ("e", "s", "4", "Twin B", "4 X St", "2026-12-02")])
NEW = F([("n1", "s", "1", "Bar", "9 Y St", "2026-12-28"), ("n2", "s", "2", "Hall", "2 X St", "2026-12-28"),
         ("n3", "s", "9", "New", "5 X St", "2026-12-28"), ("n4", "s", "4", "Twin B", "4 X St", "2026-12-28"),
         ("n5", "s", "4", "Twin", "4 X St", "2026-12-28")])


def test_ids_stay_values_refresh_and_nothing_doubles():
    out, fs, st = merge(OLD, NEW)
    assert st == {"matched": 4, "new": 1, "not_seen": 1} and out.obs_id.is_unique and len(out) == 6
    r = out.set_index("obs_id")
    assert r.at["a", "address_raw"] == "9 Y St" and r.at["a", "fetched_at"] == "2026-12-28"
    assert r.at["d", "name"] == "Twin" and r.at["e", "name"] == "Twin B" and "c" in r.index and "n3" in r.index
    s = fs.set_index("obs_id")
    assert s.at["a", "first_seen"] == "2026-12-02" and not s.at["c", "seen_in_last_run"] and s.at["n3", "first_seen"] == "2026-12-28"


def test_a_second_refresh_keeps_the_first_date():
    out, fs, _ = merge(OLD, NEW)
    out2, fs2, st = merge(out, NEW.assign(fetched_at="2027-02-01"), fs)
    assert fs2.set_index("obs_id").at["a", "first_seen"] == "2026-12-02" and st["new"] == 0


def test_venue_id_uses_the_first_seen_date(monkeypatch):
    R = {"a": {"fetched_at": "2026-12-28"}, "c": {"fetched_at": "2026-12-05"}}
    monkeypatch.setattr(cluster, "_FIRST_SEEN", {"a": "2026-12-02"})
    assert cluster.venue_id_for(["a", "c"], R)[1] == "a"
