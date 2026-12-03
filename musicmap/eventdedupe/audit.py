"""Stage 10: self-audit (Claude judges in-session; rates are self-estimates).

  python -m musicmap.eventdedupe.audit sample <iter>   -> work/audit_<iter>_{resid,merge,dates}_<k>.txt
  judgements written by Claude to data/eventdedupe/review/audit_<iter>.csv  (id,kind,label,reason)
     resid:  d = has a duplicate elsewhere, ok = none
     merge:  ok = one performance; fm = different performances merged; fs = two sets of one night merged;
             fp = parent and child listing merged
     dates:  seller = ticketing page's value right; other = the other value right; unk
  python -m musicmap.eventdedupe.audit rates <iter>
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from .norm import wilson
from .prep import OUT, WORK
from .review import REV, t


def load():
    E = pd.read_parquet(OUT / "events.parquet")
    L = pd.read_parquet(OUT / "links.parquet")
    o = pd.read_parquet(WORK / "recs.parquet").merge(L[["event_obs_id", "event_id"]], left_on="obs_id",
                                                     right_on="event_obs_id")
    return E, L, o


def oline(r):
    tm = t(r.start_local, 16)[11:] or "--:--"
    return (f"{r.source[:6]:6}|{t(r.title, 58)}|{r.night[5:]} {tm}|{t(r.venue_name, 24)}|"
            f"{t(', '.join(list(r.pnames)[:4]), 48)}")


def week(d):
    return min(4, (int(d[8:10]) - 1) // 7) if isinstance(d, str) else -1


def sample(it: int, n_resid=320, n_merge=220):
    rng = np.random.default_rng(1000 + it)
    E, L, o = load()
    E = E[E.event_kind != "parent_series"].copy()
    first = o.sort_values(["fetched_at"]).groupby("event_id").head(1).set_index("event_id")
    E["src"] = E.event_id.map(first.source)
    E["wk"] = E.date.map(week)
    E["multi"] = E.n_sources > 1
    E["ph"] = E.event_kind == "listing_only"
    # residual duplicates: stratify by first source x single/multi, proportional with a floor of 4 per stratum
    E["stratum"] = E.src + "|" + np.where(E.multi, "multi", "single") + "|" + np.where(E.ph, "ph", "perf")
    sizes = E.stratum.value_counts()
    alloc = (sizes / sizes.sum() * n_resid).round().astype(int).clip(lower=4)
    alloc = np.minimum(alloc, sizes)
    picks = []
    for s, k in alloc.items():
        ids = E[E.stratum == s].event_id.values
        picks += list(rng.choice(ids, size=int(k), replace=False))
    R = E.set_index("event_id").loc[picks].reset_index()
    R["weight"] = R.stratum.map(sizes / alloc)
    # candidates: other events on the same night +-1 sharing venue group/umbrella/BIN, a performer key or a title token
    ev = o.groupby("event_id")
    o_n = o.copy()
    o_n["nightd"] = pd.to_datetime(o_n.night)
    out = []
    for i, r in enumerate(R.itertuples(index=False)):
        g = ev.get_group(r.event_id)
        nights = set(pd.to_datetime(g.night))
        nn = {n + pd.Timedelta(days=dd) for n in nights for dd in (-1, 0, 1)}
        cand = o_n[o_n.nightd.isin(nn) & (o_n.event_id != r.event_id)]
        vg = set(g.vgroup.dropna()) | {"u:" + x for x in g.umbrella.dropna()}
        bins = set(g.bin.dropna())
        pk = {k for ks in g.pkeys for k in ks}
        toks = {x for ts in g.title_toks for x in ts if len(x) >= 4}
        sc = []
        for c in cand.itertuples(index=False):
            s = 0
            if c.vgroup in vg or ("u:" + c.umbrella if isinstance(c.umbrella, str) else None) in vg:
                s += 2
            if c.bin in bins:
                s += 1
            if pk & set(c.pkeys):
                s += 3
            tt = toks & set(c.title_toks)
            s += min(3, len(tt))
            if s >= 3:
                sc.append((s, c.event_id))
        best = {}
        for s, e in sc:
            best[e] = max(best.get(e, 0), s)
        top = sorted(best.items(), key=lambda x: -x[1])[:4]
        rid = f"R{i:03d}"
        out.append(f"#{rid} {r.stratum}  ({r.n_obs} obs)")
        for x in g.itertuples(index=False):
            out.append("   = " + oline(x))
        for e, s in top:
            c0 = ev.get_group(e).iloc[0]
            out.append(f"   ? [{s}] {e[-6:]} " + oline(c0))
        R.loc[i, "rid"] = rid
        R.loc[i, "n_cand"] = len(top)
    R.to_parquet(WORK / f"audit_resid_{it}.parquet", index=False)
    for k in range(0, len(out), 400):
        pass
    _write(out, f"audit_{it}_resid")
    # false merges: multi-observation events, stratified by size band and source mix
    M = E[E.n_obs > 1].copy()
    M["band"] = np.where(M.n_obs == 2, "2", np.where(M.n_obs <= 4, "3-4", "5+")) + "|" + np.where(
        M.review == "claude", "claude", "auto")
    msz = M.band.value_counts()
    malloc = np.minimum((msz / msz.sum() * n_merge).round().astype(int).clip(lower=10), msz)
    mp = []
    for b, k in malloc.items():
        mp += list(rng.choice(M[M.band == b].event_id.values, size=int(k), replace=False))
    MS = M.set_index("event_id").loc[mp].reset_index()
    MS["weight"] = MS.band.map(msz / malloc)
    out = []
    for i, r in enumerate(MS.itertuples(index=False)):
        mid = f"M{i:03d}"
        MS.loc[i, "mid"] = mid
        out.append(f"#{mid} {r.band} {r.event_kind}")
        for x in ev.get_group(r.event_id).itertuples(index=False):
            out.append("   = " + oline(x))
    MS.to_parquet(WORK / f"audit_merge_{it}.parquet", index=False)
    _write(out, f"audit_{it}_merge")
    # dates: all conflicts if fewer than 100
    C = pd.read_parquet(OUT / "date_conflicts.parquet")
    C = C.sample(min(100, len(C)), random_state=it).reset_index(drop=True)
    ob = o.set_index("obs_id")
    out = []
    for i, r in enumerate(C.itertuples(index=False)):
        did = f"D{i:03d}"
        C.loc[i, "did"] = did
        out.append(f"#{did} {r.field} {r.type} seller={r.seller} supports={r.seller_supports}")
        out.append("   a " + oline(ob.loc[r.obs_a]))
        out.append("   b " + oline(ob.loc[r.obs_b]))
    C.to_parquet(WORK / f"audit_dates_{it}.parquet", index=False)
    _write(out, f"audit_{it}_dates")
    print("resid", len(R), "merge", len(MS), "dates", len(C), "| resid with candidates:", int((R.n_cand > 0).sum()))


def _write(lines, stem, per=420):
    k, cur, out = 0, [], []
    for ln in lines:
        if ln.startswith("#") and len(cur) >= per:
            (WORK / f"{stem}_{k}.txt").write_text("\n".join(cur))
            k, cur = k + 1, []
        cur.append(ln)
    if cur:
        (WORK / f"{stem}_{k}.txt").write_text("\n".join(cur))


def rates(it: int):
    a = pd.read_csv(REV / f"audit_{it}.csv", dtype=str, keep_default_na=False)
    R = pd.read_parquet(WORK / f"audit_resid_{it}.parquet")
    M = pd.read_parquet(WORK / f"audit_merge_{it}.parquet")
    lab = dict(zip(a.id, a.label))
    R["lab"] = R.rid.map(lab).fillna("ok")      # events with no candidate shown: no duplicate found
    M["lab"] = M.mid.map(lab).fillna("ok")
    rd = (R.lab == "d")
    fm = M.lab.isin(["fm", "fs", "fp"])
    k, n = int(rd.sum()), len(R)
    p, lo, hi = wilson(k, n)
    pw = float((rd * R.weight).sum() / R.weight.sum())
    k2, n2 = int(fm.sum()), int(M.lab.notna().sum())
    p2, lo2, hi2 = wilson(k2, n2)
    pw2 = float((fm * M.weight).sum() / M.weight[M.lab.notna()].sum())
    res = dict(iteration=it, resid_k=k, resid_n=n, resid_p=p, resid_lo=lo, resid_hi=hi, resid_weighted=pw,
               merge_k=k2, merge_n=n2, merge_p=p2, merge_lo=lo2, merge_hi=hi2, merge_weighted=pw2,
               merge_types=M.lab.value_counts().to_dict())
    D = pd.read_parquet(WORK / f"audit_dates_{it}.parquet")
    D["lab"] = D.did.map(lab)
    res["dates"] = D.lab.value_counts().to_dict()
    res["resid_by_stratum"] = R.groupby(R.stratum.str.split("|").str[0]).lab.apply(lambda s: f"{(s == 'd').sum()}/{len(s)}").to_dict()
    print(res)
    return res, R, M, D


if __name__ == "__main__":
    cmd, it = sys.argv[1], int(sys.argv[2])
    {"sample": sample, "rates": rates}[cmd](it)
