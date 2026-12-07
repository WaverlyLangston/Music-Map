"""Venue-site process settings: the collection window and paths live here and nowhere else."""
from __future__ import annotations

import os
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/venuesites"
CONFIG = ROOT / "config/venuesites"
CURATED = ROOT / "data/curated/venue_sources.csv"
# private store (descriptions, bios, raw pages); pushed to WaverlyLangston/Music-Map-private from Actions
PRIVATE = Path(os.environ.get("MUSICMAP_PRIVATE", ROOT / "data/events_private")) / "venuesites"

# --- the window: change these two lines for another month -------------------------------------------------------
WINDOW_START = date.fromisoformat(os.environ.get("VENUESITE_START", "2026-12-01"))
WINDOW_END = date.fromisoformat(os.environ.get("VENUESITE_END", "2026-12-31"))
TZ = "America/New_York"
NIGHT_CUTOFF_HOUR = 6          # a start before 06:00 belongs to the previous night

URL_ROLES = ("venue_calendar", "venue_website", "third_party_listing", "social")
STATUSES = ("ok", "blocked", "no_calendar", "needs_browser", "unchecked")

for p in (DATA, CONFIG):
    p.mkdir(parents=True, exist_ok=True)
