"""Apply ticket-page venue corrections to the current event-dedupe outputs without re-clustering.

    python -m musicmap.eventdedupe.venuefix        # idempotent

The clusters were right (one show = one event: same performer, date and time in DoNYC, NYC Jazz Record and Songkick);
only the venue value was wrong where DoNYC files every SmallsLIVE room under "Smalls Jazz Club". For each event with a
corrected observation this moves that observation from the umbrella venue name to the room named on its ticket page,
drops the umbrella's venue keys carried only by that observation, re-picks the best venue name (ticket page first) and
updates events.parquet (venue_name, venue_keys). A full rebuild (scripts/eventdedupe_all.sh) applies the same
correction in prep. Log: data/eventdedupe/venue_corrections.parquet.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from ..events.corrections import ticket_venue_table
from . import norm as N

ROOT = Path(__file__).resolve().parents[2]
ED = ROOT / "data/eventdedupe"


def _l(x):
    return list(x) if isinstance(x, (list, np.ndarray)) else []


def run():
    tv = ticket_venue_table()
    tv = tv[tv.venue_on_page.notna()]
    room_of = dict(zip(tv.event_obs_id, tv.venue_on_page))
    url_of = dict(zip(tv.event_obs_id, tv.ticket_url))
    VV = pd.read_parquet(ED / "event_values_venue.parquet")
    E = pd.read_parquet(ED / "events.parquet")
    log = []
    eids = VV[(VV.field == "venue_name") & VV.obs_ids.map(lambda x: any(o in room_of for o in _l(x)))].event_id.unique()
    for eid in eids:
        g = VV[(VV.event_id == eid) & (VV.field == "venue_name")]
        hit = [(i, o) for i, r in g.iterrows() for o in _l(r.obs_ids) if o in room_of
               and N.norm_venue(room_of[o])[0] != N.norm_venue(r.value)[0]]
        if not hit:
            continue
        for i, o in hit:
            room = room_of[o]
            old = VV.at[i, "value"]
            src = VV.at[i, "sources"]
            # remove o from the umbrella value
            rest = [x for x in _l(VV.at[i, "obs_ids"]) if x != o]
            VV.at[i, "obs_ids"] = rest
            # add to the room value (create it if missing)
            rn = N.norm_venue(room)[0]
            same = VV[(VV.event_id == eid) & (VV.field == "venue_name") & (VV.value_norm == rn)]
            if len(same):
                j = same.index[0]
                VV.at[j, "obs_ids"] = sorted(set(_l(VV.at[j, "obs_ids"])) | {o})
                VV.at[j, "sources"] = sorted(set(_l(VV.at[j, "sources"])) | {"ticketpage:smallslive"})
            else:
                VV = pd.concat([VV, pd.DataFrame([dict(event_id=eid, field="venue_name", value=room, value_norm=rn,
                                                       sources=["ticketpage:smallslive"], obs_ids=[o], n_sources=1,
                                                       is_best=False)], index=[VV.index.max() + 1])])
            # umbrella venue keys carried only by o go; keys others also carry stay
            for k in VV[(VV.event_id == eid) & (VV.field == "venue_key")].index:
                ob = _l(VV.at[k, "obs_ids"])
                if o in ob:
                    VV.at[k, "obs_ids"] = [x for x in ob if x != o]
            log.append(dict(event_id=eid, event_obs_id=o, listed_venue=old, venue_on_page=room,
                            ticket_url=url_of.get(o), source=",".join(_l(src))))
        # drop emptied rows, recount, re-pick best: ticket-page room first, then most observations
        gi = (VV.event_id == eid)
        VV = VV[~(gi & VV.obs_ids.map(lambda x: len(_l(x)) == 0))]
        gi = (VV.event_id == eid) & (VV.field == "venue_name")
        VV.loc[gi, "n_sources"] = VV.loc[gi, "sources"].map(lambda x: len(_l(x)))
        sub = VV[gi].assign(_t=VV[gi].sources.map(lambda s: "ticketpage:smallslive" in _l(s)),
                            _n=VV[gi].obs_ids.map(lambda x: len(_l(x))))
        best = sub.sort_values(["_t", "_n"], ascending=False).index[0]
        VV.loc[gi, "is_best"] = False
        VV.loc[best, "is_best"] = True
        ei = E.event_id == eid
        E.loc[ei, "venue_name"] = VV.at[best, "value"]
        keys = sorted({v for v in VV[(VV.event_id == eid) & (VV.field == "venue_key")].value})
        E.loc[ei, "venue_keys"] = json.dumps(keys)
    VV = VV.reset_index(drop=True)
    for c in ("sources", "obs_ids"):
        VV[c] = VV[c].map(_l)
    VV.to_parquet(ED / "event_values_venue.parquet", index=False)
    E.to_parquet(ED / "events.parquet", index=False)
    L = pd.DataFrame(log)
    old = ED / "venue_corrections.parquet"
    if old.exists() and len(L) == 0:
        print("nothing new to correct (already applied)")
        return
    L.to_parquet(old, index=False)
    print(f"corrected {L.event_obs_id.nunique() if len(L) else 0} observations on {L.event_id.nunique() if len(L) else 0} events")
    if len(L):
        print(L.venue_on_page.value_counts().to_string())


if __name__ == "__main__":
    run()
