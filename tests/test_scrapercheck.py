"""scrapercheck.score on a tiny made-up venue: matching, field outcomes, config filters, window and expiry."""
import json

import pandas as pd
import pytest
import yaml

from scrapercheck import score as S

CID = "v_test00000000"


def _row(**kw):
    base = {"in_window": True, "extras": "{}", "run_id": "r1", "fetched_at": "2026-12-14T01:00:00+00:00",
            "date": "2026-12-16", "start_local": "20:00", "doors_local": None, "title": "Band A", "title_raw": "Band A",
            "event_name": "Band A", "performers": json.dumps([{"name": "Band A", "order": 0}]), "price_min": 10.0,
            "price_max": 15.0, "free": False, "price_raw": "$10/$15", "ticket_url": "https://t.example/a?utm_source=x",
            "event_url": "https://v.example/a", "status": "scheduled", "age_restriction": None, "room": None}
    base.update(kw)
    return base


@pytest.fixture
def venue(tmp_path, monkeypatch):
    for d in ("samples", "obs", "cfg"):
        (tmp_path / d).mkdir()
    monkeypatch.setattr(S, "SAMPLES", tmp_path / "samples")
    monkeypatch.setattr(S, "OBS", tmp_path / "obs")
    monkeypatch.setattr(S, "CONFIGS", tmp_path / "cfg")
    rows = [_row(), _row(start_local="22:00", title="Late Set", title_raw="Late Set", event_name="Late Set",
                         performers=None, doors_local="21:30")]
    pd.DataFrame(rows).to_parquet(tmp_path / "obs" / f"{CID}.parquet")
    (tmp_path / "cfg" / f"{CID}.yaml").write_text(yaml.safe_dump(
        {"status": "accepted", "sources": [{"adapter": "x", "exclude_title_all": r"\bkaraoke\b"}]}))
    sample = {"collector": CID, "name": "Test Venue", "checked_at": "2026-12-14T02:00:00Z",
              "nights": [{"date": "2026-12-16", "room": None}],
              "events": [
                  {"date": "2026-12-16", "starts": ["20:00"], "event_name": "Band A", "title_raw": "Band A",
                   "performers": ["Band A"], "performers_from": "lineup",
                   "price": {"free": False, "min": 10, "max": 15}, "ticket_url": "https://t.example/a",
                   "doors": "19:30", "status": "scheduled"},
                  {"date": "2026-12-17", "starts": ["21:00"], "event_name": "Karaoke Night"},   # config drops it
                  {"date": "2026-12-18", "starts": ["21:00"], "event_name": "Missing Show"},
                  {"date": "2027-01-02", "starts": ["21:00"], "event_name": "After the window"},
                  {"date": "2026-12-10", "starts": ["21:00"], "event_name": "Already passed"},
              ]}
    p = tmp_path / "samples" / f"{CID}.yaml"
    p.write_text(yaml.safe_dump(sample, allow_unicode=True))
    return p


def test_scores_fields_and_filters(venue):
    vr = S.score_collector(venue, "2026-12-14")
    assert vr.status == "ok"
    assert vr.skipped_past == 1 and vr.skipped_window == 1
    assert vr.skipped_excluded == ["2026-12-17 Karaoke Night"]
    first, missing = vr.slots
    assert first["found"] and not missing["found"]
    out = {r["field"]: r["outcome"] for r in first["results"]}
    assert out["ticket_url"] == "match"        # tracking parameters ignored
    assert out["price"] == "match" and out["performers"] == "match" and out["start"] == "match"
    assert out["doors"] == "missing"
    assert [e["title"] for e in vr.extra_events] == ["Late Set"]   # on a complete night, not in the sample


def test_expired_and_render(venue):
    assert S.score_collector(venue, "2026-12-31").status == "expired"
    md = S.render([S.score_collector(venue, "2026-12-14")], "2026-12-14")
    assert "Test Venue" in md and "show not in scraper output" in md


def test_title_only_performers_are_not_counted(venue):
    ev = {"performers": ["Band A"], "performers_from": "title"}
    r = S.cmp_performers(ev, {"performers": None})
    assert r.outcome == "by_design"
