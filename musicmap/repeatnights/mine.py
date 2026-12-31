"""Find weekly series already in our dated data, and measure how reliably they repeat.

A series is one venue + one normalized title + one weekday + one start time (±30 min) seen on 3 or more
different weeks. For each series we count the weeks between its first and last date where the venue
listed it ("held") and where it did not ("gap"). Gaps are cancellations, moves or a skipped week. The gap
rate answers "if a venue says every Tuesday, how often is there no show that Tuesday?" from data that
venues themselves published.

    python -m musicmap.repeatnights.mine [app.json] > data/repeatnights/mined_series.csv
"""
from __future__ import annotations

import csv
import json
import re
import sys
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

APP = Path(__file__).resolve().parents[2] / "app/public/data/app/app.json"
DAYS = "Mon Tue Wed Thu Fri Sat Sun".split()


def norm_title(e: dict) -> str:
    s = e["show"].get("name") or e["show"].get("performers") or ""
    s = s.lower()
    s = re.sub(r"\b(jan|feb|dec)[a-z]*\.?\s*\d{1,2}\b", " ", s)  # dates inside titles
    s = re.sub(r"\b(early|late|1st|2nd|first|second) (set|show)\b", " ", s)
    s = re.sub(r"[^a-z0-9 ]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def minutes(t: str) -> int:
    h, m = t.split("T")[1][:5].split(":")
    return int(h) * 60 + int(m)


def series(events: list[dict], min_weeks: int = 3) -> list[dict]:
    groups: dict[tuple, list[dict]] = defaultdict(list)
    for e in events:
        if not e.get("startAt") or "T" not in e["startAt"]:
            continue
        d = date.fromisoformat(e["date"])
        t = minutes(e["startAt"])
        key = (e["v"], norm_title(e), d.weekday(), round(t / 30))
        groups[key].append(e)
    out = []
    for (v, title, wd, _), evs in groups.items():
        dates = sorted({date.fromisoformat(e["date"]) for e in evs})
        if len(dates) < min_weeks or not title:
            continue
        first, last = dates[0], dates[-1]
        expected = [first + timedelta(weeks=i) for i in range((last - first).days // 7 + 1)]
        held = [d for d in expected if d in dates]
        out.append({
            "venue_id": v, "title": title, "weekday": DAYS[wd],
            "start": evs[0]["startAt"].split("T")[1][:5],
            "first": first.isoformat(), "last": last.isoformat(),
            "weeks_expected": len(expected), "weeks_held": len(held),
            "gaps": ";".join(d.isoformat() for d in expected if d not in dates),
            "named_act": bool(evs[0].get("performers")),
        })
    return sorted(out, key=lambda r: (r["venue_id"], r["weekday"], r["start"]))


def main(argv: list[str]) -> None:
    app = json.loads(Path(argv[0] if argv else APP).read_text())
    rows = series(app["events"])
    names = {v["id"]: v["name"] for v in app["venues"]}
    w = csv.DictWriter(sys.stdout, ["venue_id", "venue_name", *rows[0].keys() - {"venue_id"}] if rows else ["venue_id"])
    fields = ["venue_id", "venue_name", "title", "weekday", "start", "first", "last", "weeks_expected",
              "weeks_held", "gaps", "named_act"]
    w = csv.DictWriter(sys.stdout, fields)
    w.writeheader()
    for r in rows:
        w.writerow({**r, "venue_name": names.get(r["venue_id"], "")})
    exp = sum(r["weeks_expected"] for r in rows)
    held = sum(r["weeks_held"] for r in rows)
    print(f"# {len(rows)} weekly series at {len({r['venue_id'] for r in rows})} venues; "
          f"{held}/{exp} expected weeks listed ({held / exp:.1%})", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv[1:])


def backtest(events: list[dict], rows: list[dict]) -> list[dict]:
    """For strictly weekly series, sort each missing week into 'replaced' (the venue listed another show
    within 90 minutes of the slot that night) or 'dark' (nothing listed then). A blind projection of the
    series would be wrong on dark weeks unless the venue really did run it unlisted; replaced weeks are
    caught by the named-show-wins rule."""
    by_vd: dict[tuple, list[int]] = defaultdict(list)
    for e in events:
        if e.get("startAt") and "T" in e["startAt"]:
            by_vd[(e["v"], e["date"])].append(minutes(e["startAt"]))
    out = []
    for r in rows:
        held = sorted(set([r["first"], r["last"]] + []))
        dates = [date.fromisoformat(r["first"]) + timedelta(weeks=i) for i in range(r["weeks_expected"])]
        gaps = set(r["gaps"].split(";")) - {""}
        if r["weeks_held"] < 4 or len(gaps) > r["weeks_held"]:
            continue  # not plainly weekly (monthly, fortnightly or a short run)
        slot = int(r["start"][:2]) * 60 + int(r["start"][3:])
        replaced = dark = 0
        for g in gaps:
            near = [t for t in by_vd.get((r["venue_id"], g), []) if abs(t - slot) <= 90]
            if near:
                replaced += 1
            else:
                dark += 1
        out.append({**r, "replaced": replaced, "dark": dark})
    return out
