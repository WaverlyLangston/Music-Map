"""Custom per-venue parsers -- only for venues no platform parser covers.

Register as PARSERS[venue_id] = fn(fetcher, url, html) -> list[RawEvent].
Keep these small; when two venues share a layout, promote it to platforms.py.
"""
from __future__ import annotations

PARSERS: dict = {}
