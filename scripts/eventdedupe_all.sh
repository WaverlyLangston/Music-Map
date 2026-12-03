#!/usr/bin/env bash
# Rebuild the event dedupe from data/events (read-only). Usage: bash scripts/eventdedupe_all.sh <iteration>
set -euo pipefail
IT=${1:-1}
python -m musicmap.eventdedupe.prep
python -m musicmap.eventdedupe.perfkeys
python -m musicmap.eventdedupe.pairs
python -m musicmap.eventdedupe.calibrate "$IT"
python -m musicmap.eventdedupe.cluster
python -m musicmap.eventdedupe.merge
python -m musicmap.eventdedupe.db
