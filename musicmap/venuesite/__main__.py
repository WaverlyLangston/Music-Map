"""Venue-site process entry point. Steps (joined by '+' in an Actions job, or run one by one locally):

  registry                      rebuild data/venuesites/registry.parquet from seeds, discovery and curated rows
  rank                          rebuild data/venuesites/priority.parquet
  discover top:<n> | <ids...>   fetch-based discovery for ranked venues (Actions)
  collect <ids|top:n|all>       run the collectors in config/venuesites/<venue_id>.yaml (Actions)
  reparse <ids|all>             rerun parsers on cached raw pages (no fetching)
  side <ids|all>                run side collectors (sidework/*/configs, not vetted) into data/venuesites/side/ (Actions)
  emit                          write accepted venues' observations as event observations (source venue_site)
  snap name|url|rx|rx           page-structure snapshot to data/venuesites/snaps/ (Actions)
  status                        rebuild data/venuesites/venue_status.parquet
"""
from __future__ import annotations

import sys

import pandas as pd

from .settings import CONFIG, DATA


def _ids(args: list[str]) -> list[str]:
    out = []
    for a in args:
        if a.startswith("top:"):
            P = pd.read_parquet(DATA / "priority.parquet")
            P = P[P.venue_key.str.startswith("v_") & (P.priority > 0)]
            out += P.venue_key.head(int(a[4:])).tolist()
        elif a.startswith("ranks:"):            # ranks:41-400 (by priority order) for discovery beyond the top
            lo, hi = (int(x) for x in a[6:].split("-"))
            P = pd.read_parquet(DATA / "priority.parquet")
            P = P[P.venue_key.str.startswith("v_") & (P.priority > 0)]
            out += P.venue_key.iloc[lo - 1:hi].tolist()
        elif a.startswith("keys:"):              # keys:v_a,v_b (explicit list inside one job)
            out += [k for k in a[5:].split(";") if k]
        elif a == "all":
            out += sorted(p.stem for p in CONFIG.glob("v_*.yaml"))
        else:
            out.append(a)
    return list(dict.fromkeys(out))


def _names() -> dict:
    P = pd.read_parquet(DATA / "priority.parquet")
    return dict(zip(P.venue_key, P.venue_name))


def main(argv: list[str]) -> None:
    steps = " ".join(argv).split("+")
    for st in steps:
        parts = st.split()
        if not parts:
            continue
        cmd, args = parts[0], parts[1:]
        print(f"== venuesite {cmd} {' '.join(args)}", flush=True)
        if cmd == "registry":
            from .registry import build
            build()
        elif cmd == "rank":
            from .rank import rank
            rank()
        elif cmd == "discover":
            from .discover import discover
            discover(_ids(args), _names())
        elif cmd in ("collect", "reparse"):
            from .collect import run
            run(_ids(args), offline=(cmd == "reparse"))
        elif cmd == "side":                     # side collectors (not vetted) -> data/venuesites/side/, never emitted
            from . import collect as C
            C.use_side()
            C.run(sorted(C.side_configs()) if args == ["all"] else args)
        elif cmd == "emit":
            from .emit import emit
            emit()
        elif cmd == "snap":                     # snap name|url|regex|regex  (no spaces inside a spec)
            from .snap import snap
            for a in args:
                snap(a)
        elif cmd == "status":
            from .collect import status_table
            status_table()
        else:
            raise SystemExit(f"unknown step {cmd}")


if __name__ == "__main__":
    main(sys.argv[1:])
