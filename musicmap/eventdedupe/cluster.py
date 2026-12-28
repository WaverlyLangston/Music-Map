"""Stage 8: constrained clustering, stable ids, relations (siblings, parent-child, series).

Edges are unioned strongest-first (key > link > claude > rule > model). A union is refused when the merged
cluster would contain a cannot-link pair (rule cannot, sibling, parent-child, Claude non-match/unsure/sibling),
two different event ids of one ticket platform, or more than one night (unless the edge is a shared event link,
which records a date conflict instead). Refusals are logged as 'split' decisions.

Writes work/clusters.parquet (obs_id -> cluster), work/relations_raw.parquet, work/splits.parquet.
"""
from __future__ import annotations

import hashlib
import re
from collections import Counter, defaultdict

import pandas as pd

from .pairs import SELLER_NS
from .prep import OUT, WORK

STRENGTH = {"key": 0, "link": 1, "claude": 2, "rule_ws": 2, "rule": 3, "model": 4}
CANNOT = {"cannot", "sibling", "parent_child", "nonmatch_claude", "unsure_claude"}


def stable_id(prefix: str, *parts) -> str:
    return prefix + hashlib.sha1("|".join(map(str, parts)).encode()).hexdigest()[:16]


class Clusters:
    def __init__(self, ids, recs):
        self.p = {i: i for i in ids}
        self.members = {i: {i} for i in ids}
        r = recs.set_index("obs_id")
        self.srcs = {i: {r.at[i, "source"]} for i in ids}
        self.nights = {i: {r.at[i, "night"]} for i in ids}
        self.plat = {i: set(r.at[i, "plat"]) for i in ids}
        self.cannot = defaultdict(set)

    def f(self, x):
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def add_cannot(self, a, b):
        self.cannot[a].add(b)
        self.cannot[b].add(a)

    def conflict(self, ra, rb, allow_night: bool, ignore_plat: bool = False):
        A, B = self.members[ra], self.members[rb]
        small, big = (A, B) if len(A) <= len(B) else (B, A)
        for x in small:
            if self.cannot[x] & big:
                return "cannot-link"
        pa, pb = defaultdict(set), defaultdict(set)
        for k in self.plat[ra]:
            pa[k.split(":")[0]].add(k)
        for k in self.plat[rb]:
            pb[k.split(":")[0]].add(k)
        for ns, v in pa.items():
            if not ignore_plat and ns in SELLER_NS and ns in pb and not (v & pb[ns]) and ns not in ("kyd", "smalls", "hx"):
                return "two event ids on " + ns
        if not allow_night and self.nights[ra] != self.nights[rb]:
            return "different nights"
        if len(self.nights[ra] | self.nights[rb]) > 2:
            return "more than two nights"
        return None

    def union(self, a, b, allow_night=False, explicit=False, ignore_plat=False):
        ra, rb = self.f(a), self.f(b)
        if ra == rb:
            return "same"
        # one source rarely lists one performance twice: joining two clusters that already hold the same
        # source needs an explicit edge (same id, shared link, Claude)
        if not explicit and (self.srcs[ra] & self.srcs[rb]):
            return "same source on both sides"
        why = self.conflict(ra, rb, allow_night, ignore_plat)
        if why:
            return why
        if len(self.members[ra]) < len(self.members[rb]):
            ra, rb = rb, ra
        self.p[rb] = ra
        self.members[ra] |= self.members.pop(rb)
        self.nights[ra] |= self.nights.pop(rb)
        self.plat[ra] |= self.plat.pop(rb)
        self.srcs[ra] |= self.srcs.pop(rb)
        return None


SERIES_STRIP = re.compile(r"\b(\d{1,2}[/.]\d{1,2}([/.]\d{2,4})?|(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\s*\d{1,2}(st|nd|rd|th)?|\d{1,2}(st|nd|rd|th)?|"
                          r"(mon|tues|wednes|thurs|fri|satur|sun)day|nye\s*\d+|20\d\d|vol\s*\d+|night\s*\d+|"
                          r"week\s*\d+|part\s*\d+|edition)\b")


def series_key(title_main: str) -> str:
    t = SERIES_STRIP.sub(" ", title_main or "")
    return re.sub(r"\s+", " ", t).strip()


def run_twins(d: pd.DataFrame, recs: pd.DataFrame) -> list[tuple[str, str]]:
    """ED8: two sources' listings of a run were joined with confidence on one night -> the same two listings are the same
    show on the run's other nights too, where the pair alone was not sure enough. Same venue, same two titles, same night,
    and starts that are equal or not given. A refused or rule-separated pair (another set, another show) stays apart."""
    r = recs.set_index("obs_id")
    v, start = r["vgroup"], r["start_local"]
    tk = r["title_main"].map(series_key)

    def sig(a, b):
        return tuple(sorted([(r.at[a, "source"], tk[a]), (r.at[b, "source"], tk[b])]))
    sure, weak = set(), []
    for x in d.itertuples(index=False):
        if x.decision not in ("match", "unsure", "nonmatch") or r.at[x.l, "night"] != r.at[x.r, "night"]:
            continue
        if (x.venue or 0) < 3 or not tk[x.l] or not tk[x.r]:
            continue
        if x.decision == "match":
            sure.add((frozenset((v[x.l], v[x.r])), sig(x.l, x.r)))
        elif x.party == "model":
            a, b = start[x.l], start[x.r]
            if not (isinstance(a, str) and isinstance(b, str)) or a[11:16] == b[11:16]:
                weak.append((x.l, x.r))
    return [(a, b) for a, b in weak if (frozenset((v[a], v[b])), sig(a, b)) in sure]


