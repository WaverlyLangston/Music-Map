"""Linking stage 3: map points, review list, pair decisions, link ledger, DuckDB views.

Writes data/linking/{event_points.parquet (GeoParquet), event_points.geojson, review_unmatched.parquet,
pair_decisions.parquet, venue_link_ledger.parquet}, docs/linking/review-unmatched.md and data/linking/linking.duckdb.
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import duckdb
import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry import Point, shape

from . import match as M

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/linking"
WORK = OUT / "work"
DOCS = ROOT / "docs/linking"
TODAY = date.today().isoformat()


def _n(x):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else x


def performer_cards() -> dict:
    """event_id -> JSON list of trusted performers' display values (performer pipeline, display_ok only)."""
    pd_ = ROOT / "data/performerdisplay"
    if not (pd_ / "performer_display_events.parquet").exists():
        return {}
    pe = pd.read_parquet(pd_ / "performer_display_events.parquet")
    from ..curated import apply_performers
    pf = apply_performers(pd.read_parquet(pd_ / "performer_display.parquet"))
    pf = pf[pf.display_ok]
    cols = ["website_url", "spotify_url", "bandcamp_url", "youtube_url", "apple_music_url", "soundcloud_url"]
    card = {r.performer_id: {"performer_id": r.performer_id, "name": r.display_name,
                             **{c.replace("_url", ""): getattr(r, c) for c in cols if isinstance(getattr(r, c), str)}}
            for r in pf.itertuples(index=False)}
    out = {}
    for e, g in pe.sort_values(["event_id", "billing_order"]).groupby("event_id"):
        cs = [dict(card[p], role=r) for p, r in zip(g.performer_id, g.role) if p in card]
        if cs:
            out[e] = json.dumps(cs)
    return out


def zcta_lookup(points: gpd.GeoDataFrame) -> pd.Series:
    g = json.loads((ROOT / "data/collect/ref/modzcta.geojson").read_text())
    z = gpd.GeoDataFrame([{"zcta": f["properties"]["modzcta"], "geometry": shape(f["geometry"])}
                          for f in g["features"]], crs="EPSG:4326")
    j = gpd.sjoin(points[["geometry"]], z, how="left", predicate="within")
    return j[~j.index.duplicated()].zcta


def own_calendar_silent(P: pd.DataFrame, n_src: dict) -> set:
    """VS8b: one source, no start time, at a venue whose own collected calendar lists shows both before and after that
    night but not this one (a monthly print listing from weeks earlier, or one act of a longer bill)."""
    own = P[P._vs].groupby("venue_id").date.agg(["min", "max"])
    x = P[~P._vs & P.start.isna() & P.venue_id.isin(own.index)]
    return {r.event_id for r in x.itertuples() if n_src.get(r.event_id, 1) == 1 and own.at[r.venue_id, "min"] <= r.date <= own.at[r.venue_id, "max"]}


def off_by_an_hour(P: pd.DataFrame) -> set:
    """VS8c: a listing no venue-site observation backs, up to an hour from the venue's own listing that night and with an act in
    common, is the same show with doors or a rounded time given as the start. The venue's own listing stays."""
    from ..eventdisplay.single_shows import acts, minutes, shares
    own: dict[tuple, list] = {}
    for r in P[P._vs & P.start.notna()].itertuples():
        own.setdefault((r.venue_id, r.date), []).append((minutes(r.start), acts(r.performers)))
    out = set()
    for r in P[~P._vs & P.start.notna()].itertuples():
        t, a = minutes(r.start), acts(r.performers)
        if t is not None and any(m is not None and abs(m - t) <= 60 and shares(a, b) for m, b in own.get((r.venue_id, r.date), [])):
            out.add(r.event_id)
    return out


