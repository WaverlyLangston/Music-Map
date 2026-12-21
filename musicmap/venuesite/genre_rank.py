"""Genre round ranking: which venues to build collectors for, by target genre family (2026-12-20).

  python -m musicmap.venuesite.genre_rank      -> data/venuesites/genre_rank.csv

Targets and their order come from config/venuesites/genre_targets.csv (families of config/genres.csv, plus genre and
title words for avant-garde, which has no family of its own; DIY from diy.py's points). Per venue:
  families     target families with share >= 15% of its known-genre shows and >= 2 shows, or its top target family;
               basis "GN" (data/genre/venue_genres.csv shares, event_genres.parquet genre words), "aggregator tags"
               (DoNYC genre tags; NYC Noise and Oh My Rockness listings count toward their genre), or "titles"
               (January-February event names with a target word, for venues GN has nothing on). Targeting labels only,
               not vetted genre.
  nights_agg   January-February nights with a music show (fit / likely / borderline) in the event display, or with any
               aggregator listing (larger of the two), by venue
               (venue id from the linked map events, else an exact normalised name match to data/core/venues)
  nights_own   the venue's own-site December count from discovery (own_dec_events), scaled to two months x 2, used
               only when larger (rank volume = max)
  group        A (collector exists) / B (known platform, none yet) / C (custom) from discovery_summary.csv;
  access       browser for DICE / VenuePilot / JS widgets the cloud checker can't open, else fetch
  status       accepted / built / side draft / rejected / none (config files, side configs, acceptance.csv)
Order: family priority, then group A before B before C (reuse first) unless a C venue has >= 3x the nights, then
volume. Sets are never counted (nights, not performances).
"""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd
import yaml

from .settings import DATA

ROOT = Path(__file__).resolve().parents[2]
OUT = DATA / "genre_rank.csv"
BROWSER = {"dice_venue", "dice", "dice_widget", "venuepilot", "hart_gcal"}


def _norm(s) -> str:
    s = "" if s is None or pd.isna(s) else str(s)
    s = s.lower().replace("&", " and ")
    s = re.sub(r"^the\s+", "", s)
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def _targets():
    T = pd.read_csv(ROOT / "config/venuesites/genre_targets.csv")
    fam = dict(zip(T[T.kind == "family"].value, T[T.kind == "family"].target))
    gw = set(T[T.kind == "genre"].value)
    words = list(T[T.kind == "word"].value)
    prio = T.groupby("target").priority.min().to_dict()
    tags = dict(zip(T[T.kind == "tag"].value, T[T.kind == "tag"].target))
    srcs = dict(zip(T[T.kind == "source"].value, T[T.kind == "source"].target))
    return fam, gw, words, prio, tags, srcs


def aggregator_evidence(by_name: dict, tags: dict, srcs: dict) -> tuple[dict, pd.Series]:
    """Aggregator listings in the window: per venue, events per target family from the source's own genre tags
    (DoNYC) or from a genre-specific source (NYC Noise, Oh My Rockness); and nights with any listing."""
    import json
    base = DATA.parent / "events/observations"
    ev, tagged = [], {}
    for f in sorted((base / "events").glob("*.parquet")):
        src = f.stem
        if src == "venue_site" or not (base / "venues" / f.name).exists():
            continue
        E = pd.read_parquet(f, columns=["event_obs_id", "date", "genre_raw", "music_evidence"])
        Vn = pd.read_parquet(base / "venues" / f.name, columns=["event_obs_id", "name_raw"])
        E = E.merge(Vn, on="event_obs_id", how="left")
        E = E[E.date.astype(str) >= "2027-01-01"]
        E["venue_id"] = E.name_raw.map(lambda n: by_name.get(_norm(n)))
        E = E.dropna(subset=["venue_id"])
        ev.append(E[["venue_id", "date"]])
        for r in E.itertuples():
            ts = set()
            if src in srcs:
                ts.add(srcs[src])
            try:
                for g in json.loads(r.genre_raw) if isinstance(r.genre_raw, str) else []:
                    if g in tags:
                        ts.add(tags[g])
            except (json.JSONDecodeError, TypeError):
                pass
            d = tagged.setdefault(r.venue_id, {"n": 0, "cnt": {}})
            if src in srcs or (isinstance(r.genre_raw, str) and r.genre_raw not in ("[]", "")):
                d["n"] += 1
            for t in ts:
                d["cnt"][t] = d["cnt"].get(t, 0) + 1
    nights = pd.concat(ev).groupby("venue_id").date.nunique() if ev else pd.Series(dtype=int)
    return tagged, nights


