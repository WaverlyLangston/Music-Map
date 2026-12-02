"""Audit of shown display values (self-estimated: Claude built the rules and judges the sample).

draw k     fresh stratified random sample of in-scope venues (by entity kind × borough × source mix),
           written to data/display/review/audit_k.csv; seeds differ per iteration.
summary k  precision of shown values per field (correct / judged, Wilson 95%), with "unclear" counted as
           not correct, plus coverage shown per field over all in-scope venues -> data/display/review/audit_k.json
"""
from __future__ import annotations

import json

import pandas as pd

from .candidates import load
from .common import OUT, REVIEW, wilson
from .review import judgements

ALLOC = {"business": 190, "outdoor_or_civic_place": 50, "event_location": 30, "organization_only": 30}
ALLOC_BIG = {"business": 300, "outdoor_or_civic_place": 50, "event_location": 25, "organization_only": 25}  # iteration 3


def source_mix(srcs: str) -> str:
    import re as _re
    s = set(_re.findall(r"[a-z_]+", srcs or ""))
    if s & {"donyc", "donyc_sitemap", "ohmyrockness", "dice", "songkick", "nycjazzrecord", "timeout", "nycom",
            "bigapplejazz", "musicbrainz", "wikipedia"}:
        return "listing_or_reference"
    if s & {"overture", "osm", "venue_sites"}:
        return "open_or_site"
    return "gov_only"


def draw(k: int) -> pd.DataFrame:
    VD = pd.read_parquet(OUT / "venue_display.parquet")
    V = pd.read_parquet(OUT.parent / "dedupe/venues.parquet", columns=["venue_id", "sources"])
    VD = VD.merge(V, on="venue_id")
    VD["mix"] = VD["sources"].map(source_mix)
    VD["boro"] = VD["borough"].fillna("unknown")
    prev = set()
    for p in REVIEW.glob("audit_*.csv"):
        prev |= set(pd.read_csv(p)["venue_id"])
    VD = VD[~VD["venue_id"].isin(prev)]
    out = []
    for kind, n in (ALLOC_BIG if k >= 3 else ALLOC).items():
        P = VD[VD.entity_kind == kind]
        w = P.groupby(["boro", "mix"]).size()
        alloc = (w / w.sum() * n).round().astype(int).clip(lower=1)
        for (b, m), a in alloc.items():
            g = P[(P.boro == b) & (P.mix == m)]
            out.append(g.sample(min(a, len(g)), random_state=1000 + k))
    S = pd.concat(out)[["venue_id", "entity_kind", "boro", "mix"]]
    REVIEW.mkdir(parents=True, exist_ok=True)
    S.to_csv(REVIEW / f"audit_{k}.csv", index=False)
    print(S.groupby(["entity_kind", "mix"]).size().to_string(), "\ntotal", len(S))
    return S


def summary(k: int) -> dict:
    S = pd.read_csv(REVIEW / f"audit_{k}.csv")
    J = judgements()
    J = J[J["round"] == f"audit_{k}"]
    F = pd.read_parquet(OUT / "display_fields.parquet")
    VD = pd.read_parquet(OUT / "venue_display.parquet")
    res = {"iteration": k, "venues": len(S), "fields": {}, "coverage": {}}
    for f in ["name", "address", "phone", "website"]:
        j = J[J.field == f]
        n, c = len(j), int((j.verdict == "correct").sum())
        p, lo, hi = wilson(c, n)
        res["fields"][f] = {"judged": n, "correct": c, "wrong": int((j.verdict == "wrong").sum()),
                            "unclear": int((j.verdict == "unclear").sum()), "precision": round(p, 4),
                            "wilson_lo": round(lo, 4), "wilson_hi": round(hi, 4), "meets_target": bool(lo >= 0.93 and p >= 0.97)}
        ff = F[F.field == f]
        cov = {}
        for kind, g in VD.groupby("entity_kind"):
            cov[kind] = round(float(ff[ff.venue_id.isin(g.venue_id)]["show"].mean()), 4)
        cov["all"] = round(float(ff["show"].mean()), 4)
        res["coverage"][f] = cov
    (REVIEW / f"audit_{k}.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))
    return res


def main(arg: str | None):
    if arg is None:
        raise SystemExit("audit:draw<k> | audit:summary<k>")
    if arg.startswith("draw"):
        draw(int(arg[4:]))
    elif arg.startswith("summary"):
        summary(int(arg[7:]))
