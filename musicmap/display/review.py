"""In-session review of hard cases and threshold calibration.

sample()     stratified hard-case sample (~300): conflicting names, phones without agreement, website checks that
             disagree with the collected data, addresses > 150 m apart / several buildings.
cards(ids)   compact text card per case with every stored value and the fetched page (for judging).
calibrate()  per field, the lowest show threshold at which judged precision of shown values (Wilson 95% lower
             bound, unclear counted as wrong) stays >= 0.93, preferring >= 0.97 point precision.
Judgements live in data/display/review/judgements.csv: venue_id, field, value, verdict (correct|wrong|unclear),
note, round. They are Claude's own judgements, not a person's.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from .candidates import load
from .common import OUT, REVIEW, WORK, wilson

STRATA = {"name_conflict": 80, "phone_noagree": 75, "web_disagree": 80, "addr_far": 70}


def _frames():
    F = pd.read_parquet(OUT / "display_fields.parquet")
    X = pd.read_parquet(WORK / "field_extra.parquet")
    VD = pd.read_parquet(OUT / "venue_display.parquet")
    return F, X, VD


def sample(seed: int = 7) -> pd.DataFrame:
    F, X, VD = _frames()
    kind = VD.set_index("venue_id")["entity_kind"]
    FX = F.merge(X, on=["venue_id", "field"], how="left")
    FX["kind"] = FX["venue_id"].map(kind)
    FX = FX[FX["kind"].isin(["business", "outdoor_or_civic_place"]) & FX["value"].notna()]
    pools = {
        "name_conflict": FX[(FX.field == "name") & (FX.second > 0)],
        "phone_noagree": FX[(FX.field == "phone") & ((FX.alternatives_n > 0) | (FX.sources.map(len) <= 1))],
        "web_disagree": FX[(FX.field == "website") & (FX.site_status.isin(["dead", "parked", "blocked"]) |
                                                      (FX.name_agrees == False) | FX.rejected.notna())],  # noqa: E712
        "addr_far": FX[(FX.field == "address") & FX["flags"].fillna("").str.contains("far_from|multi_building")],
    }
    out = []
    for k, n in STRATA.items():
        P = pools[k]
        # spread over confidence so the threshold region is covered
        P = P.assign(band=pd.cut(P["confidence"], [-0.01, 0.3, 0.5, 0.6, 0.7, 0.8, 0.9, 1.01]))
        s = P.groupby("band", observed=True, group_keys=False).apply(
            lambda g: g.sample(min(len(g), max(1, n // 7 + 1)), random_state=seed))
        s = s.sample(min(n, len(s)), random_state=seed).assign(stratum=k, pool_n=len(P))
        out.append(s[["venue_id", "field", "value", "display_value", "confidence", "stratum", "pool_n"]])
    S = pd.concat(out, ignore_index=True)
    REVIEW.mkdir(parents=True, exist_ok=True)
    S.to_csv(REVIEW / "hardcase_sample.csv", index=False)
    print(S.groupby("stratum").size().to_string())
    return S


def cards(venue_ids, fields=None, width=110) -> str:
    C = load()
    F, X, VD = _frames()
    SC = pd.read_parquet(OUT / "site_checks.parquet")
    SC["h"] = SC["url"].str.replace(r"^https?://(www\.)?", "", regex=True).str.split("/").str[0]
    out = []
    for vid in venue_ids:
        v = C["venues"].set_index("venue_id").loc[vid]
        lines = [f"## {vid} [{v.entity_kind}] {v.v_borough} status={v.status}"]
        n = C["name"][C["name"].venue_id == vid]
        g = n.groupby("value").agg(src=("source", lambda s: ",".join(sorted(set(s)))), k=("kind", lambda s: ",".join(sorted(set(s))))).reset_index()
        lines.append("  names: " + " | ".join(f"{r.value} [{r.src}:{r.k}]" for r in g.itertuples())[:900])
        a = C["address"][(C["address"].venue_id == vid) & C["address"]["addr_key"].notna()]
        if len(a):
            ga = a.groupby("addr_key").agg(src=("source", lambda s: ",".join(sorted(set(s)))), bin=("bin_n", "first"),
                                           geo=("geo_ok", "any"), lat=("lat_n", "median"), lon=("lon_n", "median")).reset_index()
            lines.append("  addrs: " + " | ".join(f"{r.addr_key} [{r.src}] bin={r.bin} geo={int(r.geo)} @{r.lat:.4f},{r.lon:.4f}"
                                                   for r in ga.itertuples())[:700])
        p = C["phone"][C["phone"].venue_id == vid]
        if len(p):
            gp = p.groupby("value")["source"].agg(lambda s: ",".join(sorted(set(s))))
            lines.append("  phones: " + " | ".join(f"{k} [{s}]" for k, s in gp.items()))
        w = C["website"][C["website"].venue_id == vid]
        if len(w):
            gw = w.groupby("value")["source"].agg(lambda s: ",".join(sorted(set(s))))
            lines.append("  webs: " + " | ".join(f"{k} [{s}]" for k, s in gw.items())[:600])
            hosts = {str(u).split("://")[-1].removeprefix("www.").split("/")[0] for u in w["value"]}
            for r in SC[SC["h"].isin(hosts)].itertuples():
                lines.append(f"    site {r.h}: {r.status_code} {r.check_source} blocked={r.blocked} "
                             f"title={str(r.title)[:80]!r} ld={r.ld_name!r} tel={r.tel_links}")
        f = F[F.venue_id == vid].merge(X, on=["venue_id", "field"], how="left")
        for r in f.itertuples():
            if fields and r.field not in fields:
                continue
            lines.append(f"  -> {r.field}: {r.display_value!r} c={r.confidence:.2f} show={r.show} | {r.reason}")
        out.append("\n".join(lines))
    return "\n".join(out)


def judgements() -> pd.DataFrame:
    p = REVIEW / "judgements.csv"
    return pd.read_csv(p) if p.exists() else pd.DataFrame(columns=["venue_id", "field", "value", "verdict", "note", "round"])


def calibrate(target_p: float = 0.90, min_n: int = 15) -> dict:
    """Uses the hard-case judgements joined to the *current* confidences.

    The hard cases are too few for a Wilson lower bound of 0.93 at any threshold (that needs ~50 all-correct
    values), so the rule here is: the lowest threshold with no *wrong* value at or above it, at least `min_n`
    judged values, and point precision >= target_p with "unclear" counted as not correct. The fresh random audit
    (audit.py) then tests the 97% / Wilson-93% target on the values actually shown."""
    J = judgements()
    J = J[J["round"].astype(str).str.startswith("review")]
    F = pd.read_parquet(OUT / "display_fields.parquet")[["venue_id", "field", "confidence", "display_value"]]
    D = J.merge(F, on=["venue_id", "field"], how="left")
    res = {}
    for f in ["name", "address", "phone", "website"]:
        d = D[D.field == f].sort_values("confidence", ascending=False)
        d = d[d["display_value"].astype(str) == d["value"].astype(str)]   # judgement still applies to the chosen value
        best = None
        for t in np.round(np.arange(0.30, 0.96, 0.01), 2):
            s = d[d.confidence >= t]
            if len(s) < min_n:
                continue
            k = int((s.verdict == "correct").sum())
            w = int((s.verdict == "wrong").sum())
            p, lb, ub = wilson(k, len(s))
            if w == 0 and p >= target_p:
                best = (float(t), len(s), k, round(p, 3), round(lb, 3))
                break
        res[f] = best
    th = {f: (v[0] if v else 0.95) for f, v in res.items()}
    th["coords"] = th["address"]
    REVIEW.mkdir(parents=True, exist_ok=True)
    (REVIEW / "thresholds.json").write_text(json.dumps({"thresholds": th, "detail": res}, indent=1))
    print(json.dumps(res, indent=1))
    return th
