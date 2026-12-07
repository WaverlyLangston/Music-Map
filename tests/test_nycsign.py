"""NYC street-sign abbreviations used for the map's street labels and walking directions."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts" / "app_assets"))
from nycsign import sign  # noqa: E402

CASES = {
    "East 4th Street": "E 4 St",
    "Fourth Avenue": "4 Av",
    "Lafayette Street": "Lafayette St",
    "West 57th Street": "W 57 St",
    "East Broadway": "E Broadway",
    "Broadway": "Broadway",
    "West Street": "West St",
    "South Street": "South St",
    "West End Avenue": "West End Av",
    "Central Park West": "Central Park W",
    "Avenue A": "Av A",
    "Avenue of the Americas": "Av of the Americas",
    "Saint Marks Place": "St Marks Pl",
    "Frederick Douglass Boulevard": "Frederick Douglass Blvd",
    "Twenty-Third Street": "23 St",
    "Eighth Avenue": "8 Av",
    "Grand Concourse": "Grand Concourse",
    "North Conduit Avenue": "N Conduit Av",
    "Bowery": "Bowery",
}


def test_sign_cases():
    for name, want in CASES.items():
        assert sign(name) == want, (name, sign(name), want)


def test_sign_empty():
    assert sign(None) is None
    assert sign("") == ""
