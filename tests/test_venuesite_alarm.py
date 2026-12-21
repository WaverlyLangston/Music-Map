"""Run-summary alarm (2026-12-21): zero or below-half in-window shows vs the previous run of the same window."""
import json
from pathlib import Path

from musicmap.venuesite import collect as C


def test_alarm_flags_and_summary(tmp_path, monkeypatch):
    monkeypatch.setattr(C, "RUNS", Path(tmp_path))
    monkeypatch.setattr(C, "RUN_ID", "2")
    (tmp_path / "1").mkdir()
    for v in ("v_a", "v_b", "v_c"):
        (tmp_path / "1" / f"{v}.json").write_text(json.dumps({"in_window": 40, "window": C.WINDOW}))
    mk = lambda k: [{"in_window": True, "date": "2027-01-05", "title": "x"}] * k  # noqa: E731
    fl = {v: C.health(v, mk(k), {}, []) for v, k in (("v_a", 0), ("v_b", 15), ("v_c", 30))}
    assert "alarm_zero 40->0" in fl["v_a"]
    assert "alarm_half 40->15" in fl["v_b"]
    assert not [f for f in fl["v_c"] if f.startswith("alarm")]
    out = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(out))
    hits = C.alarm_summary([{"venue_id": v, "name": v, "health_flags": f} for v, f in fl.items()])
    assert [h["venue_id"] for h in hits] == ["v_a", "v_b"]
    assert "dropped to zero" in out.read_text() and "fell below half" in out.read_text()
