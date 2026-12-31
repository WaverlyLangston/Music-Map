"""Vetting sheet for accepted venue-site collectors: ~10 events per accepted venue, site values next to the source page.

  python -m musicmap.venuesite.vetting build [n_per_venue]   -> data/venuesites/vetting/vetting_sheet.csv
  python -m musicmap.venuesite.vetting read <labels.csv>     -> data/venuesites/vetting/labels.csv + summary

The CSV is loaded into a Claude Sheet (link in docs/venuesites/README.md). Waverly fills the label columns:
  ok            y / n for the whole row (blank = not checked)
  wrong_fields  which fields are wrong: date, time, price, performers, ticket, name (comma-separated)
  correction    free text (the right value)
Reading back: export the Sheet as CSV (or ask Claude to read it through the Claude Docs connector) and run
`read`; it joins labels to observations by obs_id, writes data/venuesites/vetting/labels.csv and prints precision per
field with Wilson intervals. Corrections that should win go to data/curated/events.csv as usual.
"""
from __future__ import annotations

import json
import sys

import pandas as pd
import yaml

from .accept import wilson
from .tagging import untagged
from .settings import CONFIG, DATA, WINDOW_END, WINDOW_START

OUT = DATA / "vetting"
FIELDS = ["date", "time", "price", "performers", "ticket", "name"]


def accepted() -> dict[str, str]:
    """collector id -> name, for collectors with at least one accepted venue (rooms that failed are skipped)."""
    from .emit import accepted_collectors
    out = {}
    for cid in accepted_collectors():
        c = yaml.safe_load((CONFIG / f"{cid}.yaml").read_text())
        out[cid] = c.get("name")
    return out


def _perf(s) -> str:
    if not isinstance(s, str):
        return ""
    return "; ".join(p["name"] + (f" ({p['instrument']})" if p.get("instrument") else "")
                     for p in json.loads(s))


def build(n: int = 10, seed: int = 11) -> pd.DataFrame:
    A = pd.read_csv(DATA / "acceptance.csv", dtype=str) if (DATA / "acceptance.csv").exists() else pd.DataFrame()
    ok_venues = set(A.venue_id[A.verdict == "accepted"]) if len(A) else set()
    rows = []
    for cid, name in accepted().items():
        O = pd.read_parquet(DATA / "observations" / f"{cid}.parquet")
        O = O[(O.in_window == True) & O.date.astype(str).str[:10].between(WINDOW_START.isoformat(), WINDOW_END.isoformat())]  # noqa: E712
        O = untagged(O)
        if O.empty:
            continue
        last = O.groupby("run_id").fetched_at.max().sort_values().index[-1]
        O = O[O.run_id == last]
        for vid, g in O.groupby("venue_id"):
            if ok_venues and vid not in ok_venues:
                continue
            for r in g.sample(min(n, len(g)), random_state=seed).sort_values(["date", "start_local"]).itertuples():
                rows.append({"venue": (r.room if (isinstance(r.room, str) and r.room and name and "(" in name)
                                       else name), "room": r.room or "", "venue_id": vid,
                             "date": r.date, "time": r.start_local or "", "doors": r.doors_local or "",
                             "event_name": r.title or "", "performers": _perf(r.performers),
                             "price": r.price_raw or ("Free" if r.free else ""),
                             "ticket_link": r.ticket_url or "", "source_page": r.event_url or r.source_url,
                             "ok": "", "wrong_fields": "", "correction": "", "obs_id": r.obs_id})
    V = pd.DataFrame(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    V.to_csv(OUT / "vetting_sheet.csv", index=False)
    print(f"vetting sheet: {len(V)} rows, {V.venue_id.nunique() if len(V) else 0} venues")
    return V


def read(path: str) -> pd.DataFrame:
    L = pd.read_csv(path, dtype=str).fillna("")
    L = L[L.ok.str.strip() != ""]
    L.to_csv(OUT / "labels.csv", index=False)
    n = len(L)
    print(f"labelled rows: {n}")
    for f in FIELDS:
        bad = L.wrong_fields.str.contains(rf"\b{f}\b", case=False).sum()
        lo, hi = wilson(n - bad, n)
        print(f"  {f:<10} {n - bad}/{n}  ({lo}, {hi})")
    return L


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "build"
    if cmd == "build":
        build(int(sys.argv[2]) if len(sys.argv) > 2 else 10)
    elif cmd == "read":
        read(sys.argv[2])
