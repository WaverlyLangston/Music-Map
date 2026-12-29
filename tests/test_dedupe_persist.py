import pandas as pd

from musicmap.dedupe.persist import persist

C = ["obs_id", "venue_id", "role", "method", "prob", "key_or_reason"]
F = lambda rows: pd.DataFrame([(*r, "rule", None, "") for r in rows], columns=C)


def test_known_records_stay_and_new_ones_join():
    prior = F([("a", "v1", "member"), ("b", "v1", "member"), ("k", "v2", "member"), ("e", "v1", "evidence")])
    # the new clustering renamed v1 to x and folded v2 into it (Basement / Knockdown Center)
    raw = F([("a", "x", "member"), ("b", "x", "member"), ("k", "x", "member"), ("e", "x", "evidence"),
             ("n1", "x", "member"), ("n2", "x", "member"), ("n3", "y", "member"), ("n4", "x", "evidence"),
             ("n5", None, "unlinked_evidence")])
    names = {"a": "knockdown center", "b": "knockdown center", "k": "basement", "n1": "basement", "n2": "maspeth hall"}
    L, _, dups = persist(raw, prior, names, {}, {})
    v = dict(zip(L.obs_id, L.venue_id))
    assert (v["a"], v["b"], v["k"], v["e"]) == ("v1", "v1", "v2", "v1")
    assert v["n1"] == "v2" and v["n2"] == "v1" and v["n3"] == "y" and v["n4"] == "v1" and pd.isna(v["n5"])
    assert dups.venue_ids.tolist() == ["v1;v2"] and L.obs_id.is_unique


def test_identical_records_change_nothing():
    prior = F([("a", "v1", "member"), ("b", "v2", "member")])
    L, _, d = persist(F([("a", "q", "member"), ("b", "q", "member")]), prior, {}, {}, {})
    assert dict(zip(L.obs_id, L.venue_id)) == {"a": "v1", "b": "v2"}
