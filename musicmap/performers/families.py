"""Measure which sources copy or syndicate each other (December data) -> docs/performers/1-identify/source-families.md.

  python -m musicmap.performers.families

Per source pair: events in common (same dedupe event), identical description hashes, identical ticket URLs,
identical performer-name lists on common events, identical performer links. High identical-text or identical-link
rates mean one family.
"""
from __future__ import annotations

import itertools

import pandas as pd

from .common import DEDUPE, DOCS, FAMILY, WORK, con


def build():
    c = con()
    eo = c.execute("select event_obs_id, source, description_hash, ticket_url from eo").df()
    lk = pd.read_parquet(DEDUPE / "links.parquet")[["event_obs_id", "event_id"]]
    eo = eo.merge(lk, on="event_obs_id", how="left")
    po = c.execute("select event_obs_id, source, lower(name_raw) n from po").df()
    names = po.groupby("event_obs_id").n.apply(lambda s: "|".join(sorted(s))).rename("names")
    eo = eo.join(names, on="event_obs_id")
    L = pd.read_parquet(WORK / "obs_links.parquet")
    L = L[L.role == "anchor"]
    srcs = sorted(eo.source.unique())
    rows = []
    for a, b in itertools.combinations(srcs, 2):
        A, B = eo[eo.source == a], eo[eo.source == b]
        ev = set(A.event_id.dropna()) & set(B.event_id.dropna())
        if not ev:
            continue
        Ac, Bc = A[A.event_id.isin(ev)], B[B.event_id.isin(ev)]
        m = Ac.merge(Bc, on="event_id", suffixes=("_a", "_b"))
        same_desc = (m.description_hash_a.notna() & (m.description_hash_a == m.description_hash_b)).mean()
        same_tix = (m.ticket_url_a.notna() & (m.ticket_url_a == m.ticket_url_b)).mean()
        same_names = (m.names_a.notna() & (m.names_a == m.names_b)).mean()
        la = set(zip(L[L.source == a].name_raw.str.lower(), L[L.source == a].url_norm))
        lb = set(zip(L[L.source == b].name_raw.str.lower(), L[L.source == b].url_norm))
        rows.append(dict(a=a, b=b, common_events=len(ev), share_of_smaller=len(ev) / min(A.event_id.nunique(),
                                                                                        B.event_id.nunique()),
                         same_desc=round(same_desc, 3), same_ticket=round(same_tix, 3),
                         same_names=round(same_names, 3), shared_anchor_links=len(la & lb)))
    df = pd.DataFrame(rows).sort_values("common_events", ascending=False)
    df.to_csv(WORK / "source_overlap.csv", index=False)
    (DOCS / "1-identify").mkdir(parents=True, exist_ok=True)
    fam = pd.Series(FAMILY).rename_axis("source").rename("family").reset_index()
    with open(DOCS / "1-identify" / "source-families.md", "w") as f:
        f.write("# Source families (performer stage)\n\nTwo sources are **independent** for performer link evidence "
                "only if they are in different families. Families group sources that copy or syndicate each other, "
                "measured on the December 2026 data (`python -m musicmap.performers.families`).\n\n"
                "## Measured overlap (source pairs with common events)\n\n"
                "`same_desc` / `same_ticket` / `same_names`: share of common events where both sources carry the "
                "identical description hash / ticket URL / performer-name list. `shared_anchor_links`: identical "
                "(name, identity link) pairs.\n\n")
        f.write(df.head(30).to_markdown(index=False))
        f.write("\n\n## Families used\n\n")
        f.write(fam.to_markdown(index=False))
        f.write("\n\nFetched pages count as their platform's family (a Dice artist page is family `dice`). "
                "Pages fetched from the performer's own anchors (website, Bandcamp, SoundCloud, Spotify) are never "
                "counted as sources; they supply **reciprocity** and the **name on page**.\n")
    print(df.head(20).to_string())


if __name__ == "__main__":
    build()
