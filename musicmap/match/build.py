"""Combine matchers -> clusters -> venues / rooms / venue_source_ids.

Production rule (v1, tune from vetting labels):
  accept pair if det_conf >= DET_MIN  or  splink p >= SPLINK_ACCEPT
  borderline  if SPLINK_REVIEW <= p < SPLINK_ACCEPT and no deterministic rule -> vetting / LLM queue
Clusters = connected components over accepted *lead-involving* links. A venue
needs >= 1 event-source lead; reference records attach to at most one venue.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone

import duckdb
import pandas as pd

from .. import config
from . import deterministic, probabilistic
from .normalize import domain, name_key, norm_name, norm_phone
from .records import load_records

DET_MIN = 0.80
SPLINK_ACCEPT = 0.95
SPLINK_REVIEW = 0.50
SPLINK_MIN_NAME_SIM = 60
ID_REGISTRY = config.DATA / "venue_id_registry.json"   # (source|source_id) -> venue_id, never reused
ROOM_RX = re.compile(r"\b(stage\s*\d+|room\s*\d+|upstairs|downstairs|showroom|back\s*room|front\s*room|"
                     r"rooftop|basement|studio|map room|cellar|mezzanine|main\s*(?:room|stage)|"
                     r"loft|parlor|the\s+\w+\s+room)\b", re.I)


class DSU:
    def __init__(self):
        self.p = {}

    def find(self, x):
        self.p.setdefault(x, x)
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a, b):
        self.p[self.find(a)] = self.find(b)


def _vid(seed: str, taken: set) -> str:
    h = hashlib.sha1(seed.encode()).hexdigest()
    for k in range(0, 32, 8):
        v = f"v_{h[k:k+8]}"
        if v not in taken:
            return v
    raise RuntimeError("id collision")


def split_room(name: str) -> tuple[str, str | None]:
    m = ROOM_RX.search(name or "")
    if not m:
        return name, None
    base = (name[: m.start()] + name[m.end():]).strip(" -–:@|,")
    base = re.sub(r"\s+(at|@)$", "", base).strip()
    return (base or name), m.group(0).strip().title()


NYC_AREA = {"212", "646", "332", "917", "718", "347", "929"}
BLOCKED_HOSTS = ("nycgovparks.org", "yelp.com", "tripadvisor.com", "google.com", "facebook.com", "instagram.com")
SRC_RANK = {"osm": 0, "overture": 1, "dohmh": 2, "nysla": 3}


def pick_phone(Mn: pd.DataFrame) -> str | None:
    """Vote across sources; ties go to NYC area codes. A lone non-NYC number loses to any NYC one."""
    ph = [p for p in Mn["phone"].dropna() if p]
    if not ph:
        return None
    c = Counter(ph)
    best = max(c, key=lambda p: (c[p], p[2:5] in NYC_AREA))
    if best[2:5] not in NYC_AREA and c[best] < 2:
        return None  # a single-source out-of-area number is more often wrong than right; unknown beats wrong
    return best


def pick_website(Mn: pd.DataFrame, name: str) -> str | None:
    """Venue-owned sites only; rank by (domain resembles name, # sources agreeing on the domain, source rank)."""
    from ..quality import domain_matches_name
    cands = []
    for src, w in zip(Mn["source"], Mn["website"]):
        if not isinstance(w, str) or not w.strip():
            continue
        d = domain(w)
        if not d or any(h in w for h in BLOCKED_HOSTS):
            continue
        cands.append((d, w, src))
    if not cands:
        return None
    dc = Counter(d for d, _, _ in cands)
    best = max(cands, key=lambda t: (domain_matches_name(name, t[0]), dc[t[0]], -SRC_RANK.get(t[2], 9)))
    return best[1]


def fix_case(name: str, variants: list) -> str:
    """ALL-CAPS names (from licence/inspection records) -> a mixed-case spelling from another source if one exists."""
    if not (isinstance(name, str) and name.isupper() and len(name) > 4):
        return name
    for v in variants:
        if isinstance(v, str) and norm_name(v) == norm_name(name) and not v.isupper():
            return v
    return name.title()


def run() -> dict:
    now = datetime.now(timezone.utc)
    R = load_records()
    lead_ix = R.index[R["kind"] == "lead"]
    # ---- approach A
    pairs = deterministic.candidate_pairs(R)
    A = deterministic.score_pairs(R, pairs)
    # ---- approach B
    try:
        B = probabilistic.predict(R)
        splink_ok = True
    except Exception as e:  # keep pipeline alive; record failure
        print("splink failed:", e)
        B = pd.DataFrame(columns=["uid_l", "uid_r", "match_probability", "match_weight"])
        splink_ok = False
    key = lambda l, r: tuple(sorted((l, r)))
    A["k"] = [key(l, r) for l, r in zip(A["uid_l"], A["uid_r"])]
    B["k"] = [key(l, r) for l, r in zip(B["uid_l"], B["uid_r"])]
    P = A.merge(B[["k", "match_probability", "match_weight"]], on="k", how="outer")
    uid_name = dict(zip(R["unique_id"], R["name"]))
    P["uid_l"] = P["k"].map(lambda k: k[0]); P["uid_r"] = P["k"].map(lambda k: k[1])
    P["name_l"] = P["uid_l"].map(uid_name); P["name_r"] = P["uid_r"].map(uid_name)
    # name similarity for every pair (Splink-only pairs were never scored by the rules)
    Rn = R.set_index("unique_id")
    miss = P["name_sim"].isna()
    P.loc[miss, "name_sim"] = [deterministic.name_sim(Rn.loc[l], Rn.loc[r]) for l, r in zip(P.loc[miss, "uid_l"], P.loc[miss, "uid_r"])]
    P["det_conf"] = P["det_conf"].fillna(0.0)
    P["match_probability"] = P["match_probability"].fillna(0.0)
    # E2: Splink alone over-trusts shared BIN (mixed-use buildings) -> require name evidence
    splink_ok_pair = (P["match_probability"] >= SPLINK_ACCEPT) & (P["name_sim"] >= SPLINK_MIN_NAME_SIM)
    P["accept"] = (P["det_conf"] >= DET_MIN) | splink_ok_pair
    P["borderline"] = ~P["accept"] & ((P["match_probability"] >= SPLINK_REVIEW) |
                                      ((P["name_sim"] >= 75) & (P["dist_m"].fillna(1e9) <= 150)))
    from . import llm  # optional third stage; no-op without ANTHROPIC_API_KEY
    P = llm.adjudicate(P, R)
    llm_yes = (P["llm_same"] == True) & (P["llm_conf"].fillna(0) >= 0.8)
    P.loc[llm_yes, "accept"] = True
    P["confidence"] = P[["det_conf", "match_probability"]].max(axis=1)
    P["method"] = P["det_method"].where(P["det_conf"] >= DET_MIN, splink_ok_pair.map(lambda x: "splink" if x else None))
    P.loc[llm_yes & P["method"].isna(), "method"] = "llm"
    P.loc[llm_yes & (P["confidence"] < P["llm_conf"]), "confidence"] = P["llm_conf"]
    P.drop(columns=["k"]).to_parquet(config.DATA / "match_pairs.parquet", index=False)

    # ---- clustering: leads first, then attach each ref record to its best lead cluster
    kind = dict(zip(R["unique_id"], R["kind"]))
    acc = P[P["accept"]]
    dsu = DSU()
    for u in R.loc[lead_ix, "unique_id"]:
        dsu.find(u)
    for _, r in acc.iterrows():
        if kind[r.uid_l] == "lead" and kind[r.uid_r] == "lead":
            dsu.union(r.uid_l, r.uid_r)
    best_ref: dict[str, tuple[float, str, str]] = {}
    for _, r in acc.iterrows():
        kl, kr = kind[r.uid_l], kind[r.uid_r]
        if kl == kr:
            continue
        lead, ref = (r.uid_l, r.uid_r) if kl == "lead" else (r.uid_r, r.uid_l)
        if r.confidence > best_ref.get(ref, (0, "", ""))[0]:
            best_ref[ref] = (r.confidence, dsu.find(lead), r.method)
    clusters = defaultdict(list)
    for u in R.loc[lead_ix, "unique_id"]:
        clusters[dsu.find(u)].append(u)
    for ref, (_, root, _) in best_ref.items():
        clusters[dsu.find(root)].append(ref)

    # ---- multi-room: merge clusters sharing a BIN whose base names match after removing room tokens
    Rx = R.set_index("unique_id")
    def base_of(members):
        names = [Rx.at[m, "name"] for m in members if Rx.at[m, "kind"] == "lead"]
        return Counter(norm_name(split_room(n)[0]) for n in names).most_common(1)[0][0]
    def bin_of(members):
        bins = [Rx.at[m, "bin"] for m in members if pd.notna(Rx.at[m, "bin"]) and Rx.at[m, "bin"]]
        return Counter(bins).most_common(1)[0][0] if bins else None
    by_key = defaultdict(list)
    for root, mem in clusters.items():
        by_key[(bin_of(mem), base_of(mem))].append(root)
    merged = {}
    for (b, base), roots in by_key.items():
        if b and len(roots) > 1:
            for r in roots[1:]:
                merged[r] = roots[0]
    for r, tgt in merged.items():
        clusters[tgt] += clusters.pop(r)
    # E7: same venue name within 400 m -> one venue (a mistyped address in one source split it, e.g. 194 vs 149 2nd Ave)
    def centroid(mem):
        g = Rx.loc[mem]; g = g[g["kind"] == "lead"] if (g["kind"] == "lead").any() else g
        return g["lat"].median(), g["lon"].median()
    keys = {}
    for root, mem in list(clusters.items()):
        k = name_key(base_of(mem))
        if len(k) >= 5:
            keys.setdefault(k, []).append(root)
    name_merges = 0
    for k, roots in keys.items():
        roots = sorted(roots, key=lambda r: -len(clusters[r]))
        for r in roots[1:]:
            (a1, o1), (a2, o2) = centroid(clusters[roots[0]]), centroid(clusters[r])
            if deterministic.haversine_m(a1, o1, a2, o2) <= 400:
                clusters[roots[0]] += clusters.pop(r); name_merges += 1

    # ---- permanent IDs
    registry = json.loads(ID_REGISTRY.read_text()) if ID_REGISTRY.exists() else {}
    taken = set(registry.values())
    venues, crosswalk, rooms = [], [], []
    conf_of = {}
    for _, r in acc.iterrows():
        for u in (r.uid_l, r.uid_r):
            if r.confidence > conf_of.get(u, (0, None))[0]:
                conf_of[u] = (r.confidence, r.method)
    used_now: set[str] = set()
    for root, mem in sorted(clusters.items(), key=lambda kv: -len(kv[1])):  # bigger cluster keeps a contested ID
        prior = Counter(registry[m] for m in mem if m in registry)
        vid = next((v for v, _ in prior.most_common() if v not in used_now), None) or _vid(sorted(mem)[0], taken | used_now)
        taken.add(vid); used_now.add(vid)
        M = Rx.loc[mem]
        leads_m = M[M["kind"] == "lead"]
        lead_names = [split_room(n)[0] for n in leads_m["name"]]
        name = Counter(lead_names).most_common(1)[0][0]
        geo = M[M["bin"].notna()]
        g0 = (geo[geo["kind"] == "lead"] if (geo["kind"] == "lead").any() else geo).iloc[0] if len(geo) else M.iloc[0]
        from rapidfuzz import fuzz as _fz
        Mn = M[[(_fz.token_set_ratio(norm_name(n), norm_name(name)) >= 70) for n in M["name"]]]
        def first(col, prefer=("overture", "osm", "dohmh", "nysla")):
            for src in list(prefer) + list(Mn["source"].unique()):
                v = Mn[(Mn["source"] == src) & Mn[col].notna() & (Mn[col] != "")][col]
                if len(v):
                    return v.iloc[0]
            return None
        website = pick_website(Mn, name)
        phone = pick_phone(Mn)
        name = fix_case(name, list(leads_m["name"]) + list(M["name"].dropna()))
        seen, aliases = {norm_name(name)}, []
        for n in pd.concat([M["name"], M["alt_name"]]).dropna().astype(str):
            if n.strip() and norm_name(n) not in seen:
                seen.add(norm_name(n)); aliases.append(n)
        socials = {}
        for s in M["socials"].dropna():
            for u in json.loads(s):
                host = re.sub(r"^https?://(www\.)?", "", u).split("/")[0]
                socials.setdefault(host.split(".")[0], u)
        venues.append({"venue_id": vid, "name": name, "aliases": aliases, "address": g0["address"],
                       "zcta": g0["zcta"], "bin": g0["bin"], "bbl": g0["bbl"], "lat": g0["lat"], "lon": g0["lon"],
                       "website": website, "phone": phone, "email": None,
                       "socials": json.dumps(socials) if socials else None, "is_active": True,
                       "created_at": now, "updated_at": now, "n_sources": M["source"].nunique(),
                       "n_lead_sources": leads_m["source"].nunique()})
        room_names = sorted({rn for n in leads_m["name"] for rn in [split_room(n)[1]] if rn})
        if room_names:
            rooms.append({"room_id": f"{vid}_r0", "venue_id": vid, "name": "Main", "is_default": True, "source_note": "default"})
            for k, rn in enumerate(room_names, 1):
                rooms.append({"room_id": f"{vid}_r{k}", "venue_id": vid, "name": rn, "is_default": False,
                              "source_note": "room token in source venue name"})
        for m in mem:
            src, sid = m.split("|", 1)
            rn = split_room(Rx.at[m, "name"])[1] if Rx.at[m, "kind"] == "lead" else None
            room_id = next((x["room_id"] for x in rooms if x["venue_id"] == vid and x["name"] == rn), None)
            c, meth = conf_of.get(m, (1.0, "seed")) if len(mem) > 1 else (1.0, "singleton")
            crosswalk.append({"source": src, "source_id": sid, "venue_id": vid, "room_id": room_id,
                              "match_method": meth or "transitive", "confidence": round(float(c), 3), "matched_at": now})
            registry[m] = vid
    ID_REGISTRY.write_text(json.dumps(registry, indent=0, sort_keys=True))

    V, X, RM = pd.DataFrame(venues), pd.DataFrame(crosswalk), pd.DataFrame(rooms,
        columns=["room_id", "venue_id", "name", "is_default", "source_note"])
    V.to_parquet(config.DATA / "venues.parquet", index=False)
    X.to_parquet(config.DATA / "venue_source_ids.parquet", index=False)
    RM.to_parquet(config.DATA / "rooms.parquet", index=False)
    R.to_parquet(config.DATA / "match_records.parquet", index=False)
    _write_db(V, X, RM)

    # ---- compare approaches (lead-involving pairs)
    a_yes, b_yes = P["det_conf"] >= DET_MIN, P["match_probability"] >= SPLINK_ACCEPT
    stats_extra = {"splink_only_rejected_low_name_sim": int((b_yes & ~a_yes & ~splink_ok_pair).sum())}
    stats = {
        "records": int(len(R)), "leads_in_pilot": int(len(lead_ix)),
        "records_by_source": R["source"].value_counts().to_dict(),
        "candidate_pairs": int(len(P)), "splink_ok": splink_ok,
        "accepted_pairs": int(P["accept"].sum()), "borderline_pairs": int(P["borderline"].sum()),
        "approach_agreement": {"both": int((a_yes & b_yes).sum()), "det_only": int((a_yes & ~b_yes).sum()),
                               "splink_only": int((~a_yes & b_yes).sum())},
        "det_methods": P.loc[a_yes, "det_method"].value_counts().to_dict(),
        "venues": int(len(V)), "multi_room_venues": int(RM["venue_id"].nunique()) if len(RM) else 0,
        "venues_with_bin": int(V["bin"].notna().sum()), "venues_with_website": int(V["website"].notna().sum()),
        "venues_with_phone": int(V["phone"].notna().sum()),
        "venues_by_n_lead_sources": V["n_lead_sources"].value_counts().sort_index().to_dict(),
        "ref_records_attached": int(len(best_ref)), **stats_extra, "same_name_merges": name_merges,
        "llm_adjudicated": int(P["llm_same"].notna().sum()), "llm_accepted": int(llm_yes.sum()),
    }
    (config.DATA / "match_stats.json").write_text(json.dumps(stats, indent=1, default=str))
    return stats


def _write_db(V, X, RM):
    from .. import db
    db.rebuild()
