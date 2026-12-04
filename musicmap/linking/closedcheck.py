"""Closed-venue check (end of the linking stage).

Confident (displayable) events with no good match among confirmed venues, whose own sources do match a venue the venue
dataset calls closed (`status = closed`) or possibly closed (display: dead or wrong website), by the same rule a map
point needs (2+ independent signals, unique by the margin, no hard constraint, sources agreeing). These events are not
mapped and not on the unmatched review list: they go to data/linking/closed_venue_review.parquet (one row per event)
and docs/linking/closed_venue_review.md (grouped by venue) for a person to check whether the venue is really closed.

After review, record the outcome in data/venuefix/corrections.csv (action `set_status`, `open` or `closed`). The next
run then matches those events like any other, and they are shown only after passing the rest of the process.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/linking"
DOCS = ROOT / "docs/linking"
CLOSED = ("closed", "possibly_closed")


def run(D: pd.DataFrame, S: pd.DataFrame, t: dict, today: str) -> pd.DataFrame:
    V = pd.read_parquet(OUT / "work/venues.parquet").set_index("venue_id")
    ev = pd.read_parquet(OUT / "work/events.parquet").set_index("event_id")
    eo = pd.read_parquet(OUT / "work/ev_obs.parquet")
    rows = []
    for d in D[(D.decision != "match") & (D.unmatched_reason == "venue_ineligible")].itertuples(index=False):
        g = S[(S.event_id == d.event_id) & (S.score > 0)].sort_values("score", ascending=False)
        if g.empty:
            continue
        best = g.iloc[0]
        if best.ineligible_reason not in CLOSED or best.n_signals < t["min_signals"] or best.constraints \
                or best.event_conflict or best.name_dissent:
            continue
        rival = g.iloc[1].score if len(g) > 1 else 0.0
        if best.score - rival < t["min_margin"]:
            continue
        v = V.loc[best.venue_id]
        o = eo[eo.event_id == d.event_id]
        e = ev.loc[d.event_id]
        why = []
        if v.status == "closed":
            why.append(f"venue status closed ({v.get('status_evidence') if 'status_evidence' in v else 'dedupe'})")
        if v.possibly_closed is True:
            why.append("possibly closed: website check failed or names another business")
        rows.append(dict(event_id=d.event_id, event_name=e["name"], date=e.date, start=e.start,
                         venue_id=best.venue_id, venue_name=v.d_name if isinstance(v.d_name, str) else v.v_name,
                         venue_address=v.d_address if isinstance(v.d_address, str) else v.v_address,
                         closed_reason=best.ineligible_reason, closed_evidence="; ".join(why),
                         n_signals=int(best.n_signals), signals=best.strong, score=float(best.score),
                         margin=round(float(best.score - rival), 2), event_sources=",".join(sorted(set(o.source))),
                         event_venue_names=json.dumps(sorted(set(o.name_raw.dropna())))[:300], flagged_on=today))
    C = pd.DataFrame(rows, columns=["event_id", "event_name", "date", "start", "venue_id", "venue_name", "venue_address",
                                    "closed_reason", "closed_evidence", "n_signals", "signals", "score", "margin",
                                    "event_sources", "event_venue_names", "flagged_on"])
    C.to_parquet(OUT / "closed_venue_review.parquet", index=False)
    lines = [f"# Upcoming events at venues marked closed — venue review ({today})", "",
             f"{len(C)} confident events match a venue the venue dataset calls closed or possibly closed. They are not "
             "on the map. Check each venue; record the outcome in `data/venuefix/corrections.csv` (`set_status`). "
             "Events then go through the normal process on the next run.", "",
             "| venue | address | why marked closed | events | sources | dates |", "|---|---|---|---|---|---|"]
    for (vid, vn, va, ce), g in C.groupby(["venue_id", "venue_name", "venue_address", "closed_evidence"], dropna=False):
        lines.append(f"| {vn} (`{vid}`) | {va} | {ce} | {len(g)} | {', '.join(sorted(set(','.join(g.event_sources).split(','))))} "
                     f"| {g.date.min()} – {g.date.max()} |")
    (DOCS / "closed_venue_review.md").write_text("\n".join(lines) + "\n")
    return C
