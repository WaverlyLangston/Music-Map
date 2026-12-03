"""Light performer identity for matching: perf mention -> performer_key.

Order: shared links/IDs (profiled, generic links dropped) -> exact normalised name (unless the name group holds
conflicting platform IDs) -> near-identical names that appear on the same night at the same venue.
"""
from __future__ import annotations

import hashlib
from collections import Counter, defaultdict

import pandas as pd
from rapidfuzz.distance import JaroWinkler

from .prep import OUT, WORK

PERF_JUNK = {"tba", "tbd", "special guest", "special guests", "guests", "dj", "djs", "various artists", "residents",
             "live band", "house band", "open jam", "jam session", "open mic", "friends", "and friends", "more",
             "many more", "surprise guest", "secret guest", "tba djs", "lineup tba", "support", "local support",
             "headliner", "live music", "new years eve", "new year s eve", "nye", "christmas", "xmas", "holiday party",
             "christmas eve", "new years day", "brunch", "happy hour", "music", "band", "trio", "quartet", "orchestra", "choir", "ensemble",
             "the band", "artists", "performers", "dancers", "karaoke", "host", "hosts", "mc", "vj", "online", "virtual",
             "in person", "livestream", "bpl", "nypl", "free", "rsvp", "tickets", "doors", "conversation", "performance",
             "panel", "workshop", "screening", "reception", "brooklyn", "nyc", "manhattan", "queens", "bronx"}


GENERIC_LINK_HOSTS = ("myspace.com", "web:bandcamp.com", "web:soundcloud.com", "linktr.ee", "web:spotify.com")


def related(a: str, b: str) -> bool:
    """Name relation needed before a website/social link may join two names (bands share members' sites)."""
    if a == b:
        return True
    if min(len(a), len(b)) >= 4 and (a in b or b in a):
        return True
    return JaroWinkler.similarity(a, b) >= 0.88


class UF:
    def __init__(self):
        self.p = {}

    def f(self, x):
        p = self.p
        p.setdefault(x, x)
        while p[x] != x:
            p[x] = p[p[x]]
            x = p[x]
        return x

    def u(self, a, b):
        a, b = self.f(a), self.f(b)
        if a != b:
            if a > b:
                a, b = b, a
            self.p[b] = a


def ns(link: str) -> str:
    """namespace of a link: 'pid:songkick:123' -> 'pid:songkick'; 'purl:donyc.com/artists/x' -> 'purl:donyc.com'"""
    if link.startswith("pid:"):
        return ":".join(link.split(":")[:2])
    if link.startswith(("purl:", "plink:")):
        return link.split("/")[0]
    return link.split(":")[0]


