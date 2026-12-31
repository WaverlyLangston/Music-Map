"""Acceptance helpers (used by the checker agent, never by the builder of the same venue).

  python -m musicmap.venuesite.accept stability <collector_id>        two latest runs: same events, same fields?
  python -m musicmap.venuesite.accept sample <collector_id> [n]       n random in-window observations to check live
  python -m musicmap.venuesite.accept agree <collector_id>           second source vs emitted source (slots, titles)
  python -m musicmap.venuesite.accept record <venue_id> k=v ...       write/replace a row in data/venuesites/acceptance.csv

Recall/precision are reported as counts checked out of the total, with the page formats the sample covered
(round 2: no Wilson intervals; checks are never pooled across venues). Recall = captured / visible-on-site for the checked
dates; precision per field = correct / checked (a field the site doesn't show and we left empty counts as correct).
Accept when recall >= 0.98, every field >= 0.97, and the two runs are stable: >= 0.98 of future slots (venue, room,
date, start) in both runs, and every field that changed between runs explained by a live edit on the site.
"""
from __future__ import annotations

import math
import sys
from datetime import date

import pandas as pd

from .tagging import untagged
from .settings import DATA, WINDOW_END, WINDOW_START

ACC_COLS = ["venue_id", "collector", "verdict", "recall", "recall_ci", "recall_n", "precision", "precision_ci",
            "precision_n", "field_detail", "stable", "runs_compared", "checked_on", "checked_by", "notes"]
KEY = ["venue_id", "room", "date", "start_local"]                      # the slot
FIELDS = ["title", "ticket_url", "price_raw", "price_min", "performers", "doors_local", "status", "event_name",
          "event_type", "purchase_minimum"]   # compared per slot (contract v1.2 fields included)


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(max(0, c - m), 3), round(min(1, c + m), 3))


def runs(cid: str, check_only: bool = False) -> pd.DataFrame:
    O = pd.read_parquet(DATA / "observations" / f"{cid}.parquet")
    O = O[(O.in_window == True) & O.date.astype(str).str[:10].between(WINDOW_START.isoformat(), WINDOW_END.isoformat())]  # noqa: E712
    co = O.extras.fillna("").str.contains('"check_only": true')
    for f in FIELDS:
        if f not in O:
            O[f] = None
    return O[co] if check_only else untagged(O[~co])      # listings tagged "not music" are not shows to check (FT3)


def agree(cid: str) -> dict:
    """Second source vs emitted source, latest run, future slots: (room venue, date, start) and title."""
    a, b = runs(cid), runs(cid, check_only=True)
    if b.empty:
        return {"note": "no second-source rows"}
    last = b.sort_values("fetched_at").run_id.iloc[-1]
    a, b = a[a.run_id == last], b[b.run_id == last]
    today = date.today().isoformat()
    a, b = a[a.date >= today], b[b.date >= today]
    # the second source may list an event once where the emitted source has one row per set: compare per event
    # (event id from its URL, night) on the first set's start, then titles
    def ev_key(df):
        df = df.copy()
        df["eid"] = df.event_url.fillna("").str.extract(r"/events/(\d+)", expand=False).fillna(df.event_url)
        g = df.sort_values("start_local").groupby(["venue_id", "eid", "date"], as_index=True)
        return g.agg(start=("start_local", "first"), title=("title", "first"), sets=("start_local", "nunique"))
    ia, ib = ev_key(a), ev_key(b)
    both = ia.index.intersection(ib.index)
    sd = ia.loc[both, "start"].fillna("") != ib.loc[both, "start"].fillna("")
    norm = lambda x: x.fillna("").str.lower().str.replace(r"[^a-z0-9]+", " ", regex=True).str.strip()  # noqa: E731
    td = norm(ia.loc[both, "title"]) != norm(ib.loc[both, "title"])
    return {"run": last, "emitted_events": len(ia), "second_events": len(ib), "both": len(both),
            "only_emitted": [str(x) for x in ia.index.difference(ib.index)[:15]],
            "only_second": [str(x) for x in ib.index.difference(ia.index)[:15]],
            "start_differs": int(sd.sum()), "start_examples": [(str(x), ia.loc[x, "start"], ib.loc[x, "start"])
                                                              for x in list(sd[sd].index)[:5]],
            "title_differs": int(td.sum()),
            "title_examples": [(str(x), ia.loc[x, "title"], ib.loc[x, "title"]) for x in list(td[td].index)[:5]]}


def stability(cid: str) -> dict:
    O = runs(cid)
    order = O.groupby("run_id").fetched_at.max().sort_values().index.tolist()
    if len(order) < 2:
        return {"stable": None, "note": "only one run"}
    a, b = (O[O.run_id == r] for r in order[-2:])
    today = date.today().isoformat()
    a, b = a[a.date >= today], b[b.date >= today]       # past shows drop off between runs; compare what remains
    ia = a.astype({k: str for k in KEY}).drop_duplicates(KEY).set_index(KEY)
    ib = b.astype({k: str for k in KEY}).drop_duplicates(KEY).set_index(KEY)
    both = ia.index.intersection(ib.index)
    share = len(both) / max(len(ia.index.union(ib.index)), 1)
    # a field that changed between runs on the same slot: either the site edited it (check live) or the parser wobbles
    changed = {}
    for f in FIELDS:
        x, y = ia.loc[both, f].fillna("").astype(str), ib.loc[both, f].fillna("").astype(str)
        d = (x != y)
        if d.any():
            changed[f] = {"n": int(d.sum()), "examples": [(str(k), x[k], y[k]) for k in list(d[d].index)[:3]]}
    return {"runs": order[-2:], "n_a": len(ia), "n_b": len(ib), "same_slots": len(both), "share": round(share, 4),
            "slots_stable": share >= 0.98, "fields_changed": changed,
            "only_a": [str(k) for k in ia.index.difference(ib.index)[:10]],
            "only_b": [str(k) for k in ib.index.difference(ia.index)[:10]]}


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
    elif cmd == "agree":
        import json
        print(json.dumps(agree(cid), indent=1, default=str))
    elif cmd == "record":
        record(cid, **dict(x.split("=", 1) for x in rest))
