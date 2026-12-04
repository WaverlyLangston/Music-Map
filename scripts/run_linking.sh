#!/usr/bin/env bash
# Event–venue linking (local, no fetching). See docs/playbook/linking/README.md.
set -euo pipefail
cd "$(dirname "$0")/.."
python -m musicmap.venuefix apply   # idempotent: curated venue merges/moves on dedupe + display outputs
python -m musicmap.linking.prep      # keys for events and venues (fixed address normaliser), ~1 min
python -m musicmap.linking.match     # candidates, signals, constraints, decisions, ~2.5 min
python -m musicmap.linking.outputs   # map points, review list, pair decisions, ledger, DuckDB
python -m musicmap.linking.checkmap data/linking/checkmap   # data for the plain check map
