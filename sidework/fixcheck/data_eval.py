"""Fixes F4 and F5 checked over all stored events (no pages needed).

  python -m sidework.fixcheck.data_eval --out <dir>

F4a  An Eventbrite API record's own event address counted as a live, same-event ticket link (score 1.0) unless the link
     check found it dead or another event. Counts the events that would gain a ticket link, and what the link check says
     about Eventbrite addresses it did open (the base rate for a wrong link).
F4b  A structured performer equal to the venue's name dropped: how many performer records are the venue, by source.
F5   Each night of a run as its own event: runs with one title over several nights, and whether every night is its own
     event with its own start. Also titles cut short ("..., #", "Day #").
"""
from __future__ import annotations

import argparse
import glob
import json
from pathlib import Path

import pandas as pd

from musicmap.eventdedupe.norm import canon_url
from sidework.fixcheck import fixes as F

ROOT = Path(__file__).resolve().parents[2]
OBS = ROOT / "data/events/observations"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    out = Path(ap.parse_args().out)
    out.mkdir(parents=True, exist_ok=True)
    ed = pd.read_parquet(ROOT / "data/eventdisplay/event_display.parquet")
    L = pd.read_parquet(ROOT / "data/eventdedupe/links.parquet")
    lc = pd.read_parquet(ROOT / "data/eventdisplay/link_checks.parquet").drop_duplicates("canon").set_index("canon")
    eb = pd.read_parquet(OBS / "events/eventbrite_api.parquet", columns=["event_obs_id", "source_url", "ticket_url", "status_raw"])
    eb = eb.merge(L[["event_obs_id", "event_id"]], on="event_obs_id")
    E = ed.set_index("event_id")
    res = {}
    # ---- F4a
    rows = []
    for r in eb.itertuples():
        if r.event_id not in E.index:
            continue
        e = E.loc[r.event_id]
        u = r.source_url if isinstance(r.source_url, str) else r.ticket_url
        k = canon_url(u) if isinstance(u, str) else None
        chk = lc.loc[k, "outcome"] if k in lc.index else "unchecked"
        now = e["ticket_url"] if isinstance(e["ticket_url"], str) else ""
        if now:
            change = "same link already shown" if canon_url(now) == k else "another ticket link already shown"
        elif chk == "dead":
            change = "stays empty (link check: dead)"
        else:
            change = "gains the Eventbrite link"
        rows.append(dict(event_id=r.event_id, name=e["name"], date=e["date"], venue=e["venue_name"], on_map=bool(e["displayable"]),
                         eventbrite_url=u, link_check=chk, ticket_now=now, change=change))
    A = pd.DataFrame(rows).drop_duplicates("event_id")
    A.to_csv(out / "f4a_eventbrite_links.csv", index=False)
    ebc = lc[lc.host.fillna("").str.contains("eventbrite")]
    res["f4a"] = {"events_with_eventbrite_api": len(A), "change": A.change.value_counts().to_dict(),
                  "change_on_map": A[A.on_map].change.value_counts().to_dict(),
                  "gains_by_link_check": A[A.change == "gains the Eventbrite link"].link_check.value_counts().to_dict(),
                  "eventbrite_links_opened_by_link_check": ebc.outcome.value_counts().to_dict()}
    # ---- F4b
    P = pd.concat([pd.read_parquet(f, columns=["event_obs_id", "source", "name_raw"]) for f in glob.glob(str(OBS / "performers/*.parquet"))
                   if "__img" not in f]).merge(L[["event_obs_id", "event_id"]], on="event_obs_id")
    P = P.merge(ed[["event_id", "venue_name", "performers", "displayable"]], on="event_id")
    P["loose"] = [F.same_name(str(n), str(v)) for n, v in zip(P.name_raw, P.venue_name)]
    P["is_venue"] = [F.is_venue(str(n), str(v)) for n, v in zip(P.name_raw, P.venue_name)]
    res["f4b_loose_match_would_also_drop"] = P[P.loose & ~P.is_venue].name_raw.value_counts().head(8).to_dict()
    V = P[P.is_venue]
    V["on_map_as_performer"] = [any(F.same_name(x, str(v)) for x in str(p or "").split(" · ")) for p, v in zip(V.performers, V.venue_name)]
    V.to_csv(out / "f4b_venue_as_performer.csv", index=False)
    res["f4b"] = {"performer_records": len(P), "records_that_are_the_venue": len(V),
                  "names": V.name_raw.value_counts().to_dict(),
                  "by_source": V.source.value_counts().to_dict(), "by_venue": V.venue_name.value_counts().head(15).to_dict(),
                  "events_showing_the_venue_as_performer": int(V.drop_duplicates("event_id").on_map_as_performer.sum())}
    # ---- F5
    from musicmap.eventdisplay.title_rules import series_key
    ed["skey"] = ed.name.map(series_key)
    g = ed[ed.date.notna()].groupby(["skey", "venue_name"])
    runs = g.filter(lambda x: x.date.nunique() > 1)
    per = runs.groupby(["skey", "venue_name"]).agg(nights=("date", "nunique"), events=("event_id", "size"),
                                                   starts=("start", lambda s: s.nunique()))
    cut = ed[ed.name.fillna("").str.contains(r"(?:,\s*|\bDay\s*)#\s*$", regex=True)]
    res["f5"] = {"runs_with_one_title_over_several_nights": len(per), "events_in_them": int(per.events.sum()),
                 "runs_where_every_night_is_its_own_event": int((per.events >= per.nights).sum()),
                 "titles_cut_short_at_#": len(cut), "cut_short_by_source": cut.sources.value_counts().head(5).to_dict(),
                 "cut_short_examples": cut.name.head(6).tolist()}
    cut.to_csv(out / "f5_titles_cut_short.csv", index=False)
    (out / "summary.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