def build(t=None):
    t = t or M.thresholds()
    ev = pd.read_parquet(WORK / "events.parquet")
    eo = pd.read_parquet(WORK / "ev_obs.parquet")
    V = pd.read_parquet(WORK / "venues.parquet").set_index("venue_id")
    S = pd.read_parquet(WORK / "pairs_scored.parquet")
    D = pd.read_parquet(WORK / "event_decisions.parquet")
    hard = pd.read_csv(OUT / "review/hard_pairs.csv") if (OUT / "review/hard_pairs.csv").exists() else None

    # ------------------------------------------------------------- map points --
    m = D[D.decision == "match"].merge(ev, on="event_id").merge(
        S[["event_id", "venue_id", "score", "n_signals", "strong", "signals", "distance_m", "via", "name_level",
           "display_sim"]], on=["event_id", "venue_id"])
    rooms = eo.dropna(subset=["room"]).groupby("event_id").room.first()
    dir_ev = set(eo[eo.source == "nycjazzrecord_dir"].event_id)
    rows = []
    for r in m.itertuples(index=False):
        v = V.loc[r.venue_id]
        flags = []
        dist = _n(r.distance_m)
        dflag = dist is None or dist > t["distance_flag_m"]
        if dflag:
            flags.append("distance" if dist is not None else "no_event_geocode")
        if "directory" in r.strong or r.event_id in dir_ev and "location" not in r.strong:
            flags.append("source_directory")
        if r.name_level in ("near", "loose"):
            flags.append(f"name_{r.name_level}")
        if r.display_sim < 0.8:
            flags.append("alias_name")
        reason = (f"{r.n_signals} signals ({r.strong}); margin {r.margin:.1f}; "
                  + ("no event geocode" if dist is None else f"event geocode {dist:.0f} m from pin"))
        rows.append(dict(
            event_id=r.event_id, venue_id=r.venue_id, lat=float(v.d_lat), lon=float(v.d_lon),
            event_name=r.name, date=r.date, start=r.start, doors=r.doors, performers=r.performers,
            times_text=_n(getattr(r, "times_text", None)),
            ticket_url=r.ticket_url, info_url=r.info_url, price=r.price, age_policy=r.age_policy, status=r.status,
            venue_name=v.d_name, venue_address=v.d_address, venue_website=_n(v.d_website),
            room=_n(r.room) or rooms.get(r.event_id), parent_id=r.parent_id, same_night_group=r.same_night_group,
            series_id=r.series_id, borough=_n(v.borough_best), match_confidence=round(min(1.0, r.score / 12.5), 3),
            match_score=r.score, match_margin=round(float(r.margin), 2), n_signals=int(r.n_signals),
            signals=r.signals, method="rule", distance_m=dist, distance_flag=bool(dflag),
            flags=",".join(flags), reason=reason[:200]))
    P = pd.DataFrame(rows)
    # VS8: at a venue whose own site is collected (accepted), an event no venue-site observation backs that sits on
    # the same date and start as a venue-site event is a stale or mis-titled aggregator listing: it is left off the
    # map and written to review/superseded_by_venue_site.csv (the venue site's own listing stays)
    vs_ev = set(eo[eo.source == "venue_site"].event_id)
    P["_vs"] = P.event_id.isin(vs_ev)
    slot = P[P._vs].groupby(["venue_id", "date", "start"]).size()
    sup = P[~P._vs & P.set_index(["venue_id", "date", "start"]).index.isin(slot.index)
            & P.start.notna()]
    off = off_by_an_hour(P)
    print(f"VS8c: {len(off)} listings within an hour of the venue's own listing of the same act")
    sup = pd.concat([sup, P[P.event_id.isin(off - set(sup.event_id))]])
    untimed = own_calendar_silent(P, dict(eo.assign(s=eo.source.str.replace("_dir$", "", regex=True)).groupby("event_id").s.nunique()))
    print(f"VS8b: {len(untimed)} untimed single-source listings at venues whose own calendar covers that night without them")
    sup = pd.concat([sup, P[P.event_id.isin(untimed)]])
    if len(sup):
        (OUT / "review").mkdir(parents=True, exist_ok=True)
        sup[["event_id", "venue_id", "venue_name", "date", "start", "event_name"]].to_csv(
            OUT / "review/superseded_by_venue_site.csv", index=False)
    P = P[~P.event_id.isin(sup.event_id)].drop(columns="_vs")
    print(f"VS8: {len(sup)} aggregator events superseded by a venue-site event at the same slot")
    P["performer_cards"] = P.event_id.map(performer_cards())
    for c in ("performers",):
        P[c] = P[c].map(lambda x: json.dumps(list(x)) if isinstance(x, (list, np.ndarray)) else x)
    G = gpd.GeoDataFrame(P, geometry=[Point(xy) for xy in zip(P.lon, P.lat)], crs="EPSG:4326")
    G["zcta"] = zcta_lookup(G).values
    cols = [c for c in G.columns if c != "geometry"] + ["geometry"]
    G = G[cols]
    G.to_parquet(OUT / "event_points.parquet", index=False)
    G.to_file(OUT / "event_points.geojson", driver="GeoJSON")

    # ---------------------------------------------------------------- review --
    from . import closedcheck
    C = closedcheck.run(D, S, t, TODAY)
    U = D[(D.decision != "match") & ~D.event_id.isin(C.event_id)].merge(ev[["event_id", "name", "date", "start", "venue_name", "parent_id",
                                           "same_night_group", "series_id"]], on="event_id")
    obs_g = eo.groupby("event_id")
    urows = []
    for r in U.itertuples(index=False):
        o = obs_g.get_group(r.event_id) if r.event_id in obs_g.groups else eo.iloc[0:0]
        names = sorted({x for x in o.name_raw.dropna()})
        addrs = sorted({x for x in o.address_raw.dropna()})
        ids = sorted({p for ps in o.pids for p in (list(ps) if ps is not None else [])})
        cands = S[(S.event_id == r.event_id) & (S.score > 0)].head(3)
        top = []
        for c in cands.itertuples(index=False):
            v = V.loc[c.venue_id]
            top.append(dict(venue_id=c.venue_id, name=_n(v.d_name) or _n(v.v_name),
                            address=_n(v.d_address) or _n(v.v_address), eligible=bool(c.eligible),
                            ineligible_reason=_n(c.ineligible_reason), score=c.score, n_signals=int(c.n_signals),
                            signals=c.strong, distance_m=_n(c.distance_m), constraints=c.constraints))
        detail = r.detail
        if r.unmatched_reason == "venue_ineligible" and cands.size:
            detail = f"venue_ineligible: {r.detail}"
        urows.append(dict(
            event_id=r.event_id, event_name=r.name, date=r.date, start=r.start,
            event_venue_names=json.dumps(names), event_venue_addresses=json.dumps(addrs[:4]),
            event_venue_ids=json.dumps(ids), sources=",".join(sorted(set(o.source))),
            unmatched_reason=r.unmatched_reason, detail=str(detail)[:300], parent_id=r.parent_id,
            same_night_group=r.same_night_group, series_id=r.series_id,
            top_venue_id=top[0]["venue_id"] if top else None, top_venue_name=top[0]["name"] if top else None,
            top_venue_address=top[0]["address"] if top else None,
            top_eligible=top[0]["eligible"] if top else None, top_score=top[0]["score"] if top else None,
            top_signals=top[0]["signals"] if top else None, margin=_n(r.margin),
            candidates=json.dumps(top, default=str)))
    R = pd.DataFrame(urows)
    R.to_parquet(OUT / "review_unmatched.parquet", index=False)

    # -------------------------------------------------------- pair decisions --
    PD = S[S.score > 0].copy()
    PD["method"] = "rule"
    if hard is not None:
        PD = PD.merge(hard[["event_id", "venue_id", "judgement"]].rename(columns={"judgement": "claude_judgement"}),
                      on=["event_id", "venue_id"], how="left")
    PD = PD.rename(columns={"constraints": "constraint_hits"})
    PD.to_parquet(OUT / "pair_decisions.parquet", index=False)

    # ---------------------------------------------------------------- ledger --
    L = ledger(eo, D, S, hard)
    L.to_parquet(OUT / "venue_link_ledger.parquet", index=False)

    # accumulating ledgers: event-source venue ids (from mapped events only) and rooms/aliases
    from . import ledgers
    K = pd.read_parquet(WORK / "venue_keys.parquet")
    Vr = V.reset_index()
    ido = ledgers.observe_ids(eo, D, K)
    IDS = ledgers.summarize_ids(ido)
    ledgers.id_report(IDS, G)
    REL = ledgers.observe_relations(eo, D, S, K, Vr)

    review_md(R, G)
    duck(G, R, PD)
    print(f"closed-venue review {len(C)}  id ledger {len(IDS)} ids  relation observations {len(REL)}")
    print(f"points {len(G)}  review {len(R)}  pairs {len(PD)}  ledger {len(L)} "
          f"({L.status.value_counts().to_dict()})")
    return G, R, PD, L


