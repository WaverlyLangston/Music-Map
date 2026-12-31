"""Fast checks that the event pipeline (collect -> dedupe -> display) imports and its key rules behave.
Run: python -m pytest -q tests"""
import importlib

MODULES = [
    "musicmap.eventscope",
    "musicmap.events.schema", "musicmap.events.registry", "musicmap.events.collectors", "musicmap.events.ld",
    "musicmap.events.images", "musicmap.events.geo", "musicmap.events.summary", "musicmap.events.probe",
    "musicmap.eventdedupe.norm", "musicmap.eventdedupe.prep", "musicmap.eventdedupe.perfkeys",
    "musicmap.eventdedupe.pairs", "musicmap.eventdedupe.calibrate", "musicmap.eventdedupe.cluster",
    "musicmap.eventdedupe.merge", "musicmap.eventdedupe.review", "musicmap.eventdedupe.audit", "musicmap.eventdedupe.db",
    "musicmap.eventdisplay.common", "musicmap.eventdisplay.text", "musicmap.eventdisplay.linkinfo",
    "musicmap.eventdisplay.signals", "musicmap.eventdisplay.fit", "musicmap.eventdisplay.build",
    "musicmap.eventdisplay.targets", "musicmap.eventdisplay.actions", "musicmap.eventdisplay.calibrate",
    "musicmap.eventdisplay.review", "musicmap.eventdisplay.audit", "musicmap.eventdisplay.report",
]


def test_imports():
    for m in MODULES:
        importlib.import_module(m)


def test_event_collectors_registered():
    from musicmap.events.registry import load_all
    assert len(load_all()) >= 20


def test_rules_have_ids():
    from musicmap.eventscope import RULES
    assert {"M2", "M5", "M7", "M8"} <= set(RULES)


def test_m7_outside_nyc():
    from musicmap.eventscope import away_from_nyc
    assert away_from_nyc("Hoboken") == "Hoboken"
    assert away_from_nyc("Brooklyn") is None
    assert away_from_nyc("Washington Heights") is None
    assert away_from_nyc(None, 52.52, 13.40).startswith("coordinates")       # Berlin
    assert away_from_nyc(None, 40.72, -73.99) is None                         # Lower East Side
    assert away_from_nyc(None, text="Live at The Stone Pony in Asbury Park, Sat Dec 5", source="donyc") == "Asbury Park"


def test_m8_grey_areas():
    from musicmap.eventscope import grey_area
    assert grey_area("The Nutcracker") == "nutcracker"
    assert grey_area("Nine Lessons & Carols") is not None
    assert grey_area("Pan-American Nutcracker Suite: Big Band") is None      # a jazz take is a concert
    assert grey_area("Live at the Opera House") is None


def test_m2_karaoke_dropped_at_collection():
    from musicmap.events.schema import scope_tag
    r = scope_tag("Live band karaoke night", None, None, 0, True)      # tagged since 2026-12-30, no longer dropped (FT1)
    assert r["scope"] == "borderline" and r["old_drop"] == "always_out:karaoke" and r["tags"][0]["where"] == "title"
    assert scope_tag("Jazz trio at the bar", None, None, 1, True)["scope"] == "keep"


def test_billing_order_roles():
    from musicmap.events.schema import assign_roles
    r = assign_roles([{"name": "A"}, {"name": "B"}, {"name": "C"}])
    assert [p["role"] for p in r] == ["headliner", "support", "opener"]


def test_jsonld_times_to_new_york_night():
    from musicmap.eventdisplay.linkinfo import local_dt, night_of
    assert local_dt("2026-12-05T04:00:00Z") == ("2026-12-04", "23:00")
    assert night_of("2026-12-06T01:30:00-05:00") == "2026-12-05"
