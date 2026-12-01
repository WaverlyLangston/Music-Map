"""Manual vetting: stratified samples -> shared sheet -> labels back -> gold standard + metrics.

Kinds: venue_match (pairs), event_link (event record -> venue), event_fields (times/cover),
artist_link (artist -> MusicBrainz). Each row lands in a confidence band; we sample ~50 per
round spread across bands so you see good, borderline and bad cases.

Split: every item gets a fixed `split` (tune 70% / holdout 30%) from a hash of its key.
Thresholds are tuned only on `tune`; reported metrics use `holdout` only.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime

import pandas as pd

from . import config

VET = config.DATA / "vetting"
GOLD = VET / "gold.parquet"
LABELS = ("correct", "wrong", "unsure")


def split_of(key: str) -> str:
    return "holdout" if int(hashlib.sha1(key.encode()).hexdigest(), 16) % 10 < 3 else "tune"


def _band(c: float) -> str:
    return "high (>=0.95)" if c >= .95 else "mid (0.80-0.95)" if c >= .80 else "borderline (0.50-0.80)" if c >= .5 else "low (<0.50)"


def _sample(df: pd.DataFrame, n: int, quotas: dict, seed: int) -> pd.DataFrame:
    out = []
    for band, q in quotas.items():
        g = df[df["band"] == band]
        out.append(g.sample(min(q, len(g)), random_state=seed))
    S = pd.concat(out) if out else df.iloc[0:0]
    if len(S) < n:  # top up from whatever bands have spare rows
        rest = df.drop(S.index)
        S = pd.concat([S, rest.sample(min(n - len(S), len(rest)), random_state=seed)])
    return S


def _already(kind: str) -> set:
    if not GOLD.exists():
        return set()
    G = pd.read_parquet(GOLD)
    return set(G.loc[G["kind"] == kind, "key"])


def _maplink(name, addr):
    from urllib.parse import quote_plus
    return "https://www.google.com/maps/search/?api=1&query=" + quote_plus(f"{name or ''} {addr or ''}".strip())


def _s(v):
    return "" if v is None or (isinstance(v, float) and v != v) else str(v)


def venue_match_rows(n=50, seed=1) -> pd.DataFrame:
    """Bands describe the DECISION: strong accepts, weaker accepts, disagreements (Splink yes / rules no,
    or Splink borderline), and plausible misses (similar names, rejected)."""
    P = pd.read_parquet(config.DATA / "match_pairs.parquet")
    R = pd.read_parquet(config.DATA / "match_records.parquet").set_index("unique_id")
    P = P[(P["confidence"] > 0) | (P["name_sim"].fillna(0) >= 60)].copy()
    def band(r):
        if r.accept:
            return "A accepted, strong (>=0.95)" if r.confidence >= .95 else "B accepted, weaker (0.80-0.95)"
        if r.match_probability >= .5:
            return "C rejected, models disagree"
        return "D rejected, similar names"
    P["band"] = [band(r) for r in P.itertuples()]
    P["key"] = P["uid_l"] + " || " + P["uid_r"]
    P = P[~P["key"].isin(_already("venue_match"))]
    S = _sample(P, n, {"A accepted, strong (>=0.95)": 12, "B accepted, weaker (0.80-0.95)": 13,
                       "C rejected, models disagree": 13, "D rejected, similar names": 12}, seed)
    rows = []
    for r in S.itertuples():
        a, b = R.loc[r.uid_l], R.loc[r.uid_r]
        rows.append({"kind": "venue_match", "key": r.key, "band": r.band, "split": split_of(r.key),
                     "proposed": "same place" if r.accept else "different places",
                     "confidence": round(r.confidence if r.accept else 1 - min(r.match_probability, .99), 2),
                     "method": r.method or "none",
                     "A_source": a["source"], "A_name": _s(a["name"]), "A_address": _s(a["address"]), "A_phone": _s(a["phone"]),
                     "A_link": _s(a["source_url"]) or _maplink(a["name"], a["address"]),
                     "B_source": b["source"], "B_name": _s(b["name"]), "B_address": _s(b["address"]), "B_phone": _s(b["phone"]),
                     "B_link": _s(b["source_url"]) or _maplink(b["name"], b["address"]),
                     "detail": f"name_sim={r.name_sim:.0f} dist_m={r.dist_m} same_building={r.same_bin} splink_p={r.match_probability:.2f}"})
    return pd.DataFrame(rows)


def event_rows(n=50, seed=2) -> pd.DataFrame:
    """One row per (resolved event): venue link + extracted fields, vs the raw source record."""
    E = pd.read_parquet(config.DATA / "events.parquet")
    SR = pd.read_parquet(config.DATA / "event_source_records.parquet")
    V = pd.read_parquet(config.DATA / "venues.parquet").set_index("venue_id")
    M = pd.read_parquet(config.DATA / "event_meta.parquet")
    E = E.merge(M, on="event_id")
    # confidence proxy: independent sources agreeing (tier-1 venue site counts as strong)
    E["conf"] = E["n_sources"].clip(upper=3).map({1: .6, 2: .85, 3: .97})
    E.loc[E["sources"].map(lambda x: "venue_site" in list(x)) & (E["n_sources"] == 1), "conf"] = .82
    E.loc[~E["time_known"], "conf"] -= .2
    E["band"] = E["conf"].map(_band)
    E["key"] = E["event_id"]
    E = E[~E["key"].isin(_already("event"))]
    S = _sample(E, n, {"high (>=0.95)": 15, "mid (0.80-0.95)": 15, "borderline (0.50-0.80)": 15, "low (<0.50)": 5}, seed)
    rows = []
    for e in S.itertuples():
        recs = SR[SR["event_id"] == e.event_id]
        raw = " ;; ".join(f"[{r.source}] {json.loads(r.payload).get('title')} @ {json.loads(r.payload).get('starts_at') or json.loads(r.payload).get('start_day_only')}"
                          + (f" ${json.loads(r.payload).get('price_min')}" if json.loads(r.payload).get('price_min') not in (None, 'nan', 'None') else "") for r in recs.itertuples())[:600]
        st = pd.Timestamp(e.starts_at).tz_convert(config.TZ) if pd.notna(e.starts_at) else None
        rows.append({"kind": "event", "key": e.key, "band": e.band, "split": split_of(e.key),
                     "venue": V.loc[e.venue_id, "name"], "title": e.title,
                     "proposed_start": st.strftime("%a %b %d %I:%M %p") if st is not None else f"{e.event_day} (time TBA)",
                     "proposed_doors": pd.Timestamp(e.doors_at).tz_convert(config.TZ).strftime("%I:%M %p") if pd.notna(e.doors_at) else "",
                     "proposed_cover": ("free" if e.is_free else f"${e.price_min:g}" + (f"-{e.price_max:g}" if pd.notna(e.price_max) and e.price_max != e.price_min else "")) if pd.notna(e.price_min) or e.is_free else "",
                     "status": e.status, "sources": ", ".join(e.sources), "source_link": e.source_url, "raw_records": raw,
                     "confidence": round(e.conf, 2),
                     "label_venue": "", "label_start": "", "label_cover": ""})
    return pd.DataFrame(rows)


def artist_rows(n=50, seed=3) -> pd.DataFrame:
    A = pd.read_parquet(config.DATA / "artists.parquet")
    A = A[A["mb_checked"] == True].copy()
    A["conf"] = A["mb_score"].fillna(0) / 100
    A["band"] = A["conf"].map(_band)
    A["key"] = A["artist_id"]
    A = A[~A["key"].isin(_already("artist_link"))]
    S = _sample(A, n, {"high (>=0.95)": 30, "low (<0.50)": 20}, seed)
    return pd.DataFrame([{"kind": "artist_link", "key": a.key, "band": a.band, "split": split_of(a.key),
                          "artist_as_billed": a.name, "proposed_mbid": a.mbid or "(none - not linked)",
                          "musicbrainz_link": f"https://musicbrainz.org/artist/{a.mbid}" if a.mbid else
                          f"https://musicbrainz.org/search?query={a.name.replace(' ', '+')}&type=artist",
                          "proposed_website": a.website or "", "confidence": round(a.conf, 2)} for a in S.itertuples()])


def run() -> dict:
    VET.mkdir(parents=True, exist_ok=True)
    rnd = 1 + len(list(VET.glob("round*_venue_match.csv")))
    prev = rnd - 1
    if prev >= 1 and not (VET / f"round{prev}_labeled").exists():
        return {"skipped": f"round {prev} not labeled yet (create data/vetting/round{prev}_labeled after ingesting)"}
    out = {"round": rnd}
    for kind, fn in (("venue_match", venue_match_rows), ("event", event_rows), ("artist_link", artist_rows)):
        try:
            df = fn()
        except FileNotFoundError as e:
            out[kind] = f"skipped ({e.filename})"; continue
        df["label"] = ""
        df["notes"] = ""
        df.to_csv(VET / f"round{rnd}_{kind}.csv", index=False)
        out[kind] = {"rows": len(df), "bands": df["band"].value_counts().to_dict()}
    return out


def ingest(path, kind: str) -> dict:
    """Append labeled rows (label in correct/wrong/unsure) to the gold standard."""
    L = pd.read_csv(path) if str(path).endswith(".csv") else pd.read_parquet(path)
    L = L[L["label"].astype(str).str.lower().isin(LABELS)].copy()
    L["label"] = L["label"].str.lower()
    L["kind"] = kind
    L["labeled_at"] = datetime.now(config.TZ).isoformat()
    G = pd.read_parquet(GOLD) if GOLD.exists() else pd.DataFrame()
    G = pd.concat([G, L.astype(str)]).drop_duplicates(["kind", "key"], keep="last")
    G.to_parquet(GOLD, index=False)
    return {"added": len(L), "gold_total": len(G)}


def precision_by_band(kind: str, split: str = "holdout") -> pd.DataFrame:
    G = pd.read_parquet(GOLD)
    G = G[(G["kind"] == kind) & (G["split"] == split) & (G["label"] != "unsure")]
    return G.groupby("band")["label"].agg(n="size", precision=lambda s: (s == "correct").mean()).reset_index()