def ledger(eo, D, S, hard) -> pd.DataFrame:
    """One row per (event-side venue key, venue): confirmed when every event carrying the key mapped to that venue,
    review when the key's events were held back, rejected for pairs Claude judged wrong in the hard-pair review.
    Merged with the existing ledger: first_seen kept, rejections never dropped."""
    eo = eo[eo.source != "nycjazzrecord_dir"].copy()
    eo["key"] = [M.ev_side_key(o) for o in eo.to_dict("records")]
    ek = eo[["event_id", "key", "source"]].drop_duplicates()
    dm = D.set_index("event_id")
    top = S[S["rank"] == 1].set_index("event_id")
    rows = []
    for k, g in ek.groupby("key"):
        evs = list(g.event_id.unique())
        mapped = dm.loc[evs]
        mv = mapped[mapped.decision == "match"].venue_id
        if len(mv) and mv.nunique() == 1 and len(mv) == len(evs):
            vid, status, method = mv.iloc[0], "confirmed", "rule"
            sig = top.loc[mv.index[0]].strong if mv.index[0] in top.index else ""
        else:
            tv = [top.loc[e].venue_id for e in evs if e in top.index]
            vid = pd.Series(tv).mode().iloc[0] if tv else None
            status, method = "review", "rule"
            sig = ";".join(sorted({str(dm.loc[e].unmatched_reason) if isinstance(dm.loc[e].unmatched_reason, str) else "matched_elsewhere" for e in evs}))
        rows.append(dict(key=k, source=g.source.iloc[0], venue_id=vid, status=status,
                         confidence=1.0 if status == "confirmed" else None, signals=sig, method=method,
                         first_seen=TODAY, last_seen=TODAY, event_count=len(evs), notes=None))
    if hard is not None:
        hk = hard[hard.judgement == "N"].merge(ek, on="event_id")
        for r in hk.drop_duplicates(["key", "venue_id"]).itertuples(index=False):
            rows.append(dict(key=r.key, source=r.source, venue_id=r.venue_id, status="rejected", confidence=0.0,
                             signals=r.strong, method="claude", first_seen=TODAY, last_seen=TODAY, event_count=0,
                             notes=f"hard-pair review: {r.note}" if isinstance(r.note, str) else "hard-pair review"))
    L = pd.DataFrame(rows)
    old_p = OUT / "venue_link_ledger.parquet"
    if old_p.exists():
        old = pd.read_parquet(old_p)
        L = L.merge(old[["key", "venue_id", "first_seen"]].rename(columns={"first_seen": "fs_old"}),
                    on=["key", "venue_id"], how="left")
        L["first_seen"] = L.fs_old.fillna(L.first_seen)
        L = L.drop(columns="fs_old")
        keep = old[(old.status == "rejected") & ~old.set_index(["key", "venue_id"]).index.isin(
            L.set_index(["key", "venue_id"]).index)]
        L = pd.concat([L, keep], ignore_index=True)
    return L.drop_duplicates(["key", "venue_id", "status"])


