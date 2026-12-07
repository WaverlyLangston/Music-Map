"""Stage 2 — priority ranking of venues for venue-site collection.

priority = volume x gap
  volume = deduped in-window events attributed to the venue + a modest expected-busy boost
  gap    = weighted share of missing shown fields over the venue's events (weights below, in Waverly's order)

Attribution of every deduped performance (displayable or not) to a venue, first rule that applies:
  linked (map points) > closed-venue review > unmatched review top candidate > event-site venue id in the ledger
  > BIN unique among music candidates > exact loose name of one music-candidate venue > unlinked name ("n:<name>").
Unlinked names are ranked too (they have no venue_id yet; a collector for one needs the venue built first).

  python -m musicmap.venuesite.rank          -> data/venuesites/priority.parquet (+ .csv), prints the top 40
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from ..dedupe import norm as N
from ..linking.prep import is_generic, loose
from .registry import venue_names
from .settings import DATA, ROOT

# gap weights, in the order Waverly gave (sum = 1)
W = {"datetime": 9, "price": 8, "performers": 7, "ticket": 6, "name": 5, "description": 4, "perf_desc": 3,
     "perf_links": 2, "rest": 1}
W = {k: v / sum(W.values()) for k, v in W.items()}
# rooms known to run shows (nearly) every night, so listings undercount them. Each entry is documented in
# docs/venuesites/README.md; boost = DAILY_BOOST events.
DAILY_ROOMS = ["smalls", "mezzrow", "village vanguard", "birdland", "blue note", "jazz gallery", "zinc bar",
               "cafe wha", "arlene s grocery", "pianos", "rockwood music hall", "mona s", "the bitter end",
               "terra blues", "fat cat", "smoke", "dizzy s club", "jazzcultural", "bar lunatico", "c ast",
               "rockwood", "nublu", "the django", "bowery electric", "sour mouse", "the delancey", "drom",
               "barbes", "union pool", "berlin", "otto s shrunken head", "11th street bar", "shrine",
               "silvana", "groove", "the iridium", "jazz at kitano", "minton s playhouse", "ginny s supper club"]
DAILY_BOOST = 12
# venues the dedupe holds as NYC music candidates that are not (DoNYC's tri-state calendar leak); documented
EXCLUDE = {"v_f4dcf103e0ee": "Bethel Woods (Sullivan County, not NYC; holiday lights listings)"}
# volume counts music events: an event's weight is how likely it is in scope (event display's map-fit class)
FIT_W = {"fit": 1.0, "likely_fit": 1.0, "borderline": 0.5, "unlikely_fit": 0.15, "out": 0.0}
BOOST_CAP = 20


def _j(v):
    if isinstance(v, str):
        try:
            return json.loads(v)
        except ValueError:
            return []
    return list(v) if v is not None and not isinstance(v, float) else []


def attribute() -> pd.DataFrame:
    E = pd.read_parquet(ROOT / "data/eventdedupe/events.parquet")
    E = E[E.event_kind.isin(["performance", "listing_only"])].copy()
    pts = pd.read_parquet(ROOT / "data/linking/event_points.parquet", columns=["event_id", "venue_id"])
    clo = pd.read_parquet(ROOT / "data/linking/closed_venue_review.parquet", columns=["event_id", "venue_id"])
    un = pd.read_parquet(ROOT / "data/linking/review_unmatched.parquet",
                         columns=["event_id", "top_venue_id", "top_score"])
    L = pd.read_parquet(ROOT / "data/eventdedupe/venue_id_ledger/venue_ids.parquet")
    L = L[L.venue_id.notna() & (L.status != "conflict")]
    pid2v = dict(zip(L.pid, L.venue_id))
    M = venue_names()
    mus = M[M.music_candidate.fillna(False) & ~M.dd_status.isin(["merged", "closed"])]
    V = pd.read_parquet(ROOT / "data/dedupe/venues.parquet", columns=["venue_id", "bin", "music_candidate", "status"])
    V = V[V.music_candidate & (V.status != "merged")]
    bins = V.dropna(subset=["bin"]).groupby("bin").venue_id.agg(list)
    bin2v = {b: v[0] for b, v in bins.items() if len(v) == 1}
    shown = mus[mus.name_flag == "shown"]
    ln = {}
    for vid, n in zip(shown.venue_id, shown.venue_name):
        k = loose(N.norm_name(n))
        if k and not is_generic(N.norm_name(n)):
            ln.setdefault(k, set()).add(vid)
    ln = {k: next(iter(v)) for k, v in ln.items() if len(v) == 1}

    a = dict(zip(pts.event_id, zip(pts.venue_id, ["linked"] * len(pts))))
    for e, v in zip(clo.event_id, clo.venue_id):
        a.setdefault(e, (v, "closed_review"))
    for e, v, s in zip(un.event_id, un.top_venue_id, un.top_score):
        if isinstance(v, str) and (s or 0) >= 3:
            a.setdefault(e, (v, "unmatched_review"))
    rows = []
    for r in E.itertuples(index=False):
        if r.event_id in a:
            v, how = a[r.event_id]
        else:
            v, how = None, None
            keys = _j(r.venue_keys)
            for k in keys:
                kind, _, val = k.partition(":")
                pid = {"dicev": "dice", "donyc": "donyc", "omr": "omr", "ra": "ra", "ebv": "ebv"}.get(kind)
                if pid and f"{pid}:{val}" in pid2v:
                    v, how = pid2v[f"{pid}:{val}"], "ledger_id"
                    break
            if v is None:
                nn = N.norm_name(r.venue_name) if isinstance(r.venue_name, str) else ""
                base, _ = N.split_room(r.venue_name) if isinstance(r.venue_name, str) else ("", None)
                k = loose(N.norm_name(base) if base else nn)
                if k in ln:
                    v, how = ln[k], "name"
                else:
                    for k2 in keys:
                        if k2.startswith("bin:") and k2[4:] in bin2v:
                            v, how = bin2v[k2[4:]], "bin"
                            break
                if v is None and nn and not is_generic(nn):
                    v, how = "n:" + (loose(nn) or nn), "unlinked_name"
        rows.append(dict(event_id=r.event_id, venue_key=v, attributed_by=how, venue_name_event=r.venue_name,
                         sources=r.sources, music_evidence_n=r.music_evidence_n))
    A = pd.DataFrame(rows)
    print(A.attributed_by.value_counts(dropna=False).to_string())
    return A


def gaps(A: pd.DataFrame) -> pd.DataFrame:
    F = pd.read_parquet(ROOT / "data/eventdisplay/display_fields.parquet", columns=["event_id", "field", "show"])
    S = F[F.show].groupby("event_id").field.agg(set).to_dict()
    desc = set(pd.read_parquet(ROOT / "data/eventdisplay/description_choice.parquet").event_id)
    PE = pd.read_parquet(ROOT / "data/performerdisplay/performer_display_events.parquet")
    PD = pd.read_parquet(ROOT / "data/performerdisplay/performer_display.parquet")
    linkcols = [c for c in PD.columns if c.endswith("_url")]
    has_bio = set(PD.performer_id[PD.bio_best.notna()])
    has_link = set(PD.performer_id[PD[linkcols].notna().any(axis=1)])
    pdesc = set(PE.event_id[PE.performer_id.isin(has_bio)])
    plink = set(PE.event_id[PE.performer_id.isin(has_link)])
    out = []
    for e in A.event_id:
        s = S.get(e, set())
        m = {"datetime": 0.0 if {"date", "start"} <= s else (0.5 if "date" in s else 1.0),
             "price": float("price" not in s), "performers": float("performers" not in s),
             "ticket": float("ticket_url" not in s), "name": float("name" not in s),
             "description": float(e not in desc), "perf_desc": float(e not in pdesc),
             "perf_links": float(e not in plink),
             "rest": 1 - len(s & {"doors", "end", "age_policy"}) / 3}
        m["gap"] = sum(W[k] * m[k] for k in W)
        out.append(m)
    return pd.concat([A.reset_index(drop=True), pd.DataFrame(out)], axis=1)


def rank() -> pd.DataFrame:
    A = gaps(attribute())
    A = A[A.venue_key.notna() & ~A.venue_key.str.contains("secretlocation|tba|tbd", regex=True)]
    fit = pd.read_parquet(ROOT / "data/eventdisplay/event_display.parquet", columns=["event_id", "fit_class"])
    A = A.merge(fit, on="event_id", how="left")
    A["w"] = A.fit_class.map(FIT_W).fillna(0.15)
    # Broadway houses (scope rule M4): only events the fit model calls music count
    from ..eventdisplay.fit import BROADWAY_VENUE
    bw = A.venue_name_event.fillna("").str.contains(BROADWAY_VENUE) & ~A.fit_class.isin(["fit", "likely_fit"])
    A.loc[bw, "w"] = 0.0
    A["n_src"] = A.sources.map(lambda s: len(_j(s)))
    g = A.groupby("venue_key")
    P = g.agg(events_all=("event_id", "size"), events=("w", "sum"), linked=("attributed_by", lambda s: int((s == "linked").sum())),
              attributed_by=("attributed_by", lambda s: ",".join(f"{k}:{v}" for k, v in s.value_counts().items())),
              event_names=("venue_name_event", lambda s: "; ".join(s.dropna().value_counts().index[:3])),
              music_ev=("music_evidence_n", "mean"),
              **{f"miss_{k}": (k, "mean") for k in W}).reset_index()
    wg = A.assign(wg=A.gap * A.w).groupby("venue_key").agg(wg=("wg", "sum"), w=("w", "sum"), g=("gap", "mean"))
    P["gap"] = P.venue_key.map((wg.wg / wg.w).where(wg.w > 0, wg.g))
    # name-only groups whose name is a ranked venue's name join that venue (n:smalls -> Smalls Jazz Club)
    vn = {}
    keys = set(A.venue_key)
    for vid, nm_ in venue_names()[["venue_id", "venue_name"]].itertuples(index=False):
        if vid in keys:
            k = loose(N.norm_name(nm_ or ""))
            if k:
                vn.setdefault(k, vid)
                vn.setdefault(k.replace("jazzclub", "").replace("jazz", ""), vid)
    def _join(k):
        if not k.startswith("n:"):
            return k
        b = k[2:]
        return vn.get(b) or vn.get(b.replace("jazzclub", "").replace("jazz", "")) or k
    A["venue_key"] = A.venue_key.map(_join)
    g = A.groupby("venue_key")
    P = g.agg(events_all=("event_id", "size"), events=("w", "sum"),
              linked=("attributed_by", lambda s: int((s == "linked").sum())),
              attributed_by=("attributed_by", lambda s: ",".join(f"{k}:{v}" for k, v in s.value_counts().items())),
              event_names=("venue_name_event", lambda s: "; ".join(s.dropna().value_counts().index[:3])),
              music_ev=("music_evidence_n", "mean"),
              **{f"miss_{k}": (k, "mean") for k in W}).reset_index()
    wg = A.assign(wg=A.gap * A.w).groupby("venue_key").agg(wg=("wg", "sum"), w=("w", "sum"), g=("gap", "mean"))
    P["gap"] = P.venue_key.map((wg.wg / wg.w).where(wg.w > 0, wg.g))
    srcs = A.groupby("venue_key").sources.agg(lambda s: len({x for v in s for x in _j(v)}))
    P["n_event_sources"] = P.venue_key.map(srcs)
    M = venue_names().set_index("venue_id")
    P["venue_name"] = [M.venue_name.get(k) if not k.startswith("n:") else n.split("; ")[0]
                       for k, n in zip(P.venue_key, P.event_names)]
    P["name_flag"] = [M.name_flag.get(k, "unlinked") if not k.startswith("n:") else "unlinked"
                      for k in P.venue_key]
    P["entity_kind"] = [M.entity_kind.get(k) for k in P.venue_key]
    P["venue_music_evidence"] = [M.music_evidence_n.get(k) for k in P.venue_key]
    P["closed_or_possibly"] = [bool(M.possibly_closed.get(k) is True or M.dd_status.get(k) == "closed")
                               for k in P.venue_key]
    nn = P.venue_name.fillna("").map(N.norm_name)
    P["daily_room"] = [(not k.startswith("n:")) and any(n in (d, "the " + d, d + " jazz club", d + " nyc")
                                                        for d in DAILY_ROOMS) for k, n in zip(P.venue_key, nn)]
    # expected-busy boost (documented in docs/venuesites/README.md): modest by design
    ev = pd.to_numeric(P.venue_music_evidence, errors="coerce").fillna(0)
    P["boost"] = np.minimum(BOOST_CAP, DAILY_BOOST * P.daily_room + 1.0 * np.maximum(P.n_event_sources - 1, 0)
                            + 0.25 * np.minimum(ev, 8))
    P["volume"] = P.events + P.boost
    P["priority"] = (P.volume * P.gap).round(2)
    P.loc[P.closed_or_possibly, "priority"] *= 0.5
    D = pd.read_parquet(ROOT / "data/display/venue_display.parquet", columns=["venue_id", "lat", "lon"]).set_index("venue_id")
    lat, lon = P.venue_key.map(D.lat), P.venue_key.map(D.lon)
    P["outside_nyc"] = (lat < 40.49) | (lat > 40.92) | (lon < -74.27) | (lon > -73.68)
    P.loc[P.venue_key.isin(EXCLUDE), "outside_nyc"] = True
    P.loc[P.outside_nyc, "priority"] = 0.0
    P = P.sort_values("priority", ascending=False).reset_index(drop=True)
    P["rank"] = np.arange(1, len(P) + 1)
    reg = pd.read_parquet(DATA / "registry.parquet")
    best = (reg.sort_values("confidence", ascending=False).groupby("venue_id")
            .apply(lambda d: d.iloc[0].url, include_groups=False))
    P["best_known_url"] = P.venue_key.map(best)
    P.to_parquet(DATA / "priority.parquet", index=False)
    P.to_csv(DATA / "priority.csv", index=False)
    A[["event_id", "venue_key", "attributed_by", "gap"]].to_parquet(DATA / "attribution.parquet", index=False)
    return P


if __name__ == "__main__":
    P = rank()
    pd.set_option("display.width", 250)
    print(P.head(40)[["rank", "venue_key", "venue_name", "events", "linked", "boost", "gap", "priority",
                      "miss_datetime", "miss_price", "miss_performers", "miss_ticket", "best_known_url"]].to_string())
