#!/usr/bin/env bash
# Event–venue linking (local, no fetching). See docs/linking/README.md.
set -euo pipefail
cd "$(dirname "$0")/.."
python -m musicmap.venuefix apply   # idempotent: curated venue merges/moves on dedupe + display outputs
python -m musicmap.linking.prep      # keys for events and venues (fixed address normaliser), ~1 min
python -m musicmap.linking.match     # candidates, signals, constraints, decisions, ~2.5 min
python -m musicmap.linking.outputs   # map points, review list, pair decisions, ledger, DuckDB
python -m musicmap.linking.checkmap data/linking/checkmap   # data for the plain check map
python -m musicmap.eventdisplay.filters  # per filter rule: listings tagged, set aside, and shows on the map
python -m musicmap.genre evidence  # genre sightings of this window (rules GN1-GN6)
python -m musicmap.genre assign    # performer, venue and event genres over every window; not shown in the app yet
python -m musicmap.core              # data/core/: the high-confidence venues, events, performers, rooms/aliases
python -m musicmap.sources           # master source list with this run's per-process metrics
python scripts/export_app_data.py   # app/public/data/app/app.json: everything the app shows (docs/app/data-contract.md)
python scripts/compare_map.py       # PB1: live shows this rebuild takes away, with the reason; read before publishing
