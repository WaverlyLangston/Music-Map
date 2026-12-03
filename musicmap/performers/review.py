"""Claude's in-session review of every proposed performer and every performer-event link.

  python -m musicmap.performers.review export <batch> [--size 60]   # text packets for proposals not yet reviewed
  python -m musicmap.performers.review events <batch>               # event-link packets for admitted performers

Judgements are written by hand (by Claude, in session) to data/performers/review/performer_labels.csv
(performer_key, verdict correct|wrong|unsure, display_name, act_type, act_basis, note, batch) and
data/performers/review/event_labels.csv (performer_key, event_id, verdict, note, batch).
"""
from __future__ import annotations

import json
import sys

import duckdb
import pandas as pd

from .common import DISPLAY, OUT, WORK

REV = OUT / "review"


def labels() -> pd.DataFrame:
    p = REV / "performer_labels.csv"
    return pd.read_csv(p) if p.exists() else pd.DataFrame(columns=["performer_key", "verdict"])


def fmt_check(c: dict) -> str:
    rp = "; ".join(f"{p['kind']}:{p['link']}({p['status']},{p['name_on_page'] or '-'})"
                   for p in c["reciprocal_partners"]) or "-"
    mb = ", ".join(f"{a.get('name')}[{(a.get('disambiguation') or '')[:30]}]" for a in c["mb_artists"]) or "-"
    vh = c.get("venue_hits")
    th = c.get("tour_venue_hits")
    return (f"    {c['link_type']:<10} {c['url_norm']}  src={'+'.join(c['sources'])} fam={c['n_families']} "
            f"fetch={c['fetch_status']}{' PARKED' if c['parked'] else ''} name={c['name_match'] or 'NO'}"
            f"('{c['name_on_page'] or c['page_main_name'] or ''}' via {c['name_field'] or '-'}) "
            f"recip=[{rp}] mb={mb} home={c['home_base'] or '-'} nyc={c['nyc_words']} venue={vh} tour={th}"
            f"{' SHARED:' + ','.join(c['shared_with_names']) if c['shared_with_names'] else ''} "
            f"final={c['final_url'] or '-'}")


def export(batch: str, size: int = 60):
    P = pd.read_parquet(WORK / "proposals.parquet")
    done = set(labels().performer_key)
    P = P[~P.performer_key.isin(done)].head(size)
    eb = pd.read_parquet(WORK / "event_basis.parquet")
    ed = duckdb.connect().execute(f"select event_id, name, date, venue_name, performers from "
                                  f"'{DISPLAY}/event_display.parquet' where displayable").df().set_index("event_id")
    lines = []
    for r in P.itertuples():
        checks = json.loads(r.checks_json)
        lines.append(f"## {r.performer_key}  names={list(r.names)}  mb_collision={r.mb_collision} "
                     f"short={r.short_or_common} mb_ids={list(r.mb_ids)}")
        for c in checks:
            lines.append(fmt_check(c))
        evs = eb[eb.performer_key == r.performer_key].drop_duplicates(["event_id", "basis"])
        for e in evs.itertuples():
            d = ed.loc[e.event_id] if e.event_id in ed.index else None
            if d is not None:
                lines.append(f"    EV {e.event_id} {d['date']} [{e.basis}/{e.source}] {d['name']} @ {d['venue_name']}"
                             f" | {d['performers']}")
    REV.mkdir(parents=True, exist_ok=True)
    p = WORK / f"review_{batch}.txt"
    p.write_text("\n".join(lines))
    print(f"{len(P)} proposals -> {p}")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "export":
        export(sys.argv[2], int(sys.argv[4]) if len(sys.argv) > 3 else 60)
