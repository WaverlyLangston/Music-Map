"""Fast checks that the venue pipeline imports and its key parsers behave. Run: python -m pytest -q tests"""
import importlib

MODULES = [
    "musicmap.config", "musicmap.fetch", "musicmap.parsers",
    "musicmap.collect.registry", "musicmap.collect.schema", "musicmap.collect.gov", "musicmap.collect.opendata",
    "musicmap.collect.listings", "musicmap.collect.sites", "musicmap.collect.geo", "musicmap.collect.summary",
    "musicmap.dedupe.norm", "musicmap.dedupe.prep", "musicmap.dedupe.keys", "musicmap.dedupe.pairs",
    "musicmap.dedupe.cluster", "musicmap.dedupe.merge",
    "musicmap.display.addr", "musicmap.display.names", "musicmap.display.score", "musicmap.display.sitecheck",
    "musicmap.display.build", "musicmap.display.review", "musicmap.display.audit", "musicmap.display.vetting",
]


def test_imports():
    for m in MODULES:
        importlib.import_module(m)


def test_collectors_registered():
    from musicmap.collect.registry import load_all
    assert len(load_all()) >= 40


def test_address_parse_keeps_street_names():
    from musicmap.display.addr import parse
    assert parse("32-46, STEINWAY STREET") == ("32-46", "steinway st")   # dedupe norm turns this into "st"
    assert parse("954 Flatbush Ave") == ("954", "flatbush ave")
    assert parse("12301 Roosevelt Ave Flushing") == ("12301", "roosevelt ave")
    assert parse("15 STREET between 6 AVENUE and 5 AVENUE") == ("", "")


def test_name_style():
    from musicmap.display import names as NM
    assert NM.style("THE RIVER CAFE", True, True) == "The River Cafe"
    assert NM.style("Classic Stage Company", False, False) == "Classic Stage Company"
    assert NM.style("DIY KTV", False, False) == "DIY KTV"
    assert NM.clean("LEASH,THE")[0].lower() == "the leash"
    assert not NM.looks_like_person("Shea Stadium")


def test_phone_norm():
    from musicmap.dedupe.norm import norm_phone
    assert norm_phone("(212) 555-0100") is None          # 555 numbers are fake
    assert norm_phone("212-475-8592") == "+12124758592"
