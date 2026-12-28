import pandas as pd

from musicmap.eventdisplay.fit import comedy_names


def test_one_comedy_mention_does_not_make_a_musician_a_comedian():
    obs = pd.DataFrame([("a", "Improv Nights: Derek Bailey", "[\"comedy\"]"), ("b", "Nate Wooley", "[]"), ("c", "Nate Wooley Quartet", "[]"),
                        ("d", "Katt Williams", "[\"comedy\"]")], columns=["obs_id", "title", "exclusion_signals"]).assign(category_raw=None, genre_raw=None, tags_raw=None)
    perf = pd.DataFrame([("a", "Nate Wooley"), ("b", "Nate Wooley"), ("c", "Nate Wooley"), ("d", "Katt Williams")], columns=["obs_id", "name_raw"])
    n = comedy_names(obs, perf)
    assert "kattwilliams" in n and "natewooley" not in n