def review_md(R: pd.DataFrame, G) -> None:
    DOCS.mkdir(parents=True, exist_ok=True)
    lines = [f"# Unmatched displayable performances — review list ({TODAY})", "",
             f"{len(R)} of {len(R) + len(G)} displayable performances have no map point. "
             "Data: `data/linking/review_unmatched.parquet` (top 3 candidates per event in `candidates`).", "",
             "## By reason", "", "| reason | events |", "|---|---|"]
    for k, v in R.unmatched_reason.value_counts().items():
        lines.append(f"| {k} | {v} |")
    lines += ["", "## Recurring event-side venues (likely missing from or weak in the venue dataset)", "",
              "| event-side venue | events | reason(s) | top candidate | eligible | candidate signals |",
              "|---|---|---|---|---|---|"]
    R2 = R.copy()
    R2["ev_venue"] = R2.event_venue_names.map(lambda s: (json.loads(s) or ["(no name)"])[0])
    grp = R2.groupby("ev_venue").agg(n=("event_id", "size"),
                                      reasons=("unmatched_reason", lambda s: ", ".join(sorted(set(s)))),
                                      top=("top_venue_name", lambda s: s.dropna().iloc[0] if s.notna().any() else ""),
                                      elig=("top_eligible", "first"), sig=("top_signals", "first")).sort_values(
        "n", ascending=False)
    for name, r in grp.iterrows():
        lines.append(f"| {name} | {r.n} | {r.reasons} | {r.top or '—'} | {r.elig} | {r.sig or ''} |")
    lines += ["", "## Events", "", "| date | event | event-side venue | reason | detail | top candidate |",
              "|---|---|---|---|---|---|"]
    for r in R2.sort_values(["unmatched_reason", "date"]).itertuples(index=False):
        det = str(r.detail).replace("|", "/")[:120]
        lines.append(f"| {r.date} | {str(r.event_name).replace('|', '/')[:60]} | {r.ev_venue} | "
                     f"{r.unmatched_reason} | {det} | {r.top_venue_name or '—'} |")
    (DOCS / "review-unmatched.md").write_text("\n".join(lines) + "\n")


