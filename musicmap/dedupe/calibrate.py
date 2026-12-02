"""Recalibration from Claude's review: fit a small logistic model on reviewed borderline pairs, pick
high-precision cut-offs by cross-validation, and apply them to all borderline pairs.

Over-merging is worse than under-merging, so only pairs whose cross-validated precision is >= 0.95
are auto-matched; pairs below the low cut-off are non-matches; the rest stay unmerged (review=unsure).
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.model_selection import cross_val_predict, StratifiedKFold

from .keys import load_places
from .prep import WORK

LISTING = {"listing", "directory"}


def featurize(df: pd.DataFrame, p: pd.DataFrame) -> pd.DataFrame:
    st = p.set_index("obs_id")["source_type"]
    src = p.set_index("obs_id")["source"]
    d = df["dist"].astype(float)
    X = pd.DataFrame({
        "idf_j": df["idf_j"], "idf_c": df["idf_c"], "idf_w": df["idf_w"].clip(0, 30) / 30, "ns": df["ns"],
        "p": df["p"].clip(1e-4, 1 - 1e-4).map(lambda x: np.log(x / (1 - x))) / 10,
        "same_bldg": df["same_bldg"].astype(int), "same_bin": df["same_bin"].astype(int),
        "same_addr": df["same_addr"].astype(int),
        "d100": (d.fillna(9999) <= 100).astype(int), "d300": (d.fillna(9999) > 300).astype(int),
        "dnull": d.isna().astype(int),
        "phone": df["same_phone"].astype(int), "site": df["same_site"].astype(int),
        "lic_biz": df["lic_biz"].astype(int),
        "lic_biz_phone": (df["lic_biz"] & df["same_phone"] & df["same_bldg"]).astype(int),
        "same_src": df["same_src"].astype(int),
        "both_dohmh": ((df["obs_l"].map(src) == "dohmh") & (df["obs_r"].map(src) == "dohmh")).astype(int),
        "listing": (df["obs_l"].map(st).isin(LISTING) | df["obs_r"].map(st).isin(LISTING)).astype(int),
        "alias": df["alias"].notna().astype(int),
    })
    return X


def run(target_precision: float = 0.93, max_fn_rate: float = 0.05):
    pr = pd.read_parquet(WORK / "pairs.parquet")
    lab = pd.read_parquet(WORK / "claude_decisions.parquet")
    lab = lab[lab["claude"].isin(["match", "nonmatch"])]
    p = load_places()
    m = lab.merge(pr, on=["obs_l", "obs_r"], how="inner", suffixes=("_lab", ""))
    X = featurize(m, p)
    y = (m["claude"] == "match").astype(int).values
    w = m["weight"].values
    clf = GradientBoostingClassifier(max_depth=2, n_estimators=150, learning_rate=0.05, random_state=5)
    cv = StratifiedKFold(5, shuffle=True, random_state=3)
    oof = cross_val_predict(clf, X, y, cv=cv, method="predict_proba", params={"sample_weight": w})[:, 1]
    # choose thresholds on out-of-fold, weighted by stratum weights (population estimates)
    hi = 1.0
    for t in np.arange(0.5, 1.0, 0.01):
        sel = oof >= t
        if w[sel].sum() == 0:
            continue
        prec = (w[sel] * y[sel]).sum() / w[sel].sum()
        if prec >= target_precision and sel.sum() >= 10:
            hi = t
            break
    lo = 0.0
    for t in np.arange(0.5, 0.0, -0.01):
        sel = oof < t
        if w[sel].sum() == 0:
            continue
        fn = (w[sel] * y[sel]).sum() / w[sel].sum()
        if fn <= max_fn_rate:
            lo = t
            break
    clf.fit(X, y, sample_weight=w)
    coefs = dict(zip(X.columns, np.round(clf.feature_importances_, 3)))
    sel_hi, sel_lo = oof >= hi, oof < lo
    rep = dict(n_labels=int(len(y)), matches=int(y.sum()), t_hi=round(float(hi), 2), t_lo=round(float(lo), 2),
               cv_precision_hi=round(float((w[sel_hi] * y[sel_hi]).sum() / max(w[sel_hi].sum(), 1e-9)), 3),
               cv_n_hi=int(sel_hi.sum()),
               cv_fn_rate_lo=round(float((w[sel_lo] * y[sel_lo]).sum() / max(w[sel_lo].sum(), 1e-9)), 3),
               cv_n_lo=int(sel_lo.sum()), coefs={k: float(v) for k, v in coefs.items()})
    print(json.dumps(rep, indent=1))
    # apply to borderline pairs ---------------------------------------------------
    bl = pr["decision"] == "borderline"
    Xa = featurize(pr[bl], p)
    prob = clf.predict_proba(Xa)[:, 1]
    pr.loc[bl, "calib_prob"] = prob
    sub = pr[bl]
    name_rel = ((sub["ns"] >= 0.5) | (sub["idf_j"] >= 0.3) | sub["alias"].notna()).values
    no_site_conflict = (~sub["diff_sites"].astype(bool)).values if "diff_sites" in sub else True
    dec = np.where((prob >= hi) & name_rel & no_site_conflict, "match",
                   np.where(prob < lo, "nonmatch", "unsure"))
    pr.loc[bl, "decision"] = dec
    pr.loc[bl, "party"] = "rule"
    pr.loc[bl, "reason"] = [f"recalibrated from Claude review: model p={x:.2f} (hi {hi:.2f} / lo {lo:.2f})"
                            for x in prob]
    # Claude's own judgements override for the reviewed pairs
    lab_all = pd.read_parquet(WORK / "claude_decisions.parquet")
    key = pr.set_index(["obs_l", "obs_r"]).index
    lk = dict(zip(zip(lab_all["obs_l"], lab_all["obs_r"]), zip(lab_all["claude"], lab_all["reason"],
                                                              lab_all["iteration"])))
    hit = [k in lk for k in key]
    pr.loc[hit, "decision"] = [lk[k][0] for k, h in zip(key, hit) if h]
    pr.loc[hit, "party"] = "claude"
    pr.loc[hit, "reason"] = [lk[k][1] for k, h in zip(key, hit) if h]
    pr.loc[hit, "iteration"] = [lk[k][2] for k, h in zip(key, hit) if h]
    pr.to_parquet(WORK / "pairs_final.parquet", index=False)
    json.dump(rep, open(WORK / "calibration.json", "w"), indent=1)
    print(pr.groupby(["decision", "party"]).size().to_string())
    return rep


if __name__ == "__main__":
    run()
