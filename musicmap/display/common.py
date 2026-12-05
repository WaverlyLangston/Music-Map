"""Shared paths, source-trust tables and small helpers for the display stage."""
from __future__ import annotations

import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEDUPE = ROOT / "data/dedupe"
OBS_GLOB = str(ROOT / "data/collect/observations/*.parquet")
OUT = ROOT / "data/display"
WORK = OUT / "work"            # gitignored scratch
REVIEW = OUT / "review"        # in-session judgements (committed)
DOCS = ROOT / "docs/venues/3-display"

# ------------------------------------------------------------------ source tiers --
# Tier names are what the METHODS doc talks about; weights are per field (see score.py).
TIER = {
    "venue_sites": "site",
    **{s: "curated" for s in ["donyc", "donyc_sitemap", "ohmyrockness", "dice", "dice_browse", "nycjazzrecord",
                              "songkick", "timeout", "nycom", "dodiy", "cityparks_foundation"]},
    "bigapplejazz": "curated_junky",          # directory, but names carry schedule text / "RIP"
    **{s: "reference" for s in ["musicbrainz", "wikipedia"]},
    **{s: "open" for s in ["overture", "osm"]},
    **{s: "civic_gov" for s in ["parks_permit_areas", "parks_structures", "parks_events_archive",
                                "parks_events_upcoming", "library_computer_centers", "queens_library",
                                "nycha_facilities"]},
    **{s: "licence" for s in ["dohmh", "nysla_active", "nysla_pending", "dcwp_issued"]},
    **{s: "licence_hist" for s in ["nysla_inactive", "dcwp_historical", "sidewalk_cafe_hist"]},
    **{s: "org_registry" for s in ["nys_dos_corps", "irs_eo_bmf", "nysca_grants", "dcla_programs", "dcla_cig",
                                   "dcla_orgs"]},
    **{s: "event_permit" for s in ["nyc_permitted_events", "nyc_permitted_events_hist"]},
    **{s: "building" for s in ["dob_jobs_bis", "march_inspections"]},
}
TIER_RANK = ["site", "curated", "reference", "open", "civic_gov", "curated_junky", "licence", "licence_hist",
             "org_registry", "event_permit", "building"]

NYC_AREA = {"212", "646", "332", "718", "347", "929", "917"}
NEAR_AREA = {"516", "914", "201", "551", "973", "862", "631", "934", "845", "908", "732", "848"}
TOLL_FREE = {"800", "833", "844", "855", "866", "877", "888"}

BORO_BY_BIN = {"1": "Manhattan", "2": "Bronx", "3": "Brooklyn", "4": "Queens", "5": "Staten Island"}
CITY_OF_BORO = {"Manhattan": "New York", "Bronx": "Bronx", "Brooklyn": "Brooklyn", "Queens": "Queens",
                "Staten Island": "Staten Island"}

NYC_BOX = (40.45, 40.95, -74.30, -73.65)


def in_nyc(lat, lon) -> bool:
    return lat is not None and lon is not None and not (isinstance(lat, float) and math.isnan(lat)) and \
        NYC_BOX[0] <= lat <= NYC_BOX[1] and NYC_BOX[2] <= lon <= NYC_BOX[3]


def hav(a_lat, a_lon, b_lat, b_lon):
    if any(x is None or (isinstance(x, float) and math.isnan(x)) for x in (a_lat, a_lon, b_lat, b_lon)):
        return None
    p = math.pi / 180
    d = 0.5 - math.cos((b_lat - a_lat) * p) / 2 + math.cos(a_lat * p) * math.cos(b_lat * p) * \
        (1 - math.cos((b_lon - a_lon) * p)) / 2
    return 12742000 * math.asin(math.sqrt(max(d, 0)))


def wilson(k: int, n: int, z: float = 1.96):
    if n == 0:
        return (float("nan"),) * 3
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, max(0.0, c - h), min(1.0, c + h)


def fmt_phone(e164: str | None) -> str | None:
    if not e164 or not re.fullmatch(r"\+1\d{10}", e164):
        return None
    d = e164[2:]
    return f"({d[:3]}) {d[3:6]}-{d[6:]}"


def clip(s, n=200):
    s = "" if s is None else str(s)
    return s if len(s) <= n else s[: n - 1] + "…"
