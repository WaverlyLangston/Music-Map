"""Stages 8-9: constrained clustering, name-only attach, evidence attach, merge, outputs.

Clustering is greedy and constrained (not plain connected components): match edges are applied
strongest-first and a union is refused when it would join records under a cannot-link, push the
component over 150 m (trusted geocodes; 300 m any coordinates), over 2 BINs, or over 2 unrelated
name groups. Refused edges are logged as split decisions.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from collections import defaultdict

import numpy as np
import pandas as pd

from . import norm as N
from .pairs import build_idf, idf_feats, IDF
from .prep import OBS_GLOB, OUT, WORK

MAX_DIAM_TRUSTED, MAX_DIAM_ANY, MAX_BINS, MAX_NAME_GROUPS = 150.0, 300.0, 2, 2


def hav(a, b):
    p = math.pi / 180
    d = 0.5 - math.cos((b[0] - a[0]) * p) / 2 + math.cos(a[0] * p) * math.cos(b[0] * p) * \
        (1 - math.cos((b[1] - a[1]) * p)) / 2
    return 12742000 * math.asin(math.sqrt(max(d, 0)))


def names_related(x: str, y: str) -> bool:
    if not x or not y:
        return True
    j, c, w = idf_feats(x, y)
    return j >= 0.45 or (c >= 0.9 and w >= 6) or N.name_sim(x, y) >= 0.85


class Comp:
    __slots__ = ("members", "pts_t", "pts_a", "bins", "names", "cl")

    def __init__(self, oid, r):
        self.members = [oid]
        self.pts_t, self.pts_a = [], []
        if r["lat_n"] == r["lat_n"] and r["lat_n"] is not None:
            (self.pts_t if r["geo_ok"] else self.pts_a).append((r["lat_n"], r["lon_n"]))
        self.bins = {r["bin_n"]} if r["bin_n"] else set()
        self.names = [r["name_n"]] if r["name_n"] else []
        self.cl = set()


def _diam(pts):
    if len(pts) < 2:
        return 0.0
    la = [p[0] for p in pts]
    lo = [p[1] for p in pts]
    return hav((min(la), min(lo)), (max(la), max(lo)))


def _groups(names):
    reps = []
    for n in names:
        if not any(names_related(n, r) for r in reps):
            reps.append(n)
            if len(reps) > MAX_NAME_GROUPS:
                break
    return reps


def constrained_cluster(recs: pd.DataFrame, edges: pd.DataFrame, cannot: set[tuple[str, str]]):
    R = recs.set_index("obs_id").to_dict("index")
    comp = {}
    owner = {}
    for oid in recs["obs_id"]:
        comp[oid] = Comp(oid, R[oid])
        owner[oid] = oid
    for a, b in cannot:
        if a in comp and b in comp:
            comp[a].cl.add(b)
            comp[b].cl.add(a)

    def find(x):
        while owner[x] != x:
            owner[x] = owner[owner[x]]
            x = owner[x]
        return x

    refused = []
    for e in edges.sort_values("strength", ascending=False).itertuples(index=False):
        ra, rb = find(e.l), find(e.r)
        if ra == rb:
            continue
        A, B = comp[ra], comp[rb]
        why = None
        mem_b = set(B.members)
        if A.cl & mem_b:
            why = "cannot-link between components"
        elif len(A.bins | B.bins) > MAX_BINS:
            why = f"would span {len(A.bins | B.bins)} BINs"
        else:
            dt = _diam(A.pts_t + B.pts_t)
            da = _diam(A.pts_t + B.pts_t + A.pts_a + B.pts_a)
            if dt > MAX_DIAM_TRUSTED or da > MAX_DIAM_ANY:
                why = f"diameter {max(dt, da):.0f} m"
            else:
                g = _groups(A.names[:12] + B.names[:12])
                if len(g) > MAX_NAME_GROUPS:
                    why = "more than 2 unrelated names: " + " / ".join(g[:3])[:120]
        if why:
            refused.append((e.l, e.r, e.method, why))
            continue
        if len(A.members) < len(B.members):
            ra, rb, A, B = rb, ra, B, A
        owner[rb] = ra
        A.members += B.members
        A.pts_t += B.pts_t
        A.pts_a += B.pts_a
        A.bins |= B.bins
        seen = set(A.names)
        A.names += [n for n in B.names if n not in seen]
        A.cl |= B.cl
        del comp[rb]
    clusters = {root: c.members for root, c in comp.items()}
    return clusters, refused


_FIRST_SEEN: dict | None = None


def venue_id_for(members, R):
    """stable id: hash of the earliest founding observation (first seen, then obs_id). Re-read records keep their
    first-seen date (musicmap/collect/upsert.py), so a refresh doesn't rename venues."""
    global _FIRST_SEEN
    if _FIRST_SEEN is None:
        from musicmap.collect.upsert import first_seen
        _FIRST_SEEN = first_seen()
    first = min(members, key=lambda o: (str(_FIRST_SEEN.get(o) or R[o]["fetched_at"] or "9"), o))
    return "v_" + hashlib.sha1(first.encode()).hexdigest()[:12], first


