"""Acceptance helpers (used by the checker agent, never by the builder of the same venue).

  python -m musicmap.venuesite.accept stability <collector_id>        two latest runs: same events, same fields?
  python -m musicmap.venuesite.accept sample <collector_id> [n]       n random in-window observations to check live
  python -m musicmap.venuesite.accept record <venue_id> k=v ...       write/replace a row in data/venuesites/acceptance.csv

Recall/precision are self-estimates with Wilson 95% intervals: recall = captured / visible-on-site for the checked
dates; precision per field = correct / checked (a field the site doesn't show and we left empty counts as correct).
Accept when recall >= 0.98, every field >= 0.97, and the two runs are stable (>= 0.98 of future events match with
identical date/time/title/ticket).
"""
from __future__ import annotations

import math
import sys
from datetime import date

import pandas as pd

from .settings import DATA

ACC_COLS = ["venue_id", "collector", "verdict", "recall", "recall_ci", "recall_n", "precision", "precision_ci",
            "precision_n", "field_detail", "stable", "runs_compared", "checked_on", "checked_by", "notes"]
KEY = ["date", "start_local", "title", "ticket_url", "venue_id"]


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(max(0, c - m), 3), round(min(1, c + m), 3))


def runs(cid: str) -> pd.DataFrame:
    O = pd.read_parquet(DATA / "observations" / f"{cid}.parquet")
    return O[O.in_window == True]  # noqa: E712


def stability(cid: str) -> dict:
    O = runs(cid)
    order = O.groupby("run_id").fetched_at.max().sort_values().index.tolist()
    if len(order) < 2:
        return {"stable": None, "note": "only one run"}
    a, b = (O[O.run_id == r] for r in order[-2:])
    today = date.today().isoformat()
    a, b = a[a.date >= today], b[b.date >= today]       # past shows drop off between runs; compare what remains
    ka = set(map(tuple, a[KEY].astype(str).values))
    kb = set(map(tuple, b[KEY].astype(str).values))
    both = len(ka & kb)
    share = both / max(len(ka | kb), 1)
    return {"runs": order[-2:], "n_a": len(ka), "n_b": len(kb), "same": both, "share": round(share, 4),
            "stable": share >= 0.98, "only_a": sorted(ka - kb)[:10], "only_b": sorted(kb - ka)[:10]}


def sample(cid: str, n: int = 30, seed: int = 7) -> pd.DataFrame:
    O = runs(cid)
    last = O.groupby("run_id").fetched_at.max().sort_values().index[-1]
    O = O[O.run_id == last]
    cols = ["obs_id", "venue_id", "room", "date", "start_local", "doors_local", "title", "performers", "price_raw",
            "price_min", "price_max", "ticket_url", "event_url", "status"]
    return O.sample(min(n, len(O)), random_state=seed)[cols]


def record(venue_id: str, **kw) -> None:
    fn = DATA / "acceptance.csv"
    A = pd.read_csv(fn, dtype=str) if fn.exists() else pd.DataFrame(columns=ACC_COLS)
    A = A[A.venue_id != venue_id]
    row = {c: kw.get(c) for c in ACC_COLS}
    row["venue_id"] = venue_id
    row["checked_on"] = row["checked_on"] or date.today().isoformat()
    A = pd.concat([A, pd.DataFrame([row])], ignore_index=True)
    A.to_csv(fn, index=False)


if __name__ == "__main__":
    cmd, cid, *rest = sys.argv[1:]
    if cmd == "stability":
        print(stability(cid))
    elif cmd == "sample":
        pd.set_option("display.width", 250)
        pd.set_option("display.max_colwidth", 90)
        print(sample(cid, int(rest[0]) if rest else 30).to_string())
    elif cmd == "record":
        record(cid, **dict(x.split("=", 1) for x in rest))
