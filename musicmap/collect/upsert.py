"""Merge a fresh venue collection into the earlier one without changing venue ids.

    python -m musicmap.collect.upsert <folder with the earlier observations>

A venue's id is a hash of its earliest founding observation (dedupe/cluster.py venue_id_for), and obs ids are new on
every run, so replacing or doubling the observations would rename venues that configs and curated rows point to.
Each record is matched to its earlier copy: same source and source record id, with the same name and address first,
then the same name, then in listing order.
  matched      the fresh values, under the earlier obs_id
  new          added as collected
  not seen     the earlier row is kept unchanged (source blocked, or the record left the source)
data/collect/first_seen.parquet records obs_id, first_seen (the date ids are built from), last_seen and seen_in_last_run.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

from . import schema

FIRST_SEEN = schema.COLLECT / "first_seen.parquet"
STEPS = (["source", "source_record_id", "name", "address_raw"], ["source", "source_record_id", "name"],
         ["source", "source_record_id"])


def match(old: pd.DataFrame, new: pd.DataFrame) -> dict:
    """new row index -> old row index, one to one."""
    out, used = {}, set()
    for cols in STEPS:
        o, n = old[~old.index.isin(used)], new[~new.index.isin(out)]
        o = o[o.source_record_id.notna() | (len(cols) == 4)]
        n = n[n.source_record_id.notna() | (len(cols) == 4)]
        if o.empty or n.empty:
            continue

        def keyed(d):
            k = d[cols].astype("string").fillna("").apply("\x1f".join, axis=1)
            return pd.DataFrame({"k": k, "i": k.groupby(k).cumcount(), "ix": d.index})
        m = keyed(n).merge(keyed(o), on=["k", "i"], suffixes=("_n", "_o"))
        out.update(zip(m.ix_n, m.ix_o)); used.update(m.ix_o)
    return out


def merge(old: pd.DataFrame, new: pd.DataFrame, seen: pd.DataFrame | None = None):
    old, new = old.reset_index(drop=True), new.reset_index(drop=True)
    m = match(old, new)
    first = dict(zip(old.obs_id, old.fetched_at))
    if seen is not None and len(seen):
        first.update(zip(seen.obs_id, seen.first_seen))     # also for sources merged by an earlier call
    ids = new.obs_id.astype(object).copy()
    for n, o in m.items():
        ids.iat[n] = old.at[o, "obs_id"]
    new = new.assign(obs_id=ids.astype("string"))
    gone = old[~old.index.isin(set(m.values()))]
    out = pd.concat([gone, new], ignore_index=True)
    fresh = set(new.obs_id)
    fs = pd.DataFrame({"obs_id": out.obs_id, "first_seen": [first.get(o, f) for o, f in zip(out.obs_id, out.fetched_at)],
                       "last_seen": out.fetched_at, "seen_in_last_run": out.obs_id.isin(fresh)})
    return out, fs, {"matched": len(m), "new": len(new) - len(m), "not_seen": len(gone)}


def first_seen() -> dict:
    if not FIRST_SEEN.exists():
        return {}
    d = pd.read_parquet(FIRST_SEEN, columns=["obs_id", "first_seen"])
    return dict(zip(d.obs_id, d.first_seen))


def run(prev: Path):
    seen = pd.read_parquet(FIRST_SEEN) if FIRST_SEEN.exists() else None
    olds, news = {p.name: p for p in sorted(prev.glob("*.parquet"))}, {p.name: p for p in sorted(schema.OBS_DIR.glob("*.parquet"))}
    # shards of a source can move between runs: work per source, write one file per file name still in use
    groups: dict[str, list[set]] = {}
    for side, d in enumerate((olds, news)):
        for n in d:
            groups.setdefault(n.split("__")[0].split(".")[0], [set(), set()])[side].add(n)
    allseen, rows = [], []
    for src, (on, nn) in sorted(groups.items()):
        rd = lambda d, ns: pd.concat([pd.read_parquet(d[n]).assign(_f=n) for n in sorted(ns)], ignore_index=True) if ns else None
        o, n = rd(olds, on), rd(news, nn)
        if o is None:
            o = n.iloc[0:0]
        if n is None:
            n = o.iloc[0:0]
        out, fs, st = merge(o, n, seen)
        assert out.obs_id.is_unique or not (o.obs_id.is_unique and n.obs_id.is_unique), src
        for fn, g in out.groupby("_f"):
            schema.frame(g.drop(columns="_f").to_dict("records")).to_parquet(schema.OBS_DIR / fn, index=False, compression="zstd")
        allseen.append(fs); rows.append({"source": src, "before": len(o), "read": len(n), **st, "after": len(out)})
    pd.concat(allseen, ignore_index=True).to_parquet(FIRST_SEEN, index=False, compression="zstd")
    R = pd.DataFrame(rows); R.to_csv(schema.COLLECT / "upsert_report.csv", index=False)
    print(R.to_string(index=False)); print(R.drop(columns="source").sum().to_string())
    return R


if __name__ == "__main__":
    run(Path(sys.argv[1]))