def duck(G, R, PD) -> None:
    p = OUT / "linking.duckdb"
    if p.exists():
        p.unlink()
    con = duckdb.connect(str(p))
    for name, f in [("event_points", "event_points.parquet"), ("review", "review_unmatched.parquet"),
                    ("pairs", "pair_decisions.parquet"), ("ledger", "venue_link_ledger.parquet"),
                    ("closed_review", "closed_venue_review.parquet"), ("venue_ids", "../eventdedupe/venue_id_ledger/venue_ids.parquet"),
                    ("venue_relations", "ledger/venue_relations.parquet")]:
        if not (OUT / f).exists():
            continue
        con.execute(f"create table {name} as select * exclude (geometry) from '{OUT / f}'" if name == "event_points"
                    else f"create table {name} as select * from '{OUT / f}'")
    # the final dataset: confident events x confident venues x confident match, with trusted performers' cards.
    # The map shows the venue only (no room); `room` stays in event_points as data.
    con.execute("""create view map_points as select event_id, venue_id, lat, lon, event_name, date, start, doors, times_text,
        performers, performer_cards, ticket_url, info_url, price, age_policy, status, venue_name, venue_address,
        venue_website, parent_id, same_night_group, series_id, borough, zcta, match_confidence, distance_flag, flags
        from event_points""")
    con.execute("create view unmatched_review as select * from review")
    con.execute("create view flagged_points as select * from event_points where distance_flag or flags <> ''")
    con.close()


if __name__ == "__main__":
    build()
