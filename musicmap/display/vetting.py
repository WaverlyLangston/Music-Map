"""Vetting sheet for a person: ~100 venues, the four display values next to the top alternatives.

Selection (seeded): business and civic venues with the most music evidence first, then a random spread over
boroughs and confidence so hidden and borderline values also appear. -> data/display/vetting.csv
"""
from __future__ import annotations

import json

import pandas as pd

from .common import OUT, WORK


def run(n: int = 100, seed: int = 11) -> pd.DataFrame:
    VD = pd.read_parquet(OUT / "venue_display.parquet")
    F = pd.read_parquet(OUT / "display_fields.parquet")
    X = pd.read_parquet(WORK / "field_extra.parquet")
    V = pd.read_parquet(OUT.parent / "dedupe/venues.parquet", columns=["venue_id", "music_evidence_n", "sources"])
    VD = VD.merge(V, on="venue_id")
    pins = VD[VD.entity_kind.isin(["business", "outdoor_or_civic_place"])]
    top = pins.sort_values("music_evidence_n", ascending=False).head(40)
    rest = pins[~pins.venue_id.isin(top.venue_id)]
    rest = rest.groupby("borough", group_keys=False).apply(lambda g: g.sample(min(len(g), 12), random_state=seed))
    sel = pd.concat([top, rest.sample(min(n - len(top), len(rest)), random_state=seed)]).head(n)
    FX = F.merge(X, on=["venue_id", "field"], how="left").set_index(["venue_id", "field"])
    rows = []
    for v in sel.itertuples():
        r = {"venue_id": v.venue_id, "kind": v.entity_kind, "borough": v.borough, "music_evidence": v.music_evidence_n}
        for f in ["name", "address", "phone", "website"]:
            x = FX.loc[(v.venue_id, f)]
            alts = json.loads(x["alts"]) if isinstance(x["alts"], str) else []
            r[f] = x["display_value"] if x["show"] else (f"[hidden] {x['display_value']}" if x["display_value"] else "")
            r[f"{f}_conf"] = round(float(x["confidence"]), 2)
            r[f"{f}_alternatives"] = "; ".join(str(a[0]) for a in alts[:3])
            r[f"{f}_ok"] = ""
        r["possibly_closed"] = v.possibly_closed
        r["notes"] = ""
        rows.append(r)
    D = pd.DataFrame(rows)
    D.to_csv(OUT / "vetting.csv", index=False)
    print(f"vetting rows: {len(D)}")
    return D
