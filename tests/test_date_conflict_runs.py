import pandas as pd

from musicmap.eventdedupe.merge import night_sources


def test_a_source_that_lists_both_nights_makes_a_run():
    o = pd.DataFrame([("o1", "donyc"), ("o2", "songkick"), ("o3", "donyc"), ("o4", "nycnoise")], columns=["obs_id", "source"])
    s = night_sources(o, {"o1": "e1", "o2": "e1", "o3": "e2", "o4": "e3"})
    assert s["e1"] & s["e2"] and not s["e1"] & s["e3"]
