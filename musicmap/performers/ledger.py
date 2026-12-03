"""Name–link ledger: every observed (performer name, website / streaming / platform link) pairing, kept across runs.

  python -m musicmap.performers.ledger

The confirmed `performers` table is strict; this ledger is the wider memory it grows from. Each run appends what it
saw; repeated sightings of the same name with the same link (across events, sources and runs) raise confidence, and
conflicts (one link under many names, one name under many links of a type) lower it. Nothing here is displayed.

Writes
  data/performers/ledger/link_observations.parquet   one row per (observation, link): append-only across runs
  data/performers/ledger/name_link_pairs.parquet      one row per (name_norm, url_norm): counts, fetch facts, conflicts
"""
from __future__ import annotations

import os
from datetime import datetime, timezone

import pandas as pd

from .common import DEDUPE, OUT, WORK
from .names import fold, name_on_page

LEDGER = OUT / "ledger"
RUN_ID = os.environ.get("PERFORMER_RUN_ID", "2026-12-dec-v1")
GOOD_BASIS = {"performer_field", "artists_field"}


def build():
    LEDGER.mkdir(parents=True, exist_ok=True)
    L = pd.read_parquet(WORK / "obs_links.parquet")
    L = L[L.role.isin(["anchor", "supporting"])].copy()
    ko = pd.read_parquet(WORK / "key_obs.parquet")[["base", "split"]].drop_duplicates("base")
    lk = pd.read_parquet(DEDUPE / "links.parquet")[["event_obs_id", "event_id"]]
    L = L.merge(ko, left_on="perf_obs_id", right_on="base", how="left").merge(lk, on="event_obs_id", how="left")
    L["name_norm"] = L.name_raw.map(fold)
    L["name_quality"] = [("clean" if b in GOOD_BASIS and not s else "split_or_ocr")
                         for b, s in zip(L.name_basis, L.split.fillna(False))]
    L["run_id"] = RUN_ID
    L["recorded_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    obs = L[["run_id", "recorded_at", "perf_obs_id", "event_obs_id", "event_id", "source", "family", "name_raw",
             "name_norm", "name_basis", "name_quality", "link_type", "role", "url_norm", "url"]]
    p = LEDGER / "link_observations.parquet"
    if p.exists():
        old = pd.read_parquet(p)
        obs = pd.concat([old[old.run_id != RUN_ID], obs], ignore_index=True)
    obs.to_parquet(p, index=False)

    # ---- pair summary over all runs
    o = obs[obs.name_norm.str.len() > 0]
    g = o.groupby(["name_norm", "url_norm"])
    P = g.agg(link_type=("link_type", "first"), role=("role", "first"),
              names_seen=("name_raw", lambda s: sorted(set(s))[:5]),
              n_obs=("perf_obs_id", "nunique"), n_events=("event_id", "nunique"),
              n_sources=("source", "nunique"), n_families=("family", "nunique"),
              families=("family", lambda s: sorted(set(s))), n_runs=("run_id", "nunique"),
              n_clean=("name_quality", lambda s: int((s == "clean").sum())),
              first_seen=("recorded_at", "min"), last_seen=("recorded_at", "max")).reset_index()
    # conflicts: names per link (whole ledger) and links of the same type per name
    names_per_link = o.groupby("url_norm").name_norm.nunique()
    P["names_on_link"] = P.url_norm.map(names_per_link)
    lt = o.groupby(["name_norm", "link_type"]).url_norm.nunique()
    P["links_same_type_for_name"] = [int(lt.get((n, t), 0)) for n, t in zip(P.name_norm, P.link_type)]
    # fetch facts (latest fetch of the link)
    pages = pd.read_parquet(OUT / "fetch/pages.parquet")
    pg = {r.url_norm: r for r in pages.itertuples()}
    st, nm = [], []
    for r in P.itertuples():
        x = pg.get(r.url_norm)
        st.append(x.outcome if x is not None else None)
        nm.append(name_on_page(x.names, list(r.names_seen))[0] if x is not None and
                  x.outcome in ("live", "redirected") else None)
    P["fetch_status"] = st
    P["name_on_page"] = nm
    # link to the confirmed dataset where the pair is a registered anchor
    reg_p = OUT / "performer_registry.parquet"
    if reg_p.exists():
        reg = pd.read_parquet(reg_p)[["url_norm", "performer_id"]].drop_duplicates("url_norm")
        P = P.merge(reg, on="url_norm", how="left")
    else:
        P["performer_id"] = None
    # provisional score: repeated, independent, clean, confirmed on the page, conflict-free
    P["pair_score"] = (
        0.25 * (P.n_events.clip(upper=4) / 4) + 0.2 * (P.n_families.clip(upper=2) / 2) +
        0.1 * (P.n_runs.clip(upper=3) / 3) + 0.15 * (P.n_clean > 0) + 0.2 * P.name_on_page.notna() +
        0.1 * (P.role == "anchor")
        - 0.4 * (P.names_on_link > 1) - 0.3 * (P.links_same_type_for_name > 1)
        - 0.3 * P.fetch_status.isin(["dead"])).round(3)
    P["status"] = [("confirmed" if isinstance(pid, str) else
                    "conflict" if (a > 1 or b > 1) else
                    "repeated" if ev >= 2 else "single")
                   for pid, a, b, ev in zip(P.performer_id, P.names_on_link, P.links_same_type_for_name, P.n_events)]
    P.to_parquet(LEDGER / "name_link_pairs.parquet", index=False)
    print(f"observations {len(obs)}; pairs {len(P)}")
    print(P.status.value_counts().to_string())
    print(P[P.role == "anchor"].groupby("status").size().to_string())


if __name__ == "__main__":
    build()
