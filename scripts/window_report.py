#!/usr/bin/env python
"""Tables for a window's run report, as markdown on stdout: shows on the map, sources, venue sites, venues.

    python scripts/window_report.py data/archive/december-2026 > /tmp/tables.md

The argument is the archived earlier window to compare with. No fetching, no judgement: counts only.
"""
import glob
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from musicmap import window  # noqa: E402


def sources(root: str) -> pd.DataFrame:
    o = pd.concat([pd.read_parquet(f, columns=["source", "event_obs_id", "date"])
                   for f in glob.glob(f"{root}/events/observations/events/*.parquet")])
    o["date"] = o.date.astype(str)
    return o.groupby("source").agg(rows=("event_obs_id", "nunique"), last=("date", "max"))


def table(head, rows) -> str:
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] +
                     ["| " + " | ".join("–" if pd.isna(x) else str(x) for x in r) + " |" for r in rows]) + "\n"


def main(old: str):
    a, b = sources(old), sources("data")
    s = a.join(b, how="outer", lsuffix="_old", rsuffix="_new")
    s["rows_new"] = s.rows_new.fillna(0).astype(int)
    s["rows_old"] = s.rows_old.fillna(0).astype(int)
    print("### Sources\n")
    print(table(["Source", "Earlier window", "This window", "Furthest date"],
                [(i, r.rows_old, r.rows_new, r.last_new) for i, r in s.sort_values("rows_new", ascending=False).iterrows()]))

    c = pd.read_csv("data/venuesites/window_compare.csv")
    print("### Venue sites\n")
    print(table(["Venue", "Earlier rows", "This window", "Furthest date", "Flags"],
                c.sort_values("name")[["name", "dec_rows", "rows", "last_date", "flags"]].itertuples(index=False)))

    P = pd.read_parquet("data/linking/event_points.parquet")
    Q = pd.read_parquet(f"{old}/linking/event_points.parquet")
    names = pd.concat([Q, P]).drop_duplicates("venue_id", keep="last").set_index("venue_id").venue_name
    P["month"] = P.date.astype(str).str[:7]
    v = pd.DataFrame({"old": Q.groupby("venue_id").size()})
    for m in sorted(P.month.unique()):
        v = v.join(P[P.month == m].groupby("venue_id").size().rename(m), how="outer")
    v["last"] = P.assign(d=P.date.astype(str)).groupby("venue_id").d.max()
    v.insert(0, "name", names)
    ms = sorted(P.month.unique())
    v[["old"] + ms] = v[["old"] + ms].fillna(0).astype(int)
    v["sum"] = v[ms].sum(axis=1)
    print(f"### Shows on the map, {window.label()}: {len(P)} at {int((v['sum'] > 0).sum())} venues "
          f"(earlier window: {len(Q)} at {int((v.old > 0).sum())})\n")
    print(table(["Venue", "Earlier window"] + ms + ["Furthest date"],
                v.sort_values(["sum", "old"], ascending=False)[["name", "old"] + ms + ["last"]].itertuples(index=False)))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data/archive/december-2026")
