"""The fixtures were saved in December 2026, so tests run with that window, whatever config/window.json says."""
import os

os.environ.setdefault("MUSICMAP_START", "2026-12-01")
os.environ.setdefault("MUSICMAP_END", "2026-12-31")
