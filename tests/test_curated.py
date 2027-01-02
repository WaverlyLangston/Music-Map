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


def test_show_puts_a_held_event_back_and_needs_its_basics(tmp_path, monkeypatch):
    import pandas as pd
    import pytest
    monkeypatch.setattr(curated, "CUR", tmp_path)
    monkeypatch.setattr(curated, "EVD", tmp_path / "e.parquet")
    def run(name):
        pd.DataFrame([{"event_id": "e1", "name": name, "performers": "A", "date": "2027-01-09", "venue_name": "V",
                       "displayable": False, "not_displayable_reasons": '["missing:name"]'}]).to_parquet(tmp_path / "e.parquet")
        curated.apply_events()
        return pd.read_parquet(tmp_path / "e.parquet").iloc[0]
    head = "id,action,event_id,field,value,reason,evidence,decided,by\n"
    (tmp_path / "events.csv").write_text(head + "c1,show,e1,,,r,e,d,claude\n")
    with pytest.raises(ValueError):
        run(None)
    r = run("Title")
    assert r.displayable and r.not_displayable_reasons == "[]"