def keep_ids(eid: dict, votes: dict) -> dict:
    """Event ids across rebuilds (rule ED6): the biggest claim on an earlier id keeps it. A cluster left without one uses
    its own hash, unless another cluster has taken that very id: then it gets a new one (two sets of one night used to
    end up under one id when a listing moved between them, 2026-12-16)."""
    taken, kept = set(), set()
    for c in sorted(votes, key=lambda c: -sum(votes[c].values())):
        for old_id, _ in votes[c].most_common():
            if old_id not in taken:
                eid[c] = old_id
                taken.add(old_id)
                kept.add(c)
                break
    for c in eid:
        if c not in kept and eid[c] in taken:
            eid[c] = stable_id("e_", eid[c], c)
    return eid


def run():
    recs = pd.read_parquet(WORK / "recs.parquet")
    d = pd.read_parquet(WORK / "decided.parquet")
    C = Clusters(recs.obs_id.tolist(), recs)
    # constraints
    for r in d.itertuples(index=False):
        if r.decision in ("cannot", "sibling", "parent_child") or (r.party == "claude" and r.decision in (
                "nonmatch", "unsure")):
            C.add_cannot(r.l, r.r)
    # edges strongest-first
    # ED9 (Waverly, 2026-12-28): dates must agree for a match. Listings that share a link or an act but name different
    # nights are never one event; both sides are flagged (merge.py) and stay off the map unless a ticket page confirms.
    m = d[d.decision == "match"].copy()
    m["s"] = m.party.map(STRENGTH).fillna(5)
    m["w"] = -m.p_cal.fillna(1.0)
    m = m.sort_values(["s", "w"])
    splits = []
    for r in m.itertuples(index=False):
        why = C.union(r.l, r.r, allow_night=False, explicit=r.party in ("key", "link", "claude", "rule_ws"),
                      ignore_plat=str(r.dreason).startswith("same-source double listing"))
        if why not in (None, "same"):
            splits.append(dict(l=r.l, r=r.r, party=r.party, decision="split", reason=why))
    twins = [(a, b) for a, b in run_twins(d, recs) if C.union(a, b) is None]
    print(f"run twins joined (ED8): {len(twins)}")
    root = {i: C.f(i) for i in recs.obs_id}
    recs["cluster"] = recs.obs_id.map(root)
    # stable event id: earliest founding observation (fetched_at, then source, source id)
    rs = recs.sort_values(["fetched_at", "source", "sid"])
    first = rs.groupby("cluster").head(1).set_index("cluster")
    eid = {c: stable_id("e_", row.source, row.sid) for c, row in first.iterrows()}
    # keep ids across runs (rule ED6): a cluster whose members were already filed under an event id keeps that id
    # (the one most of its members had), so refetching a source or a new earliest sighting never renames an event
    reg_p = OUT / "registry.parquet"
    if reg_p.exists():
        prev = pd.read_parquet(reg_p, columns=["source", "source_event_id", "event_id"])
        prev = dict(zip(zip(prev.source, prev.source_event_id.astype(str)), prev.event_id))
        votes = defaultdict(Counter)
        for r in recs[["cluster", "source", "sid"]].itertuples(index=False):
            old_id = prev.get((r.source, str(r.sid)))
            if old_id:
                votes[r.cluster][old_id] += 1
        eid = keep_ids(eid, votes)
    recs["event_id"] = recs.cluster.map(eid)
    # relations between clusters
    rel = []
    for r in d[d.decision.isin(["sibling", "parent_child"])].itertuples(index=False):
        a, b = recs.loc[recs.obs_id == r.l, "event_id"].iat[0], recs.loc[recs.obs_id == r.r, "event_id"].iat[0]
        if a == b:
            continue
        rel.append(dict(a=a, b=b, kind=r.decision, method=r.party, evidence=str(r.dreason)[:200], l=r.l, r=r.r))
    rel = pd.DataFrame(rel)
    recs[["obs_id", "cluster", "event_id"]].to_parquet(WORK / "clusters.parquet", index=False)
    rel.to_parquet(WORK / "relations_raw.parquet", index=False)
    pd.DataFrame(splits).to_parquet(WORK / "splits.parquet", index=False)
    sizes = recs.groupby("event_id").size()
    print(f"events {recs.event_id.nunique()}  multi-obs {int((sizes > 1).sum())}  max size {sizes.max()}  "
          f"splits {len(splits)}  relations {len(rel)}")
    print(pd.Series([s["reason"] for s in splits]).value_counts().to_string() if splits else "")
    return recs, rel


if __name__ == "__main__":
    run()
