"""Stage 7b: calibrate a pair classifier on Claude's in-session labels, then decide every pair.

Order of authority: Claude's own label for the pair > deterministic rules (keys, links, cannot-links, siblings,
parent-child) > classifier for rule-borderline pairs (match / non-match above calibrated thresholds, otherwise
'unsure', never linked).

Writes data/eventdedupe/work/decided.parquet and data/eventdedupe/pair_decisions.parquet.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.model_selection import StratifiedKFold, cross_val_predict

from .prep import OUT, WORK
from .review import labels

FEATS = ["venue", "gap", "sgap", "same_night", "same_source", "head_eq", "ovl", "n_shared_perf", "np_l", "np_r",
         "tjac", "tset", "tsort", "title_eq", "title_sq", "head_in_title", "perf_in_title", "same_plat",
         "plat_conflict", "p", "link", "multiset", "date_only_l", "date_only_r", "series_eq", "fest_l", "fest_r",
         "allev", "placeholder", "clock_both", "title_conflict", "daytime_conflict", "plat_soft", "eb_series_link", "title_generic", "perf_link_eq", "venue_link_eq"]
LABEL_MAP = {"m": "match", "n": "nonmatch", "s": "sibling", "pc": "parent_child", "u": "unsure"}
TARGET_PREC = 0.95      # classifier match threshold: CV precision at or above this
TARGET_MISS = 0.03      # classifier non-match threshold: share of true matches below it


def X(f: pd.DataFrame) -> pd.DataFrame:
    d = f.copy()
    d["allev"] = (d.src_l == "allevents") | (d.src_r == "allevents")
    d["placeholder"] = (d.kind_l == "placeholder") | (d.kind_r == "placeholder")
    d["clock_both"] = d.clock_l & d.clock_r
    out = d[FEATS].copy()
    for c in out.columns:
        out[c] = pd.to_numeric(out[c], errors="coerce").astype(float)
    return out


def thresholds(y, p):
    order = np.argsort(-p)
    ys, ps = y[order], p[order]
    tp = np.cumsum(ys)
    prec = tp / np.arange(1, len(ys) + 1)
    t_hi = 1.01
    for i in range(len(ps)):
        if prec[i] >= TARGET_PREC and tp[i] >= 10:
            t_hi = ps[i]
    # lowest threshold t_lo such that the share of matches with p < t_lo is <= TARGET_MISS
    pos = np.sort(p[y == 1])
    k = int(np.floor(TARGET_MISS * len(pos)))
    t_lo = pos[k] if len(pos) else 0.0
    # precision at t_hi recomputed
    sel = p >= t_hi
    return float(t_hi), float(t_lo), float(y[sel].mean()) if sel.any() else float("nan"), int(sel.sum())


def run(iteration: int):
    f = pd.read_parquet(WORK / "pairs.parquet")
    lab = labels()
    lab = lab[lab.l.notna()]
    lab["dec"] = lab.label.map(LABEL_MAP)
    # latest label wins for a pair
    lab = lab.sort_values("iteration").drop_duplicates(["l", "r"], keep="last")
    tr = f.merge(lab[["l", "r", "dec"]], on=["l", "r"], how="inner")
    tr = tr[tr.dec != "unsure"]
    y = (tr.dec == "match").astype(int).values
    Xtr = X(tr)
    # pairs Claude labelled in earlier windows: those observations are archived, so their features are kept in the model
    # folder (one file per window, 2026-12-16). A pair labelled in this window counts once.
    cur = set(zip(tr.l, tr.r))
    for fp in sorted((OUT / "model/training_pairs").glob("*.parquet")):
        T = pd.read_parquet(fp)
        T = T[[k not in cur for k in zip(T.l, T.r)]]
        Xtr = pd.concat([Xtr, T[FEATS].astype(float)], ignore_index=True)
        y = np.concatenate([y, T.is_match.values.astype(int)])
    clf = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.08, max_leaf_nodes=15, min_samples_leaf=8,
                                         random_state=7)
    cv = StratifiedKFold(5, shuffle=True, random_state=7)
    pcv = cross_val_predict(clf, Xtr, y, cv=cv, method="predict_proba")[:, 1]
    t_hi, t_lo, prec_hi, n_hi = thresholds(y, pcv)
    miss_lo = float(((pcv < t_lo) & (y == 1)).sum() / max(1, y.sum()))
    clf.fit(Xtr, y)
    f["p_cal"] = clf.predict_proba(X(f))[:, 1]
    cal = dict(iteration=iteration, n_train=int(len(y)), n_pos=int(y.sum()), t_match=t_hi, t_nonmatch=t_lo,
               cv_precision_at_t_match=prec_hi, cv_n_at_t_match=n_hi, cv_miss_below_t_nonmatch=miss_lo)
    print("calibration:", cal)
    # decisions
    f["decision"], f["party"], f["dreason"] = None, None, f.reason
    ruled = ~f.rule.isin(["borderline", "review_conflict"]) & ~(
        (f.rule == "cannot") & f.reason.str.startswith("same act at different venues"))
    f.loc[ruled, "decision"] = f.loc[ruled, "rule"].replace({"match_time_conflict": "match", "match_ws": "match"})
    f.loc[ruled, "party"] = np.where(f.loc[ruled, "link"], "link", "rule")
    f.loc[ruled & (f.rule == "match_ws"), "party"] = "rule_ws"
    f.loc[ruled & f.reason.str.startswith("Eventbrite series page"), "party"] = "link"
    f.loc[ruled & f.reason.str.startswith("same source event id"), "party"] = "key"
    bd = ~ruled
    # the model may only link a pair that carries some identity evidence of its own (title, act or link);
    # same venue + same night alone is not enough (multi-room venues, umbrella listings, nightly parties)
    ident = f.title_eq | f.title_sq | (f.tsort.fillna(0) >= 0.8) | (f.tjac >= 0.5) | f.head_eq | \
        (f.ovl.fillna(0) >= 0.5) | f.head_in_title | f.perf_in_title | f.link
    ident = ident & ~(f.title_generic & ~f.head_eq & ~(f.ovl.fillna(0) >= 0.5)) & ~(f.title_conflict & ~f.head_eq & ~(f.ovl.fillna(0) >= 0.5)) & ~f.daytime_conflict
    m_hi = bd & (f.p_cal >= t_hi) & (f.venue >= 1) & ident
    m_lo = bd & (f.p_cal < t_lo)
    f.loc[m_hi, ["decision", "party"]] = ["match", "model"]
    f.loc[m_lo, ["decision", "party"]] = ["nonmatch", "model"]
    # cannot-link candidates the model does not clear stay cannot
    cc = bd & f.decision.isna() & (f.rule == "cannot")
    f.loc[cc, ["decision", "party"]] = ["cannot", "rule"]
    f.loc[bd & f.decision.isna(), ["decision", "party"]] = ["unsure", "model"]
    # Claude overrides
    f = f.merge(lab[["l", "r", "dec", "reason", "iteration"]].rename(
        columns={"dec": "claude", "reason": "claude_reason", "iteration": "claude_iter"}), on=["l", "r"], how="left")
    cl = f.claude.notna()
    f.loc[cl, "decision"] = f.loc[cl, "claude"]
    f.loc[cl, "party"] = "claude"
    f.loc[cl, "dreason"] = f.loc[cl, "claude_reason"]
    f["iteration"] = iteration
    f.to_parquet(WORK / "decided.parquet", index=False)
    (OUT / "work").mkdir(exist_ok=True)
    (WORK / f"calibration_{iteration}.json").write_text(json.dumps(cal, indent=1))
    print(f.groupby(["decision", "party"]).size().to_string())
    # agreement of rules with Claude where both exist
    both = f[cl & ruled]
    print("rule vs claude on labelled rule-decided pairs:",
          pd.crosstab(both.rule.replace({"match_time_conflict": "match", "match_ws": "match"}), both.claude).to_string())
    pd_out = f[["l", "r", "src_l", "src_r", "venue", "gap", "head_eq", "ovl", "tjac", "tsort", "link", "p", "p_cal",
                "rule", "decision", "party", "dreason", "iteration"]].rename(
        columns={"l": "obs_l", "r": "obs_r", "dreason": "reason", "p": "splink_p", "p_cal": "model_p"})
    pd_out["reason"] = pd_out.reason.astype(str).str[:200]
    pd_out = pd_out[pd_out.decision != "nonmatch" | (pd_out.party != "rule")] if False else pd_out
    pd_out.to_parquet(OUT / "pair_decisions.parquet", index=False)
    return f, cal


if __name__ == "__main__":
    import sys
    run(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
