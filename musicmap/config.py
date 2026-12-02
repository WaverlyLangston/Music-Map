"""Shared settings for the venue pipeline (collect -> dedupe -> display)."""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(os.environ.get("MUSICMAP_DATA", ROOT / "data"))
RAW = Path(os.environ.get("MUSICMAP_RAW", DATA / "raw"))  # local/Actions-cache raw pages; never committed

USER_AGENT = (
    "MusicMapPilotBot/0.1 (+https://github.com/WaverlyLangston/Music-Map; "
    "non-commercial pilot, respects robots.txt)"
)
DEFAULT_MIN_INTERVAL_S = float(os.environ.get("MUSICMAP_MIN_INTERVAL", "2.0"))

for p in (DATA, RAW):
    p.mkdir(parents=True, exist_ok=True)
