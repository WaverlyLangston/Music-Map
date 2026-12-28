"""LS1-LS3: is each collected listing still there? Runs right after collection, before matching.

    python -m musicmap.eventdisplay.targets obs                       # every listing's page and ticket link
    scripts/run_eventdisplay.sh "linkcheck@0/12 … linkcheck@11/12" --wait
    python -m musicmap.eventdisplay.linkstate                         # -> data/events/link_state.parquet

LS1  live       the page was read and shows something
     dead       the page is gone: 404 / 410, or a page that says so (LK3)
     unchecked  anything else: refused, server error, timeout, never opened, a PDF or social page. Unknown, not dead.
     A host whose pages mostly read as gone (10+ read, over half gone) is answering our checker, not telling us about its
     shows: its dead pages count as unchecked.
LS2  A listing is dead when its own page is dead. A dead ticket link alone only removes that link. A venue's own calendar
     (source venue_site) was read minutes earlier, so its listing never dies from a dead event link.
LS3  Matching leaves dead listings out (eventdedupe/prep.py), so support counts only live and unchecked ones; they are
     listed in data/eventdedupe/dead_listings.csv.
"""
from __future__ import annotations

import pandas as pd

from musicmap.eventdedupe.norm import canon_url, unwrap
from musicmap.eventdisplay import linkinfo as LI
from musicmap.eventdisplay.common import ROOT

EV = ROOT / "data/events/observations/events"
OUTP = ROOT / "data/events/link_state.parquet"


def key(u) -> str | None:
    return canon_url(LI.rewrite_link(unwrap(u.strip()))) if isinstance(u, str) and u.lower().startswith("http") else None


def page_states(checks: pd.DataFrame) -> dict[str, str]:
    """canon url -> live | dead | unchecked."""
    st = {}
    for r in checks.to_dict("records"):
        o = r.get("outcome")
        if o == "dead" or (o in ("live", "redirected") and LI.soft_dead(r)):
            # checks stored before LS1 called every 4xx/5xx dead
            s = "dead" if o != "dead" or pd.isna(r.get("status")) or int(r["status"]) in (200, 404, 410) else "unchecked"
        else:
            s = "live" if o in ("live", "redirected") else "unchecked"
        st[r["canon"]] = (s, LI.host_of(r.get("url") or r["canon"]))
    D = pd.DataFrame([(k, *v) for k, v in st.items()], columns=["canon", "state", "host"])
    g = D[D.state != "unchecked"].groupby("host").state.agg(n="size", dead=lambda x: (x == "dead").mean())
    odd = set(g.index[(g.n >= 10) & (g.dead > 0.5)])
    if odd:
        print("hosts whose pages mostly read as gone, counted as unchecked:", sorted(odd))
    D.loc[D.host.isin(odd) & (D.state == "dead"), "state"] = "unchecked"
    return dict(zip(D.canon, D.state))


def listing_state(source: str, page: str, ticket: str | None) -> str:
    if page == "dead":
        return "live" if source == "venue_site" else "dead"
    if page == "live" or source == "venue_site":
        return "live"
    return "live" if ticket == "live" else "unchecked"


def build() -> pd.DataFrame:
    st = page_states(LI.load_checks())
    E = pd.concat([pd.read_parquet(f, columns=["event_obs_id", "source", "source_url", "ticket_url", "date", "title"])
                   for f in sorted(EV.glob("*.parquet"))], ignore_index=True)
    E["page_state"] = [st.get(key(u), "unchecked") for u in E.source_url]
    E["ticket_state"] = [st.get(key(u), "unchecked") if isinstance(u, str) and u else None for u in E.ticket_url]
    E["state"] = [listing_state(s, p, t) for s, p, t in zip(E.source, E.page_state, E.ticket_state)]
    E.to_parquet(OUTP, index=False, compression="zstd")
    print(pd.crosstab(E.source, E.state, margins=True).to_string())
    return E


def dead_listings() -> set[str]:
    """Ids of dead listings, for the matching step (empty until the check has run)."""
    if not OUTP.exists() or not LI.enabled():
        return set()
    d = pd.read_parquet(OUTP, columns=["event_obs_id", "state"])
    return set(d.event_obs_id[d.state == "dead"])


if __name__ == "__main__":
    build()
