"""The core datasets: only the records we are highly confident are unique and correct, with stable ids.

    python -m musicmap.core          # last step of scripts/run_linking.sh (~5 s); reads every stage, writes data/core/

data/core/venues.parquet         open music venues whose name, address and pin are all shown with confidence
                                 (the linking stage's eligible set), with their confirmed rooms/aliases and the
                                 event-site venue ids proven for them
data/core/events.parquet         displayable events (confident date, venue, name, performers; in music scope), with the
                                 venue they are mapped to when the event–venue link is confident
data/core/performers.parquet     confirmed and highly-certain performers whose card is shown, with ledger confidence
data/core/venue_aliases.parquet  confirmed rooms and aliases (ledger counts or Waverly's additions)

Every table carries `vetted` (a person checked it, from data/curated/) and keeps the pipeline's own ids
(venue_id v_…, event_id, performer_id pf_…), so a row here can always be traced back through its stage.
Waverly's curated values are already applied (venues by venuefix, events after the display build, performers here).
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from .curated import apply_performers

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/core"


def _p(rel: str, **kw) -> pd.DataFrame:
    p = ROOT / rel
    return pd.read_parquet(p, **kw) if p.exists() else pd.DataFrame()


def venues(rel: pd.DataFrame, ids: pd.DataFrame, pts: pd.DataFrame) -> pd.DataFrame:
    D = _p("data/display/venue_display.parquet")
    V = _p("data/dedupe/venues.parquet", columns=["venue_id", "music_candidate", "status"])
    D = D.drop(columns=["status"]).merge(V, on="venue_id", how="left")
    ok = (D.music_candidate.fillna(False) & ~D.status.isin(["merged", "closed"]) & ~D.possibly_closed.fillna(False)
          & D.name.notna() & D.address.notna() & ~D.address_withheld.fillna(False) & D.lat.notna())
    C = D[ok].copy()
    if "vetted" not in C:
        C["vetted"] = False
    al = rel.groupby("venue_id").name_raw.agg(lambda s: sorted(set(map(str, s)))) if len(rel) else pd.Series(dtype=object)
    hi = ids[ids.status == "highly_certain"] if len(ids) else ids
    pid = hi.groupby("venue_id").pid.agg(sorted) if len(hi) else pd.Series(dtype=object)
    C["aliases"] = C.venue_id.map(al)
    C["source_venue_ids"] = C.venue_id.map(pid)
    C["mapped_events"] = C.venue_id.map(pts.venue_id.value_counts() if len(pts) else {}).fillna(0).astype(int)
    # GN5: the venue's usual music (broad families), its basis, and whether a person checked it
    g = ROOT / "data/genre/venue_genres.csv"
    if g.exists():
        g = pd.read_csv(g)[["venue_id", "usual_genre", "basis", "vetted"]].rename(
            columns={"basis": "usual_genre_basis", "vetted": "usual_genre_vetted"})
        C = C.merge(g, on="venue_id", how="left")
    cols = ["venue_id", "name", "address", "borough", "lat", "lon", "phone", "website", "name_confidence",
            "address_confidence", "phone_confidence", "website_confidence", "entity_kind", "site_status", "aliases",
            "source_venue_ids", "mapped_events", "usual_genre", "usual_genre_basis", "usual_genre_vetted", "vetted", "flags"]
    return C[[c for c in cols if c in C]].sort_values("venue_id").reset_index(drop=True)


def events(pts: pd.DataFrame) -> pd.DataFrame:
    E = _p("data/eventdisplay/event_display.parquet")
    E = E[E.displayable].copy()
    for c, v in (("vetted", False), ("curated", None)):
        if c not in E:
            E[c] = v
    if len(pts):
        E = E.merge(pts[["event_id", "venue_id", "match_confidence"]], on="event_id", how="left")
    cols = ["event_id", "event_kind", "name", "performers", "date", "start", "doors", "end", "venue_name", "room",
            "venue_id", "match_confidence", "ticket_url", "info_url", "price", "age_policy", "status", "borough",
            "parent_id", "same_night_group", "series_id", "n_sources", "sources", "conf_name", "conf_performers",
            "conf_date", "conf_venue_name", "fit_class", "vetted", "curated"]
    return E[[c for c in cols if c in E]].sort_values(["date", "event_id"]).reset_index(drop=True)


def performers() -> pd.DataFrame:
    P = apply_performers(_p("data/performerdisplay/performer_display.parquet"))
    P = P[P.display_ok].drop(columns=["display_ok", "bio_best", "bio_second"], errors="ignore")
    L = _p("data/performers/ledger/entities.parquet", columns=["performer_id", "confidence_level", "independent_sightings"])
    if len(L):
        L = L.groupby("performer_id").agg(ledger_confidence=("confidence_level", "max"),
                                          independent_sightings=("independent_sightings", "max")).reset_index()
        P = P.merge(L, on="performer_id", how="left")
    return P.sort_values("performer_id").reset_index(drop=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rel = _p("data/linking/ledger/venue_relations.parquet")
    rel = rel[rel.status == "confirmed"] if len(rel) else rel
    ids = _p("data/eventdedupe/venue_id_ledger/venue_ids.parquet")
    pts = _p("data/linking/event_points.parquet", columns=["event_id", "venue_id", "match_confidence"])
    out = {"venues": venues(rel, ids, pts), "events": events(pts), "performers": performers(),
           "venue_aliases": rel.reset_index(drop=True)}
    for k, df in out.items():
        df.to_parquet(OUT / f"{k}.parquet", index=False)
        print(f"core/{k}: {len(df):,}")


if __name__ == "__main__":
    main()
