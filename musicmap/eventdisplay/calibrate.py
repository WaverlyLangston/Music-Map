"""Calibrate map fit (logistic model on Claude's labels) and per-field display thresholds.

  python -m musicmap.eventdisplay.calibrate fit       # review/fit_labels.csv -> review/fit_model.json
  python -m musicmap.eventdisplay.calibrate fields    # review/field_labels.csv -> review/thresholds.json
"""
from __future__ import annotations

import json
import sys

import numpy as np
import pandas as pd

from musicmap.eventdisplay.common import OUT, REVIEW, wilson
from musicmap.eventdisplay.fit import W0

AUDIT_HOLDOUT = 3   # the current audit is never used for training


def fit():
    lab = pd.read_csv(REVIEW / "fit_labels.csv")[["event_id", "label"]]
    for a in sorted(REVIEW.glob("audit_*.csv")):
        if a.name.endswith("_rates.csv") or a.name == f"audit_{AUDIT_HOLDOUT}.csv":
            continue
        x = pd.read_csv(a)[["event_id", "fit"]].rename(columns={"fit": "label"})
        lab = pd.concat([lab, x])
    lab = lab.drop_duplicates("event_id", keep="last")
    fm = pd.read_parquet(OUT / "map_fit.parquet")
    d = lab.merge(fm, on="event_id")
    d = d[d["fit_category"].fillna("") != "outside NYC"]   # outside-NYC rule events are not part of the model
    feats = [k for k in W0 if k != "bias"]
    X = np.array([[json.loads(f).get(k, 0) for k in feats] for f in d["features"]], dtype=float)
    y_in = (d["label"] == "in").astype(int).values
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import StratifiedKFold
    # borderline counts as "not in" for the fit model (a fit event must be truly in scope)
    w = np.where(d["label"] == "borderline", 0.6, 1.0)
    C = 0.8
    cv = np.zeros(len(d))
    for tr, te in StratifiedKFold(5, shuffle=True, random_state=6).split(X, y_in):
        m = LogisticRegression(C=C, max_iter=2000).fit(X[tr], y_in[tr], sample_weight=w[tr])
        cv[te] = m.predict_proba(X[te])[:, 1]
    m = LogisticRegression(C=C, max_iter=2000).fit(X, y_in, sample_weight=w)
    weights = {"bias": float(m.intercept_[0]), **{k: float(c) for k, c in zip(feats, m.coef_[0])}}
    d = d.assign(p=cv)

    def prec_above(t):
        s = d[d.p >= t]
        return (s.label == "in").sum(), len(s)

    def outrate_below(t):
        s = d[d.p < t]
        return (s.label == "out").sum(), len(s)
    grid = np.round(np.arange(0.30, 0.995, 0.01), 2)
    t_fit = next((t for t in grid if prec_above(t)[1] >= 15 and wilson(*prec_above(t))[0] >= 0.985), 0.97)
    t_likely = next((t for t in grid if prec_above(t)[1] >= 15 and wilson(*prec_above(t))[0] >= 0.97), t_fit)
    t_likely = min(t_likely, t_fit)
    grid_d = grid[::-1]
    t_out = next((t for t in grid_d if outrate_below(t)[1] >= 15 and wilson(*outrate_below(t))[0] >= 0.97), 0.05)
    t_unl = next((t for t in grid_d if outrate_below(t)[1] >= 15 and wilson(*outrate_below(t))[0] >= 0.85), t_out)
    t_unl = max(t_unl, t_out)
    t_border = max(t_unl, min(t_likely - 0.05, 0.5))
    thr = {"fit": float(t_fit), "likely_fit": float(t_likely), "borderline": float(t_border),
           "unlikely_fit": float(t_out if t_unl == t_out else t_unl)}
    thr["unlikely_fit"] = float(t_out)
    # borderline band: where Claude's labels are mixed (below likely_fit, above the clearly-out zone)
    thr["borderline"] = float(max(t_out + 0.05, min(0.45, t_likely - 0.1)))
    REVIEW.mkdir(parents=True, exist_ok=True)
    (REVIEW / "fit_model.json").write_text(json.dumps({"weights": weights, "thresholds": thr, "C": C,
                                                       "n_labels": int(len(d))}, indent=1))
    k, n = prec_above(thr["likely_fit"])
    k2, n2 = outrate_below(thr["unlikely_fit"])
    print("thresholds", thr)
    print(f"CV: displayable in-rate {k}/{n} {wilson(k, n)}; out-rate below out {k2}/{n2} {wilson(k2, n2)}")
    print("weights", {k: round(v, 2) for k, v in sorted(weights.items(), key=lambda x: -abs(x[1]))})
    return thr


if __name__ == "__main__":
    {"fit": fit}[sys.argv[1]]()
