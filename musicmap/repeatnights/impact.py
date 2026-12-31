"""Measure what repeat music nights would add to today's map, without changing it.

    python -m musicmap.repeatnights.impact [--from 2026-12-31] [--to 2027-02-28]

Writes data/repeatnights/impact/*.csv and prints a summary. Three scenarios:
  strict   rules RN1-RN7; only pages that show a current date (page_current = yes)
  default  rules RN1-RN7; undated venue pages count too (Waverly: the venue's own right page is enough)
  wide     default + weekly nights inferred from consecutive dated listings + paused rooms if they resume
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

from . import schedule as S

ROOT = S.ROOT
APP = ROOT / "app/public/data/app/app.json"
OUT = ROOT / "data/repeatnights/impact"
HELD = ROOT / "data/quality/not_on_map_2026-12-31.csv"
GENRES = ROOT / "data/genre/venue_genres.csv"
SERIES = re.compile(r"\b(jam|jams|session|sessions|seisi[uú]n|residency|in residence|choro|roda|open mic|"
                    r"sing-?along|night|nights|brunch|series|gospel|sessions)\b", re.I)


def scenario_filter(name: str):
    def ok(row: dict) -> bool:
        st, cur = row["status"], row["page_current"]
        if name == "strict":
            return st == "active" and cur == "yes"
        if name == "default":
            return st == "active"
        return st in ("active", "inferred", "paused")
    return ok


def run(start: date, end: date) -> dict:
    app = json.loads(APP.read_text())
    named = [e for e in app["events"] if start.isoformat() <= e["date"] <= end.isoformat()]
    boro = {v["id"]: v.get("borough") or "" for v in app["venues"] + app["quiet"]}
    on_map = {v["id"] for v in app["venues"]}
    vgenre = {r["venue_id"]: r["usual_genre"] for r in csv.DictReader(open(GENRES))}
    cfg = S.load_config()
    rows = list(csv.DictReader(open(S.SCHEDULES, newline="")))
    res = {}
    OUT.mkdir(parents=True, exist_ok=True)
    for name in ("strict", "default", "wide"):
        keep = scenario_filter(name)
        tmp = OUT / f"_{name}.csv"
        sel = [dict(r, status="active") for r in rows if keep(r)]
        with open(tmp, "w", newline="") as f:
            w = csv.DictWriter(f, rows[0].keys())
            w.writeheader()
            w.writerows(sel)
        b = S.build(start, end, named, cfg, path=tmp)
        tmp.unlink()
        for n in b["kept"] + b["hidden"]:
            n["borough"] = next((r["borough"] for r in sel if r["venue_id"] == n["v"]), "") or boro.get(n["v"], "")
            n["new_venue"] = n["v"] not in on_map
        res[name] = b
    # baseline: today's map in the same window
    base_boro = Counter(boro.get(e["v"], "") or "unknown" for e in named)
    base_genre = Counter(vgenre.get(e["v"], "unknown") for e in named)
    # held dated listings that look like a named series (released if a series counts as the act)
    held = [r for r in csv.DictReader(open(HELD)) if r["reason"] == "not displayable: missing performers"
            and start.isoformat() <= r["date"] <= end.isoformat()]
    held_series = [r for r in held if SERIES.search(r["name"] or "")]
    return {"res": res, "named": named, "base_boro": base_boro, "base_genre": base_genre,
            "held": held, "held_series": held_series, "on_map": on_map}


def write(r: dict) -> None:
    fields = ["id", "slot_id", "v", "venue_name", "borough", "new_venue", "date", "start", "end", "title", "act",
              "genre", "kind", "labels", "price", "source_url", "last_confirmed", "hidden"]
    for name, b in r["res"].items():
        with open(OUT / f"nights_{name}.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fields, extrasaction="ignore")
            w.writeheader()
            for n in sorted(b["kept"] + b["hidden"], key=lambda n: (n["v"], n["date"], n["start"])):
                w.writerow({**n, "hidden": n.get("hidden", "")})
    with open(OUT / "held_series.csv", "w", newline="") as f:
        w = csv.DictWriter(f, ["event_id", "name", "date", "venue_name", "reason"])
        w.writeheader()
        w.writerows(r["held_series"])


def summary(r: dict) -> str:
    L = []
    n0 = len(r["named"])
    L.append(f"Today's map, same window: {n0} shows at {len({e['v'] for e in r['named']})} venues")
    for name, b in r["res"].items():
        kept, hidden = b["kept"], b["hidden"]
        vn = len({(n["v"], n["date"]) for n in kept})
        venues = {n["v"] for n in kept}
        new = {n["v"] for n in kept if n["new_venue"]}
        L.append(f"\n[{name}] slots {len({n['slot_id'] for n in kept + hidden})}, nights {len(kept) + len(hidden)}: "
                 f"kept {len(kept)} ({vn} venue-nights) at {len(venues)} venues ({len(new)} not on the map today); "
                 f"hidden {len(hidden)} ({Counter(h['hidden'][:3] for h in hidden)}); +{len(kept) / n0:.1%} on {n0}")
        L.append("  by borough: " + ", ".join(f"{k} {v}" for k, v in Counter(n["borough"] or "unknown" for n in kept).most_common()))
        L.append("  by genre: " + ", ".join(f"{k} {v}" for k, v in Counter(n["genre"] for n in kept).most_common()))
        L.append("  by label: " + ", ".join(f"{k} {v}" for k, v in Counter(n["labels"] for n in kept).most_common()))
        L.append("  by kind: " + ", ".join(f"{k} {v}" for k, v in Counter(n["kind"] for n in kept).most_common()))
        L.append("  top venues: " + ", ".join(f"{k} {v}" for k, v in Counter(n["venue_name"] for n in kept).most_common(12)))
        if hidden:
            L.append("  collisions by venue: " + ", ".join(f"{k} {v}" for k, v in Counter(h["venue_name"] for h in hidden).most_common()))
    L.append(f"\nToday by borough: " + ", ".join(f"{k} {v}" for k, v in r["base_boro"].most_common()))
    L.append(f"Today by venue genre: " + ", ".join(f"{k} {v}" for k, v in r["base_genre"].most_common(10)))
    L.append(f"\nHeld dated listings with no named act: {len(r['held'])}; titled like a series: {len(r['held_series'])} "
             f"({Counter(h['venue_name'] for h in r['held_series']).most_common(10)})")
    return "\n".join(L)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="start", default="2026-12-31")
    ap.add_argument("--to", dest="end", default="2027-02-28")
    a = ap.parse_args()
    r = run(date.fromisoformat(a.start), date.fromisoformat(a.end))
    write(r)
    s = summary(r)
    (OUT / "summary.txt").write_text(s + "\n")
    print(s)


if __name__ == "__main__":
    main()
