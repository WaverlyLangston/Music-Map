"""Audit after review: a fresh re-check of admitted performers from the fetched pages (all, if fewer than 100).

  python -m musicmap.performers.audit sample <k> [n]   # packet work/audit_<k>.txt: raw page facts, no verdicts
  python -m musicmap.performers.audit rates <k>        # rates + Wilson 95% from review/audit_<k>.csv

audit_<k>.csv columns: performer_id, identity (correct|wrong|unclear), display_name, anchors_ok, anchors_wrong,
events_ok, events_wrong, note. Unclear counts as wrong.
"""
from __future__ import annotations

import json
import math
import random
import sys

import duckdb
import pandas as pd

from .common import DISPLAY, OUT, WORK

REV = OUT / "review"


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - h) / d, (c + h) / d)


def sample(k: str, n: int = 100, seed: int | None = None):
    P = pd.read_parquet(OUT / "performers.parquet")
    Lk = pd.read_parquet(OUT / "performer_links.parquet")
    E = pd.read_parquet(OUT / "performer_events.parquet")
    pages = pd.read_parquet(OUT / "fetch/pages.parquet")
    pg = {r.url_norm: r for r in pages.itertuples()}
    ed = duckdb.connect().execute(f"select event_id, date, name, venue_name, performers, sources "
                                  f"from '{DISPLAY}/event_display.parquet'").df().set_index("event_id")
    rnd = random.Random(seed if seed is not None else hash(k) & 0xFFFF)
    ids = sorted(P.performer_id)
    rnd.shuffle(ids)
    ids = ids[:n]
    lines = []
    for pid in ids:
        p = P[P.performer_id == pid].iloc[0]
        lines.append(f"## {pid}  shown as '{p.display_name}'  act={p.act_type}")
        for l in Lk[(Lk.performer_id == pid) & (Lk.role == "anchor")].itertuples():
            r = pg.get(l.url_norm)
            if r is None:
                lines.append(f"    {l.link_type} {l.url_norm}  (no page)")
                continue
            names = list(dict.fromkeys(v[:60] for _, v in json.loads(r.names or "[]")))[:4]
            outs = sorted({o["url_norm"] for o in json.loads(r.outbound or "[]")
                           if o["link_type"] in ("instagram", "spotify", "bandcamp", "soundcloud", "youtube",
                                                 "website", "apple_music")})[:6]
            lines.append(f"    {l.link_type} {l.url_norm} [{r.outcome} {r.final_url}] names={names} "
                         f"home={r.home_base if isinstance(r.home_base, str) else '-'} venue_hits={r.venue_hits} "
                         f"links_out={outs}")
        for e in E[E.performer_id == pid].itertuples():
            d = ed.loc[e.event_id]
            lines.append(f"    EV {e.event_id} {d['date']} {d['name']} @ {d['venue_name']} | {d['performers']} "
                         f"| billed by {e.sources} ({e.basis})")
    (WORK / f"audit_{k}.txt").write_text("\n".join(lines))
    print(f"{len(ids)} performers -> work/audit_{k}.txt")


def rates(k: str):
    a = pd.read_csv(REV / f"audit_{k}.csv")
    n = len(a)
    ok = int((a.identity == "correct").sum())
    an_ok, an_n = int(a.anchors_ok.sum()), int(a.anchors_ok.sum() + a.anchors_wrong.sum())
    ev_ok, ev_n = int(a.events_ok.sum()), int(a.events_ok.sum() + a.events_wrong.sum())
    out = []
    for lab, kk, nn, tgt in (("performers", ok, n, 0.995), ("anchor links", an_ok, an_n, 0.995),
                             ("event links", ev_ok, ev_n, 0.99)):
        lo, hi = wilson(kk, nn)
        out.append({"measure": lab, "correct": kk, "n": nn, "rate": round(kk / nn, 4) if nn else None,
                    "wilson_lo": round(lo, 4), "wilson_hi": round(hi, 4), "target": tgt,
                    "met": (kk / nn >= tgt) if nn else False})
    df = pd.DataFrame(out)
    print(df.to_string(index=False))
    return df


if __name__ == "__main__":
    if sys.argv[1] == "sample":
        sample(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 100)
    else:
        rates(sys.argv[2])