def build():
    perf = pd.read_parquet(WORK / "perf.parquet")
    obs = pd.read_parquet(WORK / "obs.parquet", columns=["obs_id", "night", "venue_keys"])
    perf = perf[~perf.name_n.isin(PERF_JUNK) & (perf.name_n.str.len() >= 2)].copy()
    ocr = perf[perf.ocr].copy()
    perf = perf[~perf.ocr].copy()
    uf = UF()
    ids = perf.perf_obs_id.tolist()
    for i in ids:
        uf.f(i)
    # 1. links, profiled: a link carried by >3 distinct core names is not identity
    link_names = defaultdict(set)
    link_mentions = defaultdict(list)
    for r in perf.itertuples(index=False):
        for l in r.links:
            link_names[l].add(r.name_core)
            link_mentions[l].append(r.perf_obs_id)
    generic = {l for l, s in link_names.items() if len(s) > 3}
    n_link_unions = 0
    core_of = dict(zip(perf.perf_obs_id, perf.name_core))
    for l, ms in link_mentions.items():
        if l in generic or any(h in l for h in GENERIC_LINK_HOSTS):
            continue
        platform = l.startswith(("pid:", "purl:", "mbid:", "ext:"))
        for m in ms[1:]:
            if platform or related(core_of[ms[0]], core_of[m]):
                uf.u(ms[0], m)
                n_link_unions += 1
    # 2. exact normalised name, unless the name group carries two different IDs of one namespace
    comp_links = defaultdict(set)
    for r in perf.itertuples(index=False):
        comp_links[uf.f(r.perf_obs_id)].update(l for l in r.links if l not in generic)
    name_blocked = 0
    for name, g in perf.groupby("name_n"):
        comps = {uf.f(x) for x in g.perf_obs_id}
        if len(comps) < 2:
            continue
        by_ns = defaultdict(set)
        for c in comps:
            for l in comp_links[c]:
                by_ns[ns(l)].add(c)
        # conflict: one namespace where >=2 components each hold a different value
        conflict = False
        for nsp, cs in by_ns.items():
            vals = {frozenset(l for l in comp_links[c] if ns(l) == nsp) for c in cs}
            if len(cs) >= 2 and len(vals) >= 2 and nsp.startswith(("pid:", "purl:", "mbid", "ext:")):
                conflict = True
        if conflict:
            name_blocked += 1
            # link-less mentions join the largest linked component
            linked = [c for c in comps if comp_links[c]]
            big = max(linked, key=lambda c: sum(uf.f(x) == c for x in g.perf_obs_id))
            for c in comps:
                if not comp_links[c]:
                    uf.u(big, c)
            continue
        cl = list(comps)
        for c in cl[1:]:
            uf.u(cl[0], c)
    # 2b. exact core name ("lucy yeghiazaryan trio" -> "lucy yeghiazaryan") for multi-word names, same guard
    for core, g in perf[perf.name_core.str.count(" ") >= 1].groupby("name_core"):
        if len(core) < 8:
            continue
        comps = list({uf.f(x) for x in g.perf_obs_id})
        if len(comps) < 2:
            continue
        ok = True
        for i in range(len(comps)):
            for j in range(i + 1, len(comps)):
                la, lb = comp_links[comps[i]], comp_links[comps[j]]
                if any(ns(x) == ns(y) and x != y and ns(x).startswith(("pid:", "purl:")) for x in la for y in lb):
                    ok = False
        if ok:
            for c in comps[1:]:
                uf.u(comps[0], c)
    # 3. near-identical names on the same night at the same venue
    ov = obs.set_index("obs_id")
    perf["night"] = perf.event_obs_id.map(ov.night)
    perf["vkeys"] = perf.event_obs_id.map(ov.venue_keys)
    near = 0
    for night, g in perf.groupby("night"):
        rows = g[["perf_obs_id", "name_n", "name_core", "vkeys"]].values.tolist()
        for i in range(len(rows)):
            for j in range(i + 1, len(rows)):
                a, b = rows[i], rows[j]
                if uf.f(a[0]) == uf.f(b[0]):
                    continue
                if not (set(a[3]) & set(b[3])):
                    continue
                if a[2] == b[2] and len(a[2]) >= 5 or JaroWinkler.similarity(a[1], b[1]) >= 0.94 and min(
                        len(a[1]), len(b[1])) >= 6:
                    # never against conflicting links
                    la, lb = comp_links[uf.f(a[0])], comp_links[uf.f(b[0])]
                    bad = any(ns(x) == ns(y) and x != y and ns(x).startswith(("pid:", "purl:")) for x in la for y in lb)
                    if not bad:
                        uf.u(a[0], b[0])
                        near += 1
    perf["comp"] = perf.perf_obs_id.map(uf.f)
    # stable key: sha1 of the smallest perf_obs_id in the component
    key = {c: "p_" + hashlib.sha1(c.encode()).hexdigest()[:14] for c in perf.comp.unique()}
    perf["performer_key"] = perf.comp.map(key)
    agg = perf.groupby("performer_key").agg(
        names=("name_raw", lambda s: sorted(set(s))[:12]),
        links=("links", lambda s: sorted({l for x in s for l in x if l not in generic})[:20]),
        n_mentions=("perf_obs_id", "size"))
    perf["link_basis"] = perf.performer_key.map(lambda k: "link" if agg.loc[k, "links"] else "name")
    # OCR candidates: attach to an existing key by exact name, else their own key; flagged, not used for matching
    by_name = perf.groupby("name_n").performer_key.first().to_dict()
    ocr["performer_key"] = [by_name.get(n) or "p_" + hashlib.sha1(("ocr|" + n).encode()).hexdigest()[:14]
                            for n in ocr.name_n]
    ocr["link_basis"] = "ocr"
    perf = pd.concat([perf, ocr], ignore_index=True)
    agg = perf.groupby("performer_key").agg(
        names=("name_raw", lambda s: sorted(set(s))[:12]),
        links=("links", lambda s: sorted({l for x in s for l in x if l not in generic})[:20]),
        n_mentions=("perf_obs_id", "size"))
    out = perf[["perf_obs_id", "event_obs_id", "source", "name_raw", "name_n", "role", "role_basis",
                "performer_key", "link_basis"]].copy()
    out["name_variants"] = out.performer_key.map(agg.names)
    out["link_evidence"] = out.performer_key.map(agg.links)
    OUT.mkdir(parents=True, exist_ok=True)
    out.to_parquet(OUT / "performer_keys.parquet", index=False)
    stats = dict(mentions=len(out), keys=out.performer_key.nunique(), link_unions=n_link_unions,
                 generic_links=len(generic), name_groups_blocked=name_blocked, near_unions=near,
                 keys_with_links=int((agg.links.str.len() > 0).sum()),
                 multi_source_keys=int(out.groupby("performer_key").source.nunique().gt(1).sum()))
    print(stats)
    return out, stats


if __name__ == "__main__":
    build()
