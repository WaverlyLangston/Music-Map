"""What a rebuild takes off the map and why, before it is published (rule PB1, 2026-12-31).

    python scripts/compare_map.py [git ref of the live version, default origin/main]

Compares the new app file with the live one: shows from today on that are gone (no show at that venue, night and time any more),
each with the reason the pipeline gives. Writes docs/quality/lost-shows.csv and prints it. run_linking.sh runs it last.
Every line needs an answer before going live: a real loss gets a rule, a proper removal (cancelled, moved, listed twice) is fine.
"""
from __future__ import annotations

import csv
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
APP = "app/public/data/app/app.json"
COLS = ["date", "start", "venue", "name", "performers", "why", "also_that_night"]


def lost(old: dict, new: dict, today: str, reasons: dict[str, str]) -> list[dict]:
    def slot(e):
        return e["v"], e["date"], e.get("startAt")
    def label(e):
        s = e.get("show") or {}
        return f"{s.get('time') or 'no time'} {s.get('performers') or s.get('name') or ''}".strip()
    ids, slots, night = {e["id"] for e in new["events"]}, {slot(e) for e in new["events"]}, {}
    for e in new["events"]:
        night.setdefault((e["v"], e["date"]), []).append(label(e))
    names = {v["id"]: v["name"] for v in old["venues"]}
    out = []
    for e in old["events"]:
        if e["date"] < today or e["id"] in ids or slot(e) in slots:
            continue
        s = e.get("show") or {}
        out.append(dict(date=e["date"], start=s.get("time") or "", venue=names.get(e["v"], e["v"]), name=s.get("name") or "",
                        performers=s.get("performers") or "", why=reasons.get(e["id"], "not in this build (listing gone, or matched into another show)"),
                        also_that_night="; ".join(night.get((e["v"], e["date"]), [])[:4])))
    return sorted(out, key=lambda r: (r["date"], r["venue"], r["start"]))


def reasons() -> dict[str, str]:
    d = pd.read_parquet(ROOT / "data/eventdisplay/event_display.parquet", columns=["event_id", "displayable", "not_displayable_reasons", "event_kind"])
    out = {r.event_id: ("held: " + r.not_displayable_reasons if not r.displayable else
                        "a festival or series container" if r.event_kind != "performance" else "shown, but not placed on a venue") for r in d.itertuples()}
    f = ROOT / "data/linking/review/superseded_by_venue_site.csv"
    if f.exists():
        out.update({e: "the venue's own listing of that show stands in its place" for e in pd.read_csv(f).event_id})
    return out


def main(ref: str = "origin/main"):
    r = subprocess.run(["git", "show", f"{ref}:{APP}"], cwd=ROOT, capture_output=True)
    if r.returncode:
        print(f"compare_map: no live version at {ref}, nothing compared")
        return
    old, new = json.loads(r.stdout), json.loads((ROOT / APP).read_text())
    today = datetime.now(ZoneInfo("America/New_York")).date().isoformat()
    rows = lost(old, new, today, reasons())
    with open(ROOT / "docs/quality/lost-shows.csv", "w", newline="") as f:
        w = csv.DictWriter(f, COLS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    n = [sum(e["date"] >= today for e in x["events"]) for x in (old, new)]
    print(f"compare_map: shows from today {n[0]} live -> {n[1]} new; {len(rows)} live shows gone (docs/quality/lost-shows.csv)")
    for x in rows[:40]:
        print(f"  {x['date']} {x['start']} {x['venue']} | {x['name'] or x['performers']} | {x['why']} | also: {x['also_that_night']}")


if __name__ == "__main__":
    main(*sys.argv[1:2])
