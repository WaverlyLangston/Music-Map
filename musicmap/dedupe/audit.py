"""Stage 10: self-audit samples (residual duplicates, false merges) + Wilson intervals.

residual sample: >=300 final venues (business + civic), stratified by source type x borough x music
candidacy. For each, candidate duplicates = other venues within 150 m, same BIN, or a similar name
anywhere in the city; Claude judges whether any candidate is the same business.
false-merge sample: >=200 multi-record venues; Claude judges whether members are >1 business.
"""
from __future__ import annotations

import json
import math
import sys

import numpy as np
import pandas as pd
from rapidfuzz import process, fuzz

from . import norm as N
from .prep import OUT, WORK


def _venues():
    V = pd.read_parquet(OUT / "venues.parquet")
    V = V[V["entity_kind"].isin(["business", "outdoor_or_civic_place"])].reset_index(drop=True)
    V["stype"] = V["source_types"].map(lambda s: json.loads(s)[0] if len(json.loads(s)) == 1 else "multi")
    V["nm"] = V["name"].map(N.norm_name)
    return V


def _alloc(V, n, by, seed):
    rng = np.random.default_rng(seed)
    g = V.groupby(by)
    sizes = g.size()
    alloc = (sizes / sizes.sum() * n).round().clip(lower=2).astype(int)
    parts = [V.loc[idx].sample(min(alloc[k], len(idx)), random_state=int(rng.integers(1e9)))
             for k, idx in g.groups.items()]
    s = pd.concat(parts)
    s["w"] = s.set_index(by).index.map(sizes) / s.set_index(by).index.map(s.groupby(by).size())
    return s


def sample_residual(n=320, seed=21, tag="r1"):
    V = _venues()
    V["strat_st"] = V["stype"]
    V["strat_b"] = V["borough"].fillna("?")
    V["strat_m"] = V["music_candidate"].map({True: "M", False: "o"})
    s = _alloc(V, n, ["strat_st", "strat_m"], seed)
    s = s.reset_index(drop=True)
    s["aid"] = [f"{tag}-{i:03d}" for i in range(len(s))]
    s.to_parquet(WORK / f"audit_{tag}.parquet", index=False)
    print(len(s), s.groupby(["strat_st", "strat_m"]).size().to_dict())
    return s


def candidates(s, V, k=6):
    lat = V["lat"].values
    lon = V["lon"].values
    names = V["nm"].fillna("").tolist()
    out = {}
    for r in s.itertuples():
        c = set()
        if r.lat == r.lat and r.lat is not None:
            d = 12742000 * np.arcsin(np.sqrt(np.sin(np.radians(lat - r.lat) / 2) ** 2 + np.cos(np.radians(r.lat)) *
                                             np.cos(np.radians(lat)) * np.sin(np.radians(lon - r.lon) / 2) ** 2))
            near = np.where(d <= 150)[0]
            c |= set(near.tolist())
        if r.bin:
            c |= set(np.where(V["bin"].values == r.bin)[0].tolist())
        if r.nm:
            for _, sc, idx in process.extract(r.nm, names, scorer=fuzz.token_set_ratio, limit=12):
                if sc >= 85:
                    c.add(idx)
        c = [i for i in c if V.at[i, "venue_id"] != r.venue_id]
        if r.lat == r.lat and r.lat is not None:          # drop far-away same-name places (other branches)
            c = [i for i in c if not (lat[i] == lat[i]) or 12742000 * math.asin(math.sqrt(
                math.sin(math.radians(lat[i] - r.lat) / 2) ** 2 + math.cos(math.radians(r.lat)) *
                math.cos(math.radians(lat[i])) * math.sin(math.radians(lon[i] - r.lon) / 2) ** 2)) <= 500]
        def _d(i):
            if r.lat != r.lat or r.lat is None or lat[i] != lat[i]:
                return 9999
            return 12742000 * math.asin(math.sqrt(math.sin(math.radians(lat[i] - r.lat) / 2) ** 2 + math.cos(
                math.radians(r.lat)) * math.cos(math.radians(lat[i])) * math.sin(math.radians(lon[i] - r.lon) / 2) ** 2))
        scored = sorted(c, key=lambda i: (_d(i) > 15, -N.name_sim(r.nm or "", names[i])))
        out[r.venue_id] = scored[:k]
    return out


