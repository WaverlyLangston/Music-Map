#!/usr/bin/env python3
"""Export the web app's small data files from the linking stage's map points.

Writes app/public/data/app/{events,venues,performers,search}.json as described in docs/app/data-contract.md.

    python scripts/export_app_data.py              # events from the 1st of the current month (America/New_York)
    python scripts/export_app_data.py --all        # every event in the map points
    python scripts/export_app_data.py --from 2026-12-06

Times: the source gives '8 pm', '7:30 pm', '12 am'. They become 24 h 'HH:MM'. The source `date` is the *night* of
the show (the event pipeline files after-midnight starts — before 6 am — under the evening before, see
musicmap/eventdisplay/linkinfo.py:night_of), so a start before 06:00 gets `startAt` on the next calendar day. Starts
from 6 am on are on `date` itself (e.g. GatherNYC's 11 am Sunday concerts).
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
import unicodedata
from datetime import date as Date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
TZ = "America/New_York"
EARLY_MORNING_CUTOFF = "06:00"  # starts before this belong to the night of `date`

# ---------------------------------------------------------------------------------------------------------------------
# pure helpers (tested in tests/test_export_app_data.py)

_TIME_RE = re.compile(r"^\s*(\d{1,2})(?::(\d{2}))?\s*([ap])\.?\s*m\.?\s*$", re.I)


def parse_time(v) -> str | None:
    """'8 pm' -> '20:00', '7:30 pm' -> '19:30', '12 am' -> '00:00', '12 pm' -> '12:00'; already-24h '20:15' kept;
    anything else -> None."""
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return None
    s = str(v).strip().lower()
    if not s:
        return None
    m = _TIME_RE.match(s)
    if m:
        h, mi, ap = int(m.group(1)), int(m.group(2) or 0), m.group(3)
        if not (1 <= h <= 12 and 0 <= mi < 60):
            return None
        h = h % 12 + (12 if ap == "p" else 0)
        return f"{h:02d}:{mi:02d}"
    m = re.match(r"^(\d{1,2}):(\d{2})$", s)
    if m and int(m.group(1)) < 24 and int(m.group(2)) < 60:
        return f"{int(m.group(1)):02d}:{m.group(2)}"
    return None


def start_at(date: str, start: str | None, doors: str | None) -> str | None:
    """Local wall-clock datetime of the start (else doors) on the real calendar day: before 06:00 is the next day."""
    t = start or doors
    if not t or not date:
        return None
    d = Date.fromisoformat(date)
    if t < EARLY_MORNING_CUTOFF:
        d += timedelta(days=1)
    return f"{d.isoformat()}T{t}"


def fold(s) -> str:
    """Lower-case, accents folded, '&'/'+' -> 'and', punctuation to spaces, single spaces."""
    s = unicodedata.normalize("NFKD", str(s or ""))
    s = "".join(ch for ch in s if not unicodedata.combining(ch)).lower()
    s = s.replace("&", " and ").replace("+", " and ").replace("’", "'").replace("'", "")
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _core(s: str) -> str:
    """fold() without a leading 'the'."""
    f = fold(s)
    return f[4:] if f.startswith("the ") else f


# words allowed between performer names in an event name that is "just the performer names"
_JOINERS = {"with", "and", "featuring", "feat", "ft", "w", "x", "plus", "vs", "the", "b2b", "special", "guest",
            "guests", "s"}


def is_just_performers(name, performers: list[str]) -> bool:
    """True when the event name is the performer names, a subset of them, or a concatenation of them
    ('Jon Madof Trio with Yoshie Fruchter, Nate Rappaport'; 'Birdland Big Band' vs 'The Birdland Big Band')."""
    n = _core(name)
    if not n:
        return True
    names = sorted({_core(p) for p in performers if _core(p)}, key=len, reverse=True)
    if not names:
        return False
    rest = f" {n} "
    hit = False
    for p in names:
        pat = f" {p} "
        if pat in rest:
            rest = rest.replace(pat, " ")
            hit = True
    if not hit:
        return False
    return all(w in _JOINERS for w in rest.split())


def split_performers(v) -> list[str]:
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return []
    return [p.strip() for p in str(v).split(" · ") if p.strip()]


def parse_cards(v) -> list[dict]:
    """performer_cards is JSON with literal NaN values; parse tolerantly."""
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return []
    s = str(v).strip()
    if not s:
        return []
    try:
        out = json.loads(s)  # json accepts NaN by default
    except ValueError:
        try:
            out = json.loads(re.sub(r"\bNaN\b", "null", s))
        except ValueError:
            return []
    return [c for c in out if isinstance(c, dict)] if isinstance(out, list) else []


def clean(v):
    """NaN/blank -> None; strings stripped."""
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return None
    if isinstance(v, str):
        v = v.strip()
        return v or None
    return v


def url(v) -> str | None:
    v = clean(v)
    if not v:
        return None
    return v if re.match(r"^https?://", v, re.I) else "https://" + v


def month_start_ny(now: datetime | None = None) -> str:
    now = now or datetime.now(timezone.utc)
    return now.astimezone(ZoneInfo(TZ)).date().replace(day=1).isoformat()


# ---------------------------------------------------------------------------------------------------------------------

def build(points, performers_df, aliases_df, date_from: str | None) -> dict:
    core_perf = {}
    for r in performers_df.to_dict("records"):
        links = {}
        for key, col in (("website", "website_url"), ("bandcamp", "bandcamp_url"), ("spotify", "spotify_url"),
                         ("youtube", "youtube_url"), ("apple_music", "apple_music_url"),
                         ("soundcloud", "soundcloud_url"), ("tidal", "tidal_url"), ("deezer", "deezer_url"),
                         ("audiomack", "audiomack_url")):
            u = url(r.get(col))
            if u:
                links[key] = u
        core_perf[r["performer_id"]] = {"name": clean(r.get("display_name")), "links": links}

    rows = points.to_dict("records")
    rows = [r for r in rows if (clean(r.get("status")) or "").lower() not in ("cancelled", "canceled", "postponed")]
    if date_from:
        rows = [r for r in rows if str(r["date"]) >= date_from]
    rows.sort(key=lambda r: (str(r["date"]), r["event_id"]))

    events, used_perf, venues = [], set(), {}
    search = []
    for r in rows:
        perfs = split_performers(r.get("performers"))
        by_name = {}
        for c in parse_cards(r.get("performer_cards")):
            pid, nm = clean(c.get("performer_id")), clean(c.get("name"))
            if pid and nm and pid in core_perf:
                by_name[fold(nm)] = pid
        pids = [by_name.get(fold(p)) for p in perfs]
        used_perf.update(p for p in pids if p)
        start, doors = parse_time(r.get("start")), parse_time(r.get("doors"))
        name = clean(r.get("event_name"))
        if name and is_just_performers(name, perfs):
            name = None
        ev = {
            "id": r["event_id"], "v": r["venue_id"], "name": name, "performers": perfs, "pids": pids,
            "date": str(r["date"]), "start": start, "doors": doors,
            "startAt": start_at(str(r["date"]), start, doors),
            "price": clean(r.get("price")), "ticket": url(r.get("ticket_url")), "info": url(r.get("info_url")),
            "soldOut": (clean(r.get("status")) or "").lower() == "sold out",
        }
        events.append(ev)
        vid = r["venue_id"]
        if vid not in venues:
            venues[vid] = {"id": vid, "name": clean(r.get("venue_name")), "address": clean(r.get("venue_address")),
                           "borough": clean(r.get("borough")), "lat": round(float(r["lat"]), 6),
                           "lon": round(float(r["lon"]), 6), "website": url(r.get("venue_website")), "aliases": []}
        text = " ".join(x for x in [r.get("venue_name"), clean(r.get("event_name")), " ".join(perfs)] if x)
        search.append({"id": ev["id"], "t": fold(text)})

    if aliases_df is not None and len(aliases_df):
        for a in aliases_df.to_dict("records"):
            if (clean(a.get("status")) or "confirmed") != "confirmed":
                continue
            v = venues.get(a.get("venue_id"))
            nm = clean(a.get("name_raw"))
            if v and nm and nm not in v["aliases"] and nm != v["name"]:
                v["aliases"].append(nm)
        for ev, s in zip(events, search):  # aliases are searchable too
            al = venues[ev["v"]]["aliases"]
            if al:
                s["t"] = fold(s["t"] + " " + " ".join(al))

    dates = [e["date"] for e in events]
    meta = {"generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "tz": TZ,
            "range": {"from": date_from or (min(dates) if dates else None), "to": max(dates) if dates else None}}
    return {
        "events": {**meta, "events": events},
        "venues": sorted(venues.values(), key=lambda v: v["id"]),
        "performers": {k: core_perf[k] for k in sorted(used_perf)},
        "search": search,
    }


def main(argv=None) -> int:
    import pandas as pd

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--all", action="store_true", help="export every event, whatever its date")
    g.add_argument("--from", dest="date_from", help="first date to export (YYYY-MM-DD)")
    ap.add_argument("--out", default=str(ROOT / "app/public/data/app"))
    a = ap.parse_args(argv)
    date_from = None if a.all else (a.date_from or month_start_ny())

    pts = pd.read_parquet(ROOT / "data/linking/event_points.parquet")
    perf = pd.read_parquet(ROOT / "data/core/performers.parquet")
    ap_path = ROOT / "data/core/venue_aliases.parquet"
    aliases = pd.read_parquet(ap_path) if ap_path.exists() else None
    out = build(pts, perf, aliases, date_from)

    od = Path(a.out)
    od.mkdir(parents=True, exist_ok=True)
    for k, v in out.items():
        (od / f"{k}.json").write_text(json.dumps(v, ensure_ascii=False, separators=(",", ":"), allow_nan=False),
                                      encoding="utf-8")
    ev = out["events"]["events"]
    print(f"app data: {len(ev)} events ({out['events']['range']['from']} .. {out['events']['range']['to']}), "
          f"{len(out['venues'])} venues, {len(out['performers'])} performers, "
          f"{sum(e['name'] is None for e in ev)} names nulled -> {od}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
