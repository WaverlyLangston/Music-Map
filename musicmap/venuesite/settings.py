"""Venue-site process settings: paths live here; the window comes from config/window.json."""
from __future__ import annotations

import os
from pathlib import Path

from .. import window

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/venuesites"
CONFIG = ROOT / "config/venuesites"
CURATED = ROOT / "data/curated/venue_sources.csv"
# private store (descriptions, bios, raw pages); pushed to WaverlyLangston/Music-Map-private from Actions
PRIVATE = Path(os.environ.get("MUSICMAP_PRIVATE", ROOT / "data/events_private")) / "venuesites"

# --- the window: one setting for every pipeline, config/window.json (musicmap/window.py) -----------------------
WINDOW_START, WINDOW_END = window.START, window.END
TZ = "America/New_York"
NIGHT_CUTOFF_HOUR = 6          # a start before 06:00 belongs to the previous night

URL_ROLES = ("venue_calendar", "venue_website", "third_party_listing", "social")
STATUSES = ("ok", "blocked", "no_calendar", "needs_browser", "unchecked")

for p in (DATA, CONFIG):
    p.mkdir(parents=True, exist_ok=True)