def _statuses() -> dict:
    st = {}
    for f in (ROOT / "config/venuesites").glob("v_*.yaml"):
        st[f.stem] = (yaml.safe_load(f.read_text()) or {}).get("status") or "built"
    for f in ROOT.glob("sidework/*/configs/v_*.yaml"):
        st.setdefault(f.stem, "side draft")
    acc = DATA / "acceptance.csv"
    if acc.exists():
        A = pd.read_csv(acc, dtype=str)
        for v in A[A.verdict == "accepted"].venue_id:
            st[v] = "accepted"
    return st


def build(include_accepted: bool = False) -> pd.DataFrame:
    fam_t, gwords, twords, prio, tags, srcs = _targets()
    V = pd.read_parquet(DATA.parent / "core/venues.parquet")
    V = V[V.site_status.isin(["live", "redirected", "unknown", "unchecked", "blocked"])]
    by_name = {}
    for r in V.itertuples():
        by_name.setdefault(_norm(r.name), r.venue_id)

    # --- nights per venue (Jan-Feb), from the event display (all deduped events) and the map's linked events
    D = pd.read_parquet(DATA.parent / "eventdisplay/event_display.parquet")
    D = D[D.fit_class.isin(["fit", "likely_fit", "borderline"]) & (D.date >= "2027-01-01")]
    P = pd.read_parquet(DATA.parent / "linking/event_points.parquet")[["event_id", "venue_id"]]
    D = D.merge(P, on="event_id", how="left")
    D["venue_id"] = D.venue_id.fillna(D.venue_name.map(lambda n: by_name.get(_norm(n))))
    D = D.dropna(subset=["venue_id"])
    nights = D.groupby("venue_id").date.nunique().rename("nights_agg")
    titles = D.groupby("venue_id").name.apply(lambda s: " | ".join(map(str, s)))

    # --- family evidence
    rows = {}
    G = pd.read_csv(DATA.parent / "genre/venue_genres.csv")
    for g in G.itertuples():
        cnt = {}
        for part in str(g.shares or "").split("; "):
            m = re.match(r"\s*(.+?)\s+(\d+)\s*$", part)
            if not m:
                continue
            name, n = m.groups()
            t = fam_t.get(name)
            if t:
                cnt[t] = cnt.get(t, 0) + int(n)
        rows[g.venue_id] = {"known": int(g.shows_with_genre or 0), "cnt": cnt, "basis": "GN"}
    E = pd.read_parquet(DATA.parent / "genre/event_genres.parquet")
    for vid, gg in E.groupby("venue_id"):
        n = sum(any(w.strip() in gwords for w in str(x).split(",")) for x in gg.genre)
        if n:
            r = rows.setdefault(vid, {"known": len(gg), "cnt": {}, "basis": "GN"})
            r["cnt"]["avant-garde"] = r["cnt"].get("avant-garde", 0) + n
    agg, agg_nights = aggregator_evidence(by_name, tags, srcs)
    for vid, a in agg.items():
        if not a["cnt"]:
            continue
        r = rows.get(vid)
        if r is None or not r["cnt"]:
            rows[vid] = {"known": a["n"], "cnt": dict(a["cnt"]), "basis": "aggregator tags"}
        else:                              # both: add the aggregator counts on top of GN
            for t, n in a["cnt"].items():
                r["cnt"][t] = r["cnt"].get(t, 0) + n
            r["known"] += a["n"]
            r["basis"] = "GN + aggregator tags"
    wrx = re.compile(r"\b(?:%s)\b" % "|".join(map(re.escape, twords)), re.I)
    for vid, t in titles.items():
        if vid in rows and rows[vid]["cnt"]:
            continue
        n = len(wrx.findall(t))
        if n:
            rows[vid] = {"known": int(D[D.venue_id == vid].shape[0]), "cnt": {"avant-garde": n}, "basis": "titles"}

    disc = pd.read_csv(DATA / "discovery_summary.csv") if (DATA / "discovery_summary.csv").exists() else pd.DataFrame()
    disc = disc.drop_duplicates("venue_id").set_index("venue_id") if len(disc) else disc
    ph = pd.read_csv(DATA / "phase2_rank.csv").drop_duplicates("venue_key").set_index("venue_key")
    pg = pd.read_csv(DATA / "phase2_groups.csv").drop_duplicates("vid").set_index("vid")
    qb = pd.read_csv(ROOT / "docs/queue-batches.csv").drop_duplicates("venue_id").set_index("venue_id")
    st = _statuses()

    out = []
    for vid, r in rows.items():
        known = max(r["known"], 1)
        fams = {t: n for t, n in r["cnt"].items() if (n / known >= 0.15 and n >= 2)}
        if not fams and r["cnt"] and known <= 3:      # very little evidence: its one target family, marked thin
            t, n = max(r["cnt"].items(), key=lambda kv: kv[1])
            fams = {t: n}
        diy = float(ph.diy_points.get(vid, float("nan"))) if vid in ph.index else float("nan")
        if diy == diy and diy >= 4:
            fams["DIY"] = 0
        if not fams:
            continue
        if st.get(vid) == "accepted" and not include_accepted:
            continue                                  # already collected; coverage report counts it
        d = disc.loc[vid] if len(disc) and vid in disc.index else None
        coll = (d.collector if d is not None else None) or (qb.collector.get(vid) if vid in qb.index else None)
        grp = d.group if d is not None else None
        if grp is None and vid in pg.index:
            real = str(pg.real.get(vid) or "")
            grp, coll = real[:1] or None, coll or (real[2:] or None)
        own = float(d.own_dec_events) if d is not None and pd.notna(d.own_dec_events) else None
        na = max(int(nights.get(vid, 0)), int(agg_nights.get(vid, 0)))
        vol = max(na, round(own * 2) if own and diy == diy and diy >= 2 else 0)
        name = V.set_index("venue_id").name.get(vid) if vid in set(V.venue_id) else None
        for t, n in fams.items():
            out.append({"target": t, "priority": prio.get(t, 9), "venue_id": vid, "venue_name": name,
                        "families": "; ".join(f"{k} {v}/{known}" if k != "DIY" else "DIY" for k, v in fams.items()),
                        "basis": r["basis"], "nights_agg": na, "own_dec_events": own, "volume": vol,
                        "group": grp, "thin": known <= 3, "collector": coll,
                        "access": "browser" if (coll or "") in BROWSER else "fetch",
                        "blocked": bool(d.blocked) if d is not None and pd.notna(d.blocked) else None,
                        "diy_points": diy if diy == diy else None, "status": st.get(vid, "none"),
                        "queue_batch": qb.batch.get(vid) if vid in qb.index else None})
    R = pd.DataFrame(out)
    if R.empty:
        return R
    gorder = R.group.map({"A": 0, "B": 1, "C": 2}).fillna(3)
    R["order_key"] = gorder
    # a custom (C) site far larger than the reusable ones goes with them
    for t, g in R.groupby("target"):
        top_ab = g[g.group.isin(["A", "B"])].volume.max() if g.group.isin(["A", "B"]).any() else 0
        big = g.index[(g.group == "C") & (g.volume >= 3 * max(top_ab, 1))]
        R.loc[big, "order_key"] = 0
    R = R.sort_values(["priority", "order_key", "volume"], ascending=[True, True, False]).drop(columns="order_key")
    R["rank_in_family"] = R.groupby("target").cumcount() + 1
    return R


def main() -> None:
    R = build()
    R.to_csv(OUT, index=False)
    print(f"{len(R)} venue-family rows -> {OUT}")
    if len(R):
        print(R.groupby("target").size().to_string())


if __name__ == "__main__":
    main()
