"""Keep the venue list we have when the dedupe runs again: known records stay where they were filed.

    python -m musicmap.dedupe.persist <links.parquet of the earlier build> <venues.parquet of the earlier build>

Runs after `cluster`, before `merge`. A venue id is a hash of its earliest record, so one more borderline record joining
a venue, or a library update that moves a borderline pair, used to rename it: rerun on identical records (2026-12-27),
655 of 215,735 ids changed, seven of them venues with accepted collectors. Now:
  known record   keeps its earlier venue, role and reason (audits and curated merges included); only its values refresh
  new record     goes where the clustering puts it: to the known venue in its cluster (the one with the same name first,
                 then the one with most of the cluster), or a new venue when the cluster has no known record
  two or more known venues in one cluster are never merged here: data/dedupe/possible_duplicates.csv lists them
"""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd

from .prep import OUT, WORK


def persist(raw: pd.DataFrame, prior: pd.DataFrame, names: dict, kind_new: dict, kind_old: dict):
    """raw, prior: obs_id, venue_id, role, method, prob, key_or_reason. Returns (links, cluster -> known venue, dups)."""
    known = prior[prior.obs_id.isin(set(raw.obs_id))]
    pv = dict(zip(known.obs_id, known.venue_id))
    mem = known[known.role == "member"]
    vnames = defaultdict(set)
    for o, v in zip(mem.obs_id, mem.venue_id):
        if names.get(o):
            vnames[v].add(names[o])
    rm = raw[(raw.role == "member") & raw.obs_id.isin(set(mem.obs_id))]
    tally: dict[str, Counter] = defaultdict(Counter)
    for o, c in zip(rm.obs_id, rm.venue_id):
        if kind_old.get(pv[o], "business") == kind_new.get(c, "business"):
            tally[c][pv[o]] += 1

    def home(c, name=None):
        t = tally.get(c)
        if not t:
            return None
        same = [v for v in t if name and name in vnames[v]]
        return max(same or t, key=lambda v: (t[v], v == c, v))
    out = []
    for r in raw[~raw.obs_id.isin(set(known.obs_id))].itertuples(index=False):
        v, why = r.venue_id, r.key_or_reason
        if isinstance(v, str):
            h = home(v, names.get(r.obs_id))
            if h:
                v = h
        out.append((r.obs_id, v, r.role, r.method, r.prob, why))
    L = pd.concat([known[raw.columns.tolist()], pd.DataFrame(out, columns=raw.columns)], ignore_index=True)
    dups = [dict(cluster=c, venue_ids=";".join(v for v, _ in t.most_common()), records=";".join(str(n) for _, n in t.most_common()))
            for c, t in tally.items() if len(t) > 1]
    return L, {c: home(c) for c in tally}, pd.DataFrame(dups, columns=["cluster", "venue_ids", "records"])


def run(links_before: str, venues_before: str):
    raw = pd.read_parquet(WORK / "links_raw.parquet")
    prior = pd.read_parquet(links_before)
    old = pd.read_parquet(venues_before, columns=["venue_id", "name", "entity_kind", "founding_obs_id"])
    meta = json.load(open(WORK / "venue_meta.json"))
    R = pd.read_parquet(WORK / "recs.parquet", columns=["obs_id", "name_n"])
    kind_old = dict(zip(old.venue_id, old.entity_kind))
    L, _, dups = persist(raw, prior, dict(zip(R.obs_id, R.name_n)), meta["kind"], kind_old)
    assert L.obs_id.is_unique and set(L.obs_id) == set(raw.obs_id)
    used = set(L.venue_id.dropna())
    fo = dict(zip(old.venue_id, old.founding_obs_id))
    kind = {v: kind_old.get(v) or meta["kind"].get(v, "business") for v in used}
    json.dump({"founding": {v: fo.get(v) or meta["founding"].get(v) for v in used}, "kind": kind},
              open(WORK / "venue_meta.json", "w"))
    L.to_parquet(WORK / "links_raw.parquet", index=False)
    nm = dict(zip(old.venue_id, old.name))
    dups["names"] = [" | ".join(str(nm.get(v)) for v in x.split(";")) for x in dups.venue_ids]
    dups.to_csv(OUT / "possible_duplicates.csv", index=False)
    gone = set(prior.venue_id.dropna()) - used
    new = used - set(prior.venue_id.dropna())
    rep = {"records": len(L), "known": int(L.obs_id.isin(set(prior.obs_id)).sum()), "venues_kept": len(used) - len(new),
           "venues_new": len(new), "venues_gone": len(gone), "possible_duplicate_groups": len(dups)}
    json.dump(rep, open(OUT / "persist_report.json", "w"), indent=1)
    print("persist", rep)
    return rep


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2])
