"""Data-quality report -> docs/metrics.md (coverage per source, match rates, completeness, labeled accuracy)."""
from __future__ import annotations

import json
from datetime import datetime

import pandas as pd

from . import config


def _j(p):
    p = config.DATA / p
    return json.loads(p.read_text()) if p.exists() else None


def _pq(p):
    p = config.DATA / p
    return pd.read_parquet(p) if p.exists() else None


def run() -> dict:
    L = []
    now = datetime.now(config.TZ)
    L += [f"# Data-quality metrics", f"_generated {now:%Y-%m-%d %H:%M} ET_", ""]
    cov = config.LEADS / "coverage.json"
    if cov.exists():
        C = pd.DataFrame(json.loads(cov.read_text()))  # {metric: {source: value}}
        if "fetch" not in C.columns:
            C = C.T
        L += ["## M1 · Lead coverage by source", "",
              "| source | events seen | lead rows | distinct venues | venues w/ pilot ZIP | robots-blocked | error |", "|---|---|---|---|---|---|---|"]
        for s, r in C.iterrows():
            f = r["fetch"] if isinstance(r["fetch"], dict) else {}
            L.append(f"| {s} | {r['events']} | {r['lead_rows']} | {r['distinct_venues']} | {r['venues_with_pilot_zip']} | "
                     f"{f.get('robots_blocked', '')} | {(r['error'] or '')[:60]} |")
        L.append("")
    m = _j("match_stats.json")
    V, X = _pq("venues.parquet"), _pq("venue_source_ids.parquet")
    if m and V is not None:
        L += ["## M1 · Matching", "",
              f"- records in pilot: {m['records']} ({m['leads_in_pilot']} event-source leads) · candidate pairs {m['candidate_pairs']}",
              f"- accepted pairs {m['accepted_pairs']} · borderline (review/LLM queue) {m['borderline_pairs']}",
              f"- approaches: both agree {m['approach_agreement']['both']} · rules only {m['approach_agreement']['det_only']} · Splink only {m['approach_agreement']['splink_only']}",
              f"- **venues: {len(V)}** · multi-room {m['multi_room_venues']} · with BIN {int(V['bin'].notna().sum())} · "
              f"website {int(V['website'].notna().sum())} · phone {int(V['phone'].notna().sum())} · email {int(V['email'].notna().sum())}",
              f"- venues by # of independent event sources: {m['venues_by_n_lead_sources']}", ""]
        if X is not None:
            t = X.groupby("source").agg(records=("source_id", "size"), venues=("venue_id", "nunique")).reset_index()
            L += ["| source | records linked | venues covered | share of venues |", "|---|---|---|---|"]
            L += [f"| {r.source} | {r.records} | {r.venues} | {r.venues/len(V):.0%} |" for r in t.itertuples()]
            L.append("")
    E = _pq("events.parquet")
    if E is not None and len(E):
        meta = _pq("event_meta.parquet")
        SR = _pq("event_source_records.parquet")
        up = E[(E["event_day"] >= now.date())]
        L += ["## M2 · Events", "",
              f"- resolved events (next 21 days): {len(up)} at {up['venue_id'].nunique()} venues "
              f"({up['venue_id'].nunique()/len(V):.0%} of venues)" if V is not None else "",
              f"- source records: {len(SR)} · by tier: {SR['source_tier'].value_counts().sort_index().to_dict()}",
              f"- events confirmed by ≥2 sources: {int((meta['n_sources']>1).sum())} · cancelled: {int((E['status']=='cancelled').sum())} · recurring: {int(E['is_recurring'].sum())}",
              "", "| field | completeness |", "|---|---|"]
        for f in ["starts_at", "doors_at", "ends_at", "price_min", "is_free", "ticket_url", "age_restriction", "room_id"]:
            L.append(f"| {f} | {E[f].notna().mean():.0%} |")
        L.append("")
        pl = _pq("parser_log.parquet")
        if pl is not None and len(pl):
            L += [f"- venue-site parsers: {int(pl['ok'].sum())}/{len(pl)} venues parsed · methods: "
                  f"{pl.loc[pl['ok'], 'why'].value_counts().to_dict()}", ""]
    A = _pq("artists.parquet")
    if A is not None and len(A):
        L += [f"- artists: {len(A)} · MusicBrainz-linked {int(A['mbid'].notna().sum())} ({A['mbid'].notna().mean():.0%}) · "
              f"with website {int(A['website'].notna().sum())}", ""]
    w = _j("walk_stats.json")
    if w:
        L += ["## M3 · Walking times", "", f"- method: {w['method']} at {w['walk_kmh']} km/h · grid cells {w['cells']} · "
              f"cells with ≥1 venue in 30 min {w['cells_with_any_venue']} · pairs {w['pairs_le_30']}",
              f"- detour ratio network/crow-fly p50, p95: {w['detour_ratio_p50_p95']}", "",
              "| sanity route | minutes | expected | ok |", "|---|---|---|---|"]
        L += [f"| {c['route']} | {c.get('minutes', c.get('result'))} | {c.get('expected','')} | {c.get('ok','')} |" for c in w["sanity_checks"]]
        L.append("")
    gold = config.DATA / "vetting" / "gold.parquet"
    if gold.exists():
        from .vetting import precision_by_band
        G = pd.read_parquet(gold)
        L += ["## Labeled accuracy (holdout split only)", "", f"gold labels: {len(G)} ({G['kind'].value_counts().to_dict()})", ""]
        for kind in G["kind"].unique():
            t = precision_by_band(kind)
            if len(t):
                L += [f"**{kind}**", "", "| band | n | accuracy |", "|---|---|---|"]
                L += [f"| {r.band} | {r.n} | {r.precision:.0%} |" for r in t.itertuples()]
                L.append("")
    else:
        L += ["## Labeled accuracy", "", "_No labels yet — see the vetting sheet._", ""]
    (config.ROOT / "docs").mkdir(exist_ok=True)
    (config.ROOT / "docs" / "metrics.md").write_text("\n".join(x for x in L if x is not None) + "\n")
    return {"lines": len(L)}
