"""Approach A: deterministic, explainable pair rules.

Candidate pairs come from blocking on BIN, phone, domain, and spatial proximity
(H3 res-10 neighbourhood). Each pair gets the *strongest* rule it satisfies.
"""
from __future__ import annotations

import itertools
import math

import h3
import pandas as pd
from rapidfuzz import fuzz

RULES = [  # (method, confidence)  -- order = strength
    ("same_source_url", 0.99),
    ("bin+name", 0.97),
    ("phone", 0.95),
    ("domain", 0.95),
    ("name_key+near", 0.92),
    ("bin+name_fuzzy", 0.85),
    ("fuzzy_name+near", 0.80),
]
CONF = dict(RULES)


def haversine_m(a_lat, a_lon, b_lat, b_lon) -> float:
    if any(v is None or (isinstance(v, float) and math.isnan(v)) for v in (a_lat, a_lon, b_lat, b_lon)):
        return float("inf")
    r = 6371000
    p1, p2 = math.radians(a_lat), math.radians(b_lat)
    dp, dl = p2 - p1, math.radians(b_lon - a_lon)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h))


def name_sim(a: pd.Series, b: pd.Series) -> float:
    names_a = [x for x in (a["name_norm"], _n(a.get("alt_name"))) if x]
    names_b = [x for x in (b["name_norm"], _n(b.get("alt_name"))) if x]
    best = 0.0
    for x, y in itertools.product(names_a, names_b):
        best = max(best, fuzz.token_set_ratio(x, y) if min(len(x), len(y)) > 3 else fuzz.ratio(x, y))
    return best


def _n(v):
    from .normalize import norm_name
    return norm_name(v) if isinstance(v, str) else ""


def candidate_pairs(R: pd.DataFrame) -> set[tuple[int, int]]:
    pairs: set[tuple[int, int]] = set()

    def add_groups(col, max_group=25):
        for _, idx in R[R[col].notna() & (R[col] != "")].groupby(col).groups.items():
            idx = list(idx)
            if 1 < len(idx) <= max_group:
                pairs.update((min(i, j), max(i, j)) for i, j in itertools.combinations(idx, 2))
    add_groups("bin", 80)
    add_groups("phone")
    add_groups("domain")
    cell = {}
    for i, r in R.iterrows():
        if pd.notna(r["lat"]):
            cell.setdefault(h3.latlng_to_cell(r["lat"], r["lon"], 10), []).append(i)
    for c, idx in cell.items():
        near = list(itertools.chain.from_iterable(cell.get(n, []) for n in h3.grid_disk(c, 1)))
        for i in idx:
            for j in near:
                if i < j:
                    pairs.add((i, j))
    # at least one side must be a lead (reference-only pairs don't define venues)
    kind = R["kind"].to_numpy()
    return {(i, j) for i, j in pairs if kind[i] == "lead" or kind[j] == "lead"}


def score_pairs(R: pd.DataFrame, pairs) -> pd.DataFrame:
    R = R.astype(object).where(R.notna(), None)  # plain None instead of pd.NA for safe comparisons
    phone_ct = R["phone"].replace("", None).value_counts()
    dom_ct = R["domain"].replace("", None).value_counts()
    out = []
    for i, j in pairs:
        a, b = R.loc[i], R.loc[j]
        a_lat, b_lat = a["lat"], b["lat"]
        if a["source"] == b["source"] and a["kind"] == "ref" and b["kind"] == "ref":
            continue
        d = haversine_m(a["lat"], a["lon"], b["lat"], b["lon"])
        ns = name_sim(a, b)
        same_bin = isinstance(a["bin"], str) and bool(a["bin"]) and a["bin"] == b["bin"]
        method = None
        if isinstance(a["source_url"], str) and a["source_url"] == b["source_url"]:
            method = "same_source_url"
        elif same_bin and ns >= 90:
            method = "bin+name"
        elif a["phone"] and a["phone"] == b["phone"] and phone_ct.get(a["phone"], 0) <= 4 and ns >= 50:
            method = "phone"
        elif a["domain"] and a["domain"] == b["domain"] and dom_ct.get(a["domain"], 0) <= 4:
            method = "domain"
        elif a["name_key"] and len(a["name_key"]) >= 4 and a["name_key"] == b["name_key"] and d <= 150:
            method = "name_key+near"
        elif same_bin and ns >= 75:
            method = "bin+name_fuzzy"
        elif ns >= 92 and d <= 60:
            method = "fuzzy_name+near"
        out.append({"i": i, "j": j, "uid_l": a["unique_id"], "uid_r": b["unique_id"],
                    "name_l": a["name"], "name_r": b["name"], "name_sim": ns, "dist_m": round(d, 1) if d != float("inf") else None,
                    "same_bin": same_bin, "det_method": method, "det_conf": CONF.get(method, 0.0)})
    return pd.DataFrame(out)
