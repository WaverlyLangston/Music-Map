import pandas as pd
import pytest

from musicmap import curated


def test_unknown_action_rejected(tmp_path, monkeypatch):
    (tmp_path / "events.csv").write_text("id,action,event_id,field,value,reason,evidence,decided,by\nw1,delete,e1,,,x,y,2026-12-05,waverly\n")
    monkeypatch.setattr(curated, "CUR", tmp_path)
    with pytest.raises(ValueError):
        curated.read("events")


def test_performer_overrides(tmp_path, monkeypatch):
    (tmp_path / "performers.csv").write_text(
        "id,action,performer_id,field,value,reason,evidence,decided,by\n"
        "w1,set,pf_a,display_name,The A,styled so on their site,site,2026-12-05,waverly\n"
        "w2,hide,pf_b,,,wrong person,site,2026-12-05,waverly\n")
    monkeypatch.setattr(curated, "CUR", tmp_path)
    P = pd.DataFrame({"performer_id": ["pf_a", "pf_b"], "display_name": ["the a", "B"], "display_ok": [True, True]})
    out = curated.apply_performers(P)
    assert out.display_name.tolist() == ["The A", "B"] and out.display_ok.tolist() == [True, False]
    assert P.display_name.tolist() == ["the a", "B"]          # input untouched


def test_new_modules_import():
    import musicmap.core  # noqa: F401
    import musicmap.sources  # noqa: F401
    from musicmap.events.registry import load_all
    assert {"nyc_permitted_events", "nycgovparks_events"} <= set(load_all())