PARKS_SRC = {"parks_permit_areas", "parks_events_archive", "parks_events_upcoming"}


def run(iteration: int = 1):
    recs = pd.read_parquet(WORK / "recs.parquet")
    for c in recs.columns:
        if not pd.api.types.is_numeric_dtype(recs[c]) and not pd.api.types.is_bool_dtype(recs[c]):
            recs[c] = recs[c].astype(object).where(recs[c].notna(), None)
    places = recs[recs["role"].isin(["place", "civic"])].reset_index(drop=True)
    build_idf(places["name_n"].tolist())
    pr = pd.read_parquet(WORK / "pairs_final.parquet")

    # ---------------- edges + cannot-links
    m = pr[pr["decision"] == "match"].copy()
    m["strength"] = np.select([m["party"] == "key", m["party"] == "claude", m["party"] == "splink"],
                              [1.0 + m["p"].fillna(0) / 10, 0.99, m["p"]], m["calib_prob"].fillna(0.75))
    m["method"] = m["party"].replace({"rule": "rule"})
    edges = m.rename(columns={"obs_l": "l", "obs_r": "r"})[["l", "r", "strength", "method", "reason"]]
    cl = pr[pr["decision"].isin(["cannot", "successor"]) |
            ((pr["party"] == "claude") & pr["decision"].isin(["nonmatch", "unsure"]))]
    cannot = set(zip(cl["obs_l"], cl["obs_r"]))
    located = places[places["lat_n"].notna() | places["bin_n"].notna() | places["addr_key"].notna() |
                     places["obs_id"].isin(set(edges["l"]) | set(edges["r"]))]
    clusters, refused = constrained_cluster(located, edges[edges["l"].isin(set(located["obs_id"])) &
                                                           edges["r"].isin(set(located["obs_id"]))], cannot)
    print("located records", len(located), "clusters", len(clusters), "refused edges", len(refused))

    R = places.set_index("obs_id").to_dict("index")
    member_of = {o: root for root, ms in clusters.items() for o in ms}
    link_method = {}
    edge_info = {}
    for e in edges.itertuples(index=False):
        edge_info.setdefault(e.l, (e.method, e.strength, e.reason))
        edge_info.setdefault(e.r, (e.method, e.strength, e.reason))

    # ---------------- name-only attach of locationless place records
    noloc = places[~places["obs_id"].isin(member_of)]
    name_idx = defaultdict(set)
    for root, ms in clusters.items():
        for o in ms:
            r = R[o]
            for nm in {r["name_n"], r["name_base"], r["legal_n"]}:
                if nm and len(nm) >= 3:
                    name_idx[nm].add(root)
    tok_idx = defaultdict(lambda: defaultdict(set))
    for nm, cs in name_idx.items():
        for t in set(nm.split()):
            if IDF.get(t, 0) >= 6:
                tok_idx[t][nm] |= cs
    is_music = {root: any(R[o]["music"] or R[o]["listingish"] for o in ms) for root, ms in clusters.items()}
    boro = {root: {R[o]["borough"] for o in ms if R[o]["borough"]} for root, ms in clusters.items()}
    attach, nl_groups = {}, defaultdict(list)
    for r in noloc.itertuples(index=False):
        cands = set()
        for nm in {r.name_n, r.name_base}:
            if nm:
                cands |= name_idx.get(nm, set())
        if not cands and r.name_n and len(r.name_n) >= 6:
            # iteration 2: containment with a distinctive name ("whitney museum" in "whitney museum of american art")
            toks = r.name_n.split()
            key = max(toks, key=lambda t: IDF.get(t, 12))
            for nm, cs in tok_idx.get(key, {}).items():
                j, c, w = idf_feats(r.name_n, nm)
                if c >= 0.95 and w >= 9 and j >= 0.4:
                    cands |= cs
        if r.borough:
            cands = {c for c in cands if not boro[c] or r.borough in boro[c]}
        if r.source in PARKS_SRC:
            # post-audit fix (iteration 4): a parks row names a park feature ("Pier 6", "Picnic Area");
            # it may attach only to a venue that already holds a civic (park) record, never to a business
            cands = {c for c in cands if any(R[o]["role"] == "civic" for o in clusters[c])}
            if r.source == "parks_permit_areas":
                cands = set()               # generic area names: grouped per park below, never name-attached
        why = None
        if len(cands) == 1:
            why = "name-only: unique same-name venue in borough"
        elif len(cands) > 1 and (r.music or r.listingish):
            mus = [c for c in cands if is_music[c]]
            if len(mus) == 1 and len(cands) <= 3:
                cands, why = set(mus), "name-only: unique same-name music venue"
        if why and IDF and sum(IDF.get(t, 12) for t in (r.name_n or "").split()) >= 7:
            attach[r.obs_id] = (next(iter(cands)), why)
        else:
            gk = r.borough or ""
            if r.source == "parks_permit_areas":
                # iteration 4: a permit area belongs to one park; generic area names repeat across parks
                m = re.match(r"[A-Z]\d+", str(r.source_record_id or ""))
                gk = (gk, m.group(0) if m else r.obs_id)
            nl_groups[(r.name_n or r.obs_id, gk)].append(r.obs_id)
    for o, (root, why) in attach.items():
        clusters[root].append(o)
        member_of[o] = root
        link_method[o] = ("rule", None, why)
    site_only = []
    for (nm, b), ms in list(nl_groups.items()):
        if all(R[o]["source"] == "venue_sites" for o in ms):
            site_only += ms                 # website-only rows with no place behind them
            del nl_groups[(nm, b)]
    for (nm, b), ms in nl_groups.items():
        root = ms[0]
        clusters[root] = ms
        for o in ms:
            member_of[o] = root
            if len(ms) > 1:
                link_method[o] = ("rule", None, "locationless records with identical name and borough")
    print("name-only attached", len(attach), "locationless venues", len(nl_groups))

    # ---------------- iteration 3: corporate-name licence -> the business it operates at the same address
    CORP = re.compile(r"\b(llc|inc|corp|corporation|ltd|enterprises?|hospitality|associates|holdings?|group|rest|"
                      r"restaurant corp|operating|partners?)\b|^\d", re.I)
    LIC = {"nysla_active", "nysla_inactive", "nysla_pending", "dcwp_historical", "sidewalk_cafe_hist", "dcwp_issued"}
    by_addr = defaultdict(set)
    for root, ms in clusters.items():
        for o in ms:
            if R[o]["addr_key"]:
                by_addr[(R[o]["addr_key"], R[o]["unit"] or "")].add(root)
    n_corp = 0
    for root, ms in list(clusters.items()):
        if True or root not in clusters or len(ms) > 3:   # disabled after spot-check (successor false merges)
            continue
        recs_ = [R[o] for o in ms]
        if not all(r["source"] in LIC for r in recs_):
            continue
        if not all(CORP.search(r["name"] or "") and not r["dba"] for r in recs_):
            continue
        recent = any((r["lic_end"] or "9999") >= "2019" or (r["lic_status"] or "").lower().startswith(("active", "pend"))
                     for r in recs_)
        if not recent:
            continue
        keys = {(r["addr_key"], r["unit"] or "") for r in recs_ if r["addr_key"]}
        cands = set()
        for k in keys:
            cands |= {c for c in by_addr.get(k, set()) if c != root and c in clusters and
                      any(R[o]["source"] not in LIC for o in clusters[c])}
        if len(cands) != 1:
            continue
        tgt = next(iter(cands))
        # the target must not already carry a different, overlapping licensee
        clusters[tgt] += ms
        for o in ms:
            member_of[o] = tgt
            link_method[o] = ("rule", None, "corporate-name licence attached to the only business at the same address")
        del clusters[root]
        n_corp += 1
    print("corporate licences attached", n_corp)

    # ---------------- venue ids
    vid_of_root, founding = {}, {}
    for root, ms in clusters.items():
        v, first = venue_id_for(ms, R)
        vid_of_root[root] = v
        founding[v] = first
    vid = {o: vid_of_root[root] for o, root in member_of.items()}

    # ---------------- evidence attach: org / bldg / event_loc / private / placeholder
    others = recs[~recs["role"].isin(["place", "civic"])]
    links = []
    # index venue names (name, legal) -> venue ids, with zip/borough
    vnames = defaultdict(set)
    vzip = defaultdict(set)
    for o, v in vid.items():
        r = R[o]
        for nm in {r["name_n"], r["legal_n"]}:
            if nm and len(nm) >= 4:
                vnames[nm].add(v)
        if r["zip_n"]:
            vzip[v].add(r["zip_n"])
    vkind = {}
    for root, ms in clusters.items():
        v = vid_of_root[root]
        vkind[v] = "outdoor_or_civic_place" if any(R[o]["role"] == "civic" for o in ms) else "business"
    bin_venues = defaultdict(set)
    for o, v in vid.items():
        if R[o]["bin_n"]:
            bin_venues[R[o]["bin_n"]].add(v)
    org_groups = defaultdict(list)
    ev_groups = defaultdict(list)
    for r in others.itertuples(index=False):
        if r.role == "org":
            c = set()
            for nm in {r.name_n, r.legal_n}:
                if nm:
                    c |= vnames.get(nm, set())
            if r.zip_n:
                c2 = {v for v in c if not vzip[v] or r.zip_n in vzip[v]}
                c = c2
            if r.bin_n:
                cb = c & bin_venues.get(r.bin_n, set())
                c = cb or c
            if len(c) == 1:
                links.append((r.obs_id, next(iter(c)), "evidence", "rule", None,
                              "organisation name equals venue name/legal name" + (" (same ZIP)" if r.zip_n else "")))
            elif r.source == "nys_dos_corps":
                links.append((r.obs_id, None, "unlinked_evidence", "rule", None,
                              "DOS corporation: no unique venue with this name" if not c else
                              f"DOS corporation: name matches {len(c)} venues"))
            else:
                org_groups[(r.name_n or r.obs_id, r.zip_n or "")].append(r.obs_id)
        elif r.role == "operator":
            org_groups[(r.name_n or r.obs_id, "operator")].append(r.obs_id)
        elif r.role == "bldg":
            vs = bin_venues.get(r.bin_n, set()) if r.bin_n else set()
            if len(vs) == 1:
                links.append((r.obs_id, next(iter(vs)), "evidence", "rule", None, "only venue in this BIN"))
            else:
                links.append((r.obs_id, None, "unlinked_evidence", "rule", None,
                              "no BIN" if not r.bin_n else f"BIN has {len(vs)} venues"))
        elif r.role == "event_loc":
            key = re.sub(r"\s+", " ", (r.name or "").strip().lower())
            ev_groups[(r.borough or "", key)].append(r.obs_id)
        elif r.role == "private":
            links.append((r.obs_id, None, "unlinked_evidence", "rule", None,
                          "individual licensee (private person): not stored as a venue"))
        elif r.role == "placeholder":
            links.append((r.obs_id, None, "unlinked_evidence", "rule", None, "placeholder location name"))
        elif r.role == "ref_nonplace":
            links.append((r.obs_id, None, "unlinked_evidence", "rule", None,
                          "reference row is not a place (song, film, genre…)"))
        else:
            links.append((r.obs_id, None, "unlinked_evidence", "rule", None, f"role {r.role}"))
    RO = others.set_index("obs_id").to_dict("index")
    for groups, kind in ((org_groups, "organization_only"), (ev_groups, "event_location")):
        for k, ms in groups.items():
            v, first = venue_id_for(ms, RO)
            founding[v] = first
            vkind[v] = kind
            for o in ms:
                links.append((o, v, "member", "rule", None,
                              "same normalized name" + (" and ZIP" if kind == "organization_only" else
                                                        " and borough") if len(ms) > 1 else "single record"))
    for o in site_only:
        links.append((o, None, "unlinked_evidence", "rule", None,
                      "website-only record: no location and no linked place (shared/stop-listed host or "
                      "non-place reference)"))
    # place members
    for o, v in vid.items():
        if o in link_method:
            meth, prob, why = link_method[o]
        elif o in edge_info:
            meth, prob, why = edge_info[o]
            prob = min(1.0, prob) if prob is not None else None
        else:
            meth, prob, why = "rule", None, "single record"
        links.append((o, v, "member", meth, prob, (why or "")[:200]))
    L = pd.DataFrame(links, columns=["obs_id", "venue_id", "role", "method", "prob", "key_or_reason"])
    # place rows not in any cluster (no name): unlinked
    missing = set(recs["obs_id"]) - set(L["obs_id"])
    if missing:
        L = pd.concat([L, pd.DataFrame([(o, None, "unlinked_evidence", "rule", None, "not a place record")
                                        for o in missing], columns=L.columns)])
    assert L["obs_id"].is_unique, "every observation exactly once"
    L.to_parquet(WORK / "links_raw.parquet", index=False)
    pd.DataFrame(refused, columns=["l", "r", "method", "why"]).to_parquet(WORK / "refused_edges.parquet",
                                                                          index=False)
    json.dump({"founding": founding, "kind": vkind}, open(WORK / "venue_meta.json", "w"))
    print(L.groupby(["role", "method"]).size().to_string())
    print(pd.Series(vkind).value_counts().to_string())
    return L


if __name__ == "__main__":
    run()
