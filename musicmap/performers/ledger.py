"""Name–link ledger: every observed (performer name, website / streaming / platform link) pairing, kept across runs.

  python -m musicmap.performers.ledger

The confirmed `performers` table is strict; this ledger is the wider memory it grows from. Each run appends what it
saw; repeated sightings of the same name with the same link (across events, sources and runs) raise confidence, and
conflicts (one link under many names, one name under many links of a type) lower it. Nothing here is displayed.

Writes
  data/performers/ledger/link_observations.parquet   one row per (observation, link): append-only across runs
  data/performers/ledger/name_link_pairs.parquet      one row per (name_norm, url_norm): counts, fetch facts, conflicts
  data/performers/ledger/entities.parquet             one row per performer entity (name + own website / streaming
                                                      link): ONE stable performer_id for life, `confirmed` and
                                                      `confidence_level` as fields, every platform ID, genres
  data/performers/ledger/entity_registry.parquet      entity key -> performer_id, append-only (ids never change)

Confidence (Waverly, 2026-12-03): independent sightings = distinct (event, source family) pairs in which the same name
carries the same link; repeats of one listing do not count. 1 = single, 2 = probable, 3 = very likely,
4+ = highly certain. `confirmed` = passed the strict admission rule and Claude's review (performers.parquet).
"""
from __future__ import annotations

import os
import json
import secrets
from datetime import datetime, timezone

import pandas as pd

from .. import window
from .common import DEDUPE, OUT, WORK
from .names import fold, name_on_page

LEDGER = OUT / "ledger"
# one ledger run per window; December 2026 keeps the id it was registered under
RUN_ID = os.environ.get("PERFORMER_RUN_ID") or {"2026-12": "2026-12-dec-v1"}.get(window.label(), f"{window.label()}-v1")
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
    P["independent_sightings"] = P.merge(_indep_all(o), on=["name_norm", "url_norm"],
                                         how="left")["indep"].fillna(0).astype(int).values
    P["confidence_level"] = P.independent_sightings.map(level)
    P.to_parquet(LEDGER / "name_link_pairs.parquet", index=False)
    entities(o, P)
    print(f"observations {len(obs)}; pairs {len(P)}")
    print(P.status.value_counts().to_string())
    print(P[P.role == "anchor"].groupby("status").size().to_string())


LEVELS = {0: "none", 1: "single", 2: "probable", 3: "very likely"}


def level(n) -> str:
    n = int(n or 0)
    return LEVELS.get(n, "highly certain")


def _indep_all(o: pd.DataFrame) -> pd.DataFrame:
    """independent sightings per (name, link): distinct (event, source family) pairs; a source relisting the same
    event counts once, two families on one event count twice, one source on three events counts three times."""
    x = o.dropna(subset=["event_id"]).drop_duplicates(["name_norm", "url_norm", "event_id", "family"])
    return x.groupby(["name_norm", "url_norm"]).size().rename("indep").reset_index()


