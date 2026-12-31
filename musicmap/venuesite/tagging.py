"""Venue readers tag, they don't filter (rule FT3, Waverly 2026-12-30).

A reader that knows a listing is not music (its config's title rule, the site's own genre) calls `set_aside(item, by,
match)`. The tag travels in extras.filter_tags to the event tables, and musicmap/eventdisplay/filters.py acts on it.
`untagged(df)` gives the listings the reader stands behind: counts, alarms and acceptance checks are about those.
"""
from __future__ import annotations


def set_aside(it: dict, by: str, match: str | None = None) -> dict:
    ex = it.get("extras") or {}
    t = {"rule": "VF", "tag": by, "where": "venue_reader", "verdict": "drop", "match": (str(match).strip()[:120] or None) if match else None}
    it["extras"] = {**ex, "filter_tags": (ex.get("filter_tags") or []) + [t]}
    return it


def is_tagged(it: dict) -> bool:
    return any(t.get("verdict") == "drop" for t in (it.get("extras") or {}).get("filter_tags") or [])


def obs_tagged(o) -> bool:
    """Same question for a stored observation (extras is JSON text)."""
    ex = o.get("extras") if isinstance(o, dict) else o
    if not isinstance(ex, str) or '"filter_tags"' not in ex:
        return False
    import json
    return is_tagged({"extras": json.loads(ex)})


def untagged(df):
    if not len(df) or "extras" not in df.columns:
        return df
    return df[[not obs_tagged(x) for x in df["extras"]]]