def show_residual(tag="r1", start=0, end=80):
    V = _venues()
    s = pd.read_parquet(WORK / f"audit_{tag}.parquet").iloc[start:end]
    cand = candidates(s, V)
    for r in s.itertuples():
        cs = cand[r.venue_id]
        print(f"{r.aid} {r.name} @{r.address or '-'} [{','.join(json.loads(r.sources))}]"
              f"{' web=' + str(N.host_of(r.website)) if r.website else ''}{' ph' + str(r.phone)[-7:] if r.phone else ''}")
        for i in cs:
            c = V.loc[i]
            d = "-"
            if r.lat == r.lat and c["lat"] == c["lat"] and r.lat is not None and c["lat"] is not None:
                d = f"{12742000 * math.asin(math.sqrt(math.sin(math.radians(c['lat'] - r.lat) / 2) ** 2 + math.cos(math.radians(r.lat)) * math.cos(math.radians(c['lat'])) * math.sin(math.radians(c['lon'] - r.lon) / 2) ** 2)):.0f}m"
            print(f"     ~ {c['name']} @{c['address'] or '-'} {d} [{','.join(json.loads(c['sources']))}]"
                  f"{' web=' + str(N.host_of(c['website'])) if c['website'] else ''}"
                  f"{' ph' + str(c['phone'])[-7:] if c['phone'] else ''}")


def sample_merges(n=220, seed=33, tag="f1"):
    V = _venues()
    M = V[V["n_members"] > 1].copy()
    M["strat_st"] = M["stype"]
    M["strat_m"] = M["music_candidate"].map({True: "M", False: "o"})
    M["strat_sz"] = pd.cut(M["n_members"], [1, 2, 4, 10_000], labels=["2", "3-4", "5+"]).astype(str)
    s = _alloc(M, n, ["strat_m", "strat_sz"], seed).reset_index(drop=True)
    s["aid"] = [f"{tag}-{i:03d}" for i in range(len(s))]
    s.to_parquet(WORK / f"audit_{tag}.parquet", index=False)
    print(len(s), s.groupby(["strat_m", "strat_sz"]).size().to_dict())
    return s


def show_merges(tag="f1", start=0, end=60, max_members=8):
    s = pd.read_parquet(WORK / f"audit_{tag}.parquet").iloc[start:end]
    L = pd.read_parquet(OUT / "links.parquet")
    L = L[L["venue_id"].isin(set(s["venue_id"])) & (L["role"] == "member")]
    R = pd.read_parquet(WORK / "recs.parquet", columns=["obs_id", "source", "name", "addr_key", "unit",
                                                         "phone_n", "site", "bin_n", "lic_start", "lic_end"])
    L = L.merge(R, on="obs_id")
    for r in s.itertuples():
        g = L[L["venue_id"] == r.venue_id]
        # collapse identical (source,name,addr) lines
        g2 = g.groupby(["source", "name", "addr_key"], dropna=False).agg(
            n=("obs_id", "size"), m=("method", lambda x: ",".join(sorted(set(x)))),
            ph=("phone_n", lambda x: next((v[-7:] for v in x if isinstance(v, str)), "")),
            site=("site", lambda x: next((v for v in x if isinstance(v, str)), "")),
            lic=("lic_start", lambda x: next((v[:4] for v in x if isinstance(v, str)), ""))).reset_index()
        print(f"{r.aid} n={r.n_members} {r.name}")
        for x in g2.head(max_members).itertuples():
            print(f"     {x.source}: {x.name} @{x.addr_key or '-'} {x.ph} {x.site} {x.lic} x{x.n} ({x.m})")
        if len(g2) > max_members:
            print(f"     ... {len(g2) - max_members} more distinct lines")


def record(tag, kind, judg: dict[str, tuple[str, str]], iteration=1):
    path = WORK / f"audit_judgements_{kind}.parquet"
    old = pd.read_parquet(path) if path.exists() else pd.DataFrame()
    s = pd.read_parquet(WORK / f"audit_{tag}.parquet").set_index("aid")
    rows = [dict(aid=a, venue_id=s.at[a, "venue_id"], verdict=v, note=n[:200], w=s.at[a, "w"],
                 iteration=iteration, tag=tag) for a, (v, n) in judg.items()]
    new = pd.DataFrame(rows)
    out = pd.concat([old[~old["aid"].isin(new["aid"])] if len(old) else old, new], ignore_index=True)
    out.to_parquet(path, index=False)
    print(kind, "recorded", len(new), "total", len(out), out[out.tag == tag]["verdict"].value_counts().to_dict())


def rates(tag_r, tag_f):
    out = {}
    for kind, tag, bad in (("residual", tag_r, "dup"), ("falsemerge", tag_f, "bad")):
        j = pd.read_parquet(WORK / f"audit_judgements_{kind}.parquet")
        j = j[j["tag"] == tag]
        k, n = int((j["verdict"] == bad).sum()), len(j)
        p, lo, hi = N.wilson(k, n)
        pw = float((j["w"] * (j["verdict"] == bad)).sum() / j["w"].sum())
        out[kind] = dict(k=k, n=n, rate=round(p, 4), wilson_lo=round(lo, 4), wilson_hi=round(hi, 4),
                         weighted_rate=round(pw, 4))
    print(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "sample":
        sample_residual(tag=sys.argv[2])
        sample_merges(tag=sys.argv[3])
    elif cmd == "showr":
        show_residual(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
    elif cmd == "showf":
        show_merges(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
    elif cmd == "rates":
        rates(sys.argv[2], sys.argv[3])
