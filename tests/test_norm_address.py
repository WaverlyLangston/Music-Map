"""Address normalizer: unit keywords need a word boundary (linking Step 0, 2026-12-04)."""
import pytest

from musicmap.dedupe import norm as N


@pytest.mark.parametrize("raw,street", [
    ("Steinway St", "steinway st"),
    ("Steinway Street", "steinway st"),
    ("Flatbush Ave", "flatbush ave"),
    ("Flushing Avenue", "flushing ave"),
    ("Sterling Pl", "sterling pl"),
    ("Stewart Ave", "stewart ave"),
    ("Florence Ave", "florence ave"),
    ("Storey Ave", "storey ave"),
    ("Spaceship Way", "spaceship way"),
    ("Roomer Rd", "roomer rd"),
    ("Unity Pl", "unity pl"),
    ("Apthorp Ln", "apthorp ln"),
    ("W 4th St", "w 4 st"),
])
def test_street_names_survive(raw, street):
    assert N.norm_street(raw) == street


@pytest.mark.parametrize("raw,hn,street,unit", [
    ("123 Steinway St", "123", "steinway st", None),
    ("624 Flatbush Ave", "624", "flatbush ave", None),
    ("10 Main St Apt 2", "10", "main st", "apt 2"),
    ("10 Main St Fl 3", "10", "main st", "fl 3"),
    ("10 Main St Fl3", "10", "main st", "fl 3"),
    ("10 Main St #4B", "10", "main st", "unit 4b"),
    ("10 Main St, Ste 200", "10", "main st", "ste 200"),
    ("10 Main St Ste. 200", "10", "main st", "ste 200"),
    ("10 Main St Suite #5", "10", "main st", "suite 5"),
    ("34- 61 Junction Blvd, Store #1", "34-61", "junction blvd", "store 1"),
    ("85 Flushing Ave Unit 7", "85", "flushing ave", "unit 7"),
])
def test_parse_addr_units(raw, hn, street, unit):
    h, s, u = N.parse_addr(raw)
    assert (h, s, u) == (hn, street, unit)


@pytest.mark.parametrize("raw,hn,street", [
    ("37-01 Bowne St Flushing", "37-01", "bowne st"),
    ("108-10 72nd Ave Ground Floor", "108-10", "72 ave"),
    ("200 Park Ave S", "200", "park ave s"),
    ("85 Ave A", "85", "ave a"),
    ("66 St Marks Pl", "66", "st marks pl"),
    ("1 United Nations Plz", "1", "united nations plz"),
    ("520 W 27th St 2nd Floor", "520", "w 27 st"),
    ("100 E 4th St", "100", "e 4 st"),
])
def test_parse_addr_locality_and_floor(raw, hn, street):
    h, s, _ = N.parse_addr(raw)
    assert (h, s) == (hn, street)


@pytest.mark.parametrize("raw,street", [("2 W Loop Rd", "w loop rd"), ("40-00 Main St Flushing NY", "main st"),
                                        ("5 Roosevelt Ave Jackson Heights", "roosevelt ave")])
def test_trim_only_localities(raw, street):
    assert N.parse_addr(raw)[1] == street
