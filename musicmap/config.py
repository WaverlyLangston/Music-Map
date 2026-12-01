"""Pilot-wide settings. Everything that defines the pilot lives here."""
from __future__ import annotations

import os
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(os.environ.get("MUSICMAP_DATA", ROOT / "data"))
RAW = Path(os.environ.get("MUSICMAP_RAW", DATA / "raw"))  # raw fetch cache (raw-cache branch)
REF = DATA / "reference"      # reference datasets (SLA, OSM, Overture, DOHMH, ZCTA)
LEADS = DATA / "leads"        # venue leads per event source
DB_PATH = DATA / "musicmap.duckdb"
WEB_DATA = ROOT / "web" / "data"

PILOT_ZCTAS = ("10002", "10003", "10009")
BUFFER_M = 2500               # walking grid buffer around the pilot ZCTAs
MAX_WALK_MIN = 30
H3_RES = 9

TZ = ZoneInfo("America/New_York")
EVENT_DAY_START_HOUR = 6      # event "day" runs 06:00 -> 06:00 local

# Rough bounding box of the pilot ZCTAs (lon/lat); exact polygons come from MODZCTA.
PILOT_BBOX = (-74.0015, 40.7055, -73.9700, 40.7400)

USER_AGENT = (
    "MusicMapPilotBot/0.1 (+https://github.com/WaverlyLangston/Music-Map; "
    "non-commercial pilot, respects robots.txt)"
)
DEFAULT_MIN_INTERVAL_S = float(os.environ.get("MUSICMAP_MIN_INTERVAL", "2.0"))

# Optional keys. The pipeline runs without them.
TICKETMASTER_KEY = os.environ.get("TICKETMASTER_API_KEY") or None
LLM_API_KEY = os.environ.get("ANTHROPIC_API_KEY") or None

for p in (DATA, RAW, REF, LEADS, WEB_DATA):
    p.mkdir(parents=True, exist_ok=True)
