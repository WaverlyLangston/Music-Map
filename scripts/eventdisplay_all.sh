#!/usr/bin/env bash
# Rebuild event display info from data/eventdedupe (read-only). Link checks must already be in data/eventdisplay/link_checks/
# (python -m musicmap.eventdisplay.targets, then scripts/run_eventdisplay.sh "linkcheck@0/12 … linkcheck@11/12 descscore" --wait).
# Usage: bash scripts/eventdisplay_all.sh
set -euo pipefail
python -m musicmap.eventdedupe.venuefix   # idempotent: umbrella venue labels -> room named on the ticket page
python -m musicmap.eventdisplay.build
python -m musicmap.curated events          # Waverly's checked values and hides (data/curated/events.csv)
python -m musicmap.eventdisplay.ruled_out       # record of events kept off the map, with the wording (reference only)
python -m musicmap.eventdisplay.report
