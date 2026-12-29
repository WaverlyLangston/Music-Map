"""The one date window every pipeline collects and publishes (rule G8).

Set in config/window.json ({"start": "YYYY-MM-DD", "end": "YYYY-MM-DD"}, both inclusive). For a one-off run without
editing the file, set MUSICMAP_START and MUSICMAP_END (the older VENUESITE_START / VENUESITE_END still work).
December 2026: start 2026-12-01, end 2026-12-31 (how to reproduce it: data/archive/december-2026/README.md).
"""
from __future__ import annotations

import json
import os
from datetime import date, timedelta
from pathlib import Path

FILE = Path(__file__).resolve().parent.parent / "config/window.json"


def _load() -> tuple[date, date]:
    cfg = json.loads(FILE.read_text())
    s = os.environ.get("MUSICMAP_START") or os.environ.get("VENUESITE_START") or cfg["start"]
    e = os.environ.get("MUSICMAP_END") or os.environ.get("VENUESITE_END") or cfg["end"]
    a, b = date.fromisoformat(s), date.fromisoformat(e)
    if b < a:
        raise ValueError(f"window ends before it starts: {a} .. {b}")
    return a, b


START, END = _load()


def contains(d: date) -> bool:
    return START <= d <= END


def days() -> list[date]:
    return [START + timedelta(days=i) for i in range((END - START).days + 1)]


def months() -> list[tuple[int, int]]:
    """(year, month) of every month the window touches."""
    out, d = [], START.replace(day=1)
    while d <= END:
        out.append((d.year, d.month))
        d = (d.replace(day=28) + timedelta(days=4)).replace(day=1)
    return out


def label() -> str:
    """'2026-12' for one whole month, else '2027-01_2027-02'."""
    m = [f"{y}-{mo:02d}" for y, mo in months()]
    return m[0] if len(m) == 1 else f"{m[0]}_{m[-1]}"


_WD = {"mon": 0, "tue": 1, "wed": 2, "thu": 3, "fri": 4, "sat": 5, "sun": 6}


def year_for(month: int, day: int, weekday: str | None = None) -> int:
    """The year of a date printed without one ("Fri Jan 15"). The window can span New Year, so its first year is not
    always right: a year whose date falls on the printed weekday wins; then a date inside the window; then the one
    nearest to the window (November before a window starting December 27 is the past one)."""
    c = []
    for y in range(START.year - 1, END.year + 1):
        try:
            c.append(date(y, month, day))
        except ValueError:      # February 29
            continue
    if not c:
        return START.year
    wd = _WD.get((weekday or "")[:3].lower())
    fit = [d for d in c if wd is not None and d.weekday() == wd] or c
    gap = lambda d: 0 if contains(d) else min(abs((d - START).days), abs((d - END).days))
    return min(fit, key=gap).year