def entities(o: pd.DataFrame, P: pd.DataFrame):
    """performer entities: name_norm + an own-website / streaming link (anchor). One stable performer_id per entity,
    reused from the confirmed registry when the anchor is confirmed, otherwise minted once and kept forever."""
    A = P[(P.role == "anchor") & (P.n_clean > 0)].copy()
    reg_p = LEDGER / "entity_registry.parquet"
    reg = pd.read_parquet(reg_p) if reg_p.exists() else pd.DataFrame(columns=["entity_key", "performer_id",
                                                                                "first_registered"])
    conf_p = OUT / "performer_registry.parquet"
    conf = pd.read_parquet(conf_p) if conf_p.exists() else pd.DataFrame(columns=["url_norm", "performer_id"])
    conf_by_url = dict(zip(conf.url_norm, conf.performer_id))
    confirmed_ids = set(pd.read_parquet(OUT / "performers.parquet").performer_id) \
        if (OUT / "performers.parquet").exists() else set()
    known = dict(zip(reg.entity_key, reg.performer_id))
    used = set(reg.performer_id) | set(conf.performer_id)
    new_reg = []
    A["entity_key"] = A.name_norm + "|" + A.url_norm
    ids = []
    for r in A.itertuples():
        pid = conf_by_url.get(r.url_norm) or known.get(r.entity_key)
        if not pid:
            while True:
                pid = "pf_" + secrets.token_hex(6)
                if pid not in used:
                    used.add(pid)
                    break
        if r.entity_key not in known:
            known[r.entity_key] = pid
            new_reg.append({"entity_key": r.entity_key, "performer_id": pid, "first_registered": RUN_ID})
        ids.append(pid)
    A["performer_id"] = ids
    if new_reg:
        reg = pd.concat([reg, pd.DataFrame(new_reg)], ignore_index=True)
    reg.to_parquet(reg_p, index=False)
    # platform IDs and genres from the same observations that carry the anchor
    anchor_obs = o[o.role == "anchor"][["perf_obs_id", "name_norm", "url_norm"]]
    supp = o[o.role == "supporting"][["perf_obs_id", "url_norm", "link_type"]].rename(
        columns={"url_norm": "platform_id", "link_type": "platform"})
    sup = anchor_obs.merge(supp, on="perf_obs_id").groupby(["name_norm", "url_norm"]).apply(
        lambda g: json.dumps(sorted({f"{a}={b}" for a, b in zip(g.platform, g.platform_id)})),
        include_groups=False).rename("platform_ids").reset_index()
    # genres: from every observation of the same performer key under the same name (Songkick artist genres), and
    # the genres of the events they play (DoNYC / RA event genres, weaker: kept apart)
    import duckdb
    c = duckdb.connect()
    pg = c.execute("select perf_obs_id, event_obs_id, source, genre_raw from read_parquet("
                   "'data/events/observations/performers/*.parquet', union_by_name=true)").df()
    eg = c.execute("select event_obs_id, source, genre_raw from read_parquet("
                   "'data/events/observations/events/*.parquet', union_by_name=true) where genre_raw is not null").df()
    ko = pd.read_parquet(WORK / "key_obs.parquet")[["base", "performer_key", "name_n"]].drop_duplicates("base")
    ent_keys = anchor_obs.merge(ko, left_on="perf_obs_id", right_on="base")[["name_norm", "url_norm",
                                                                             "performer_key"]].drop_duplicates()
    allobs = ko.merge(pg, left_on="base", right_on="perf_obs_id")
    allobs["name_norm2"] = allobs.name_n.map(fold)
    m = ent_keys.merge(allobs, on="performer_key")
    m = m[m.name_norm == m.name_norm2]

    def tags(vals):
        out = set()
        for src, v in vals:
            if not isinstance(v, str):
                continue
            try:
                xs = json.loads(v) if v.startswith("[") else [v]
            except ValueError:
                xs = [v]
            out |= {f"{src}:{str(x).strip().lower()}" for x in xs if str(x).strip()}
        return json.dumps(sorted(out))
    gp = {k: tags(zip(d.source, d.genre_raw)) for k, d in m.groupby(["name_norm", "url_norm"])}
    me = m.merge(eg, on="event_obs_id", suffixes=("", "_ev"))
    ge = {k: tags(zip(d.source_ev, d.genre_raw_ev)) for k, d in me.groupby(["name_norm", "url_norm"])}
    A["genres_performer"] = [gp.get((n, u), "[]") for n, u in zip(A.name_norm, A.url_norm)]
    A["genres_event"] = [ge.get((n, u), "[]") for n, u in zip(A.name_norm, A.url_norm)]
    # platform IDs from every observation of the same performer key under the same name (Songkick, Dice, RA,
    # JamBase, DoNYC ids...), so other sites' deduplication can support ours
    ms = m[["name_norm", "url_norm", "base"]].merge(supp, left_on="base", right_on="perf_obs_id")
    pid_more = {k: {f"{a}={b}" for a, b in zip(d.platform, d.platform_id)} for k, d in ms.groupby(
        ["name_norm", "url_norm"])}
    sup["platform_ids"] = [json.dumps(sorted(set(json.loads(v)) | pid_more.get((n, u), set())))
                           for n, u, v in zip(sup.name_norm, sup.url_norm, sup.platform_ids)]
    E = A.merge(sup, on=["name_norm", "url_norm"], how="left")
    E["confirmed"] = E.performer_id.isin(confirmed_ids)
    E = E[["performer_id", "entity_key", "name_norm", "names_seen", "url_norm", "link_type", "independent_sightings",
           "confidence_level", "confirmed", "n_events", "n_families", "families", "n_runs", "name_on_page",
           "fetch_status", "names_on_link", "links_same_type_for_name", "platform_ids", "genres_performer", "genres_event",
           "first_seen", "last_seen"]]
    E.to_parquet(LEDGER / "entities.parquet", index=False)
    print("entities", len(E), "confirmed", int(E.confirmed.sum()))
    print(E.confidence_level.value_counts().to_string())


if __name__ == "__main__":
    build()
