#!/usr/bin/env bash
# Rebuild the venue dedupe end to end (inputs: data/collect; outputs: data/dedupe).
set -euo pipefail
IT=${1:-1}
python -m musicmap.dedupe.prep
python -m musicmap.dedupe.keys
mkdir -p data/dedupe/work
cp -n data/dedupe/audit/claude_decisions.parquet data/dedupe/work/ 2>/dev/null || true   # Claude's pair judgements train the calibration
python -m musicmap.dedupe.splinkstage > data/dedupe/work/splink.log 2>&1 || { tail -20 data/dedupe/work/splink.log; exit 1; }   # a crash here must stop the rebuild
tail -3 data/dedupe/work/splink.log
python -c "from musicmap.dedupe import pairs; pairs.run($IT)"
python -m musicmap.dedupe.calibrate
python -c "from musicmap.dedupe import cluster; cluster.run($IT)"
python -c "from musicmap.dedupe import merge; merge.run($IT)" 2>&1 | grep -v '^chunk'
python -m musicmap.venuefix apply   # curated merges/moves (data/curated/venues.csv); also re-applied after every display build
