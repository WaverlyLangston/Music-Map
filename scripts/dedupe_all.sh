#!/usr/bin/env bash
# Rebuild the venue dedupe end to end (inputs: data/collect; outputs: data/dedupe).
set -euo pipefail
IT=${1:-1}
python -m musicmap.dedupe.prep
python -m musicmap.dedupe.keys
mkdir -p data/dedupe/work
# the venue list this run builds on: the current one, or the one PRIOR names
P=${PRIOR:-data/dedupe}; cp "$P/links.parquet" data/dedupe/work/prior_links.parquet; cp "$P/venues.parquet" data/dedupe/work/prior_venues.parquet
cp -n data/dedupe/audit/claude_decisions.parquet data/dedupe/work/ 2>/dev/null || true   # Claude's pair judgements train the calibration
python -m musicmap.dedupe.splinkstage > data/dedupe/work/splink.log 2>&1 || { tail -20 data/dedupe/work/splink.log; exit 1; }   # a crash here must stop the rebuild
tail -3 data/dedupe/work/splink.log
python -c "from musicmap.dedupe import pairs; pairs.run($IT)"
python -m musicmap.dedupe.calibrate
python -c "from musicmap.dedupe import cluster; cluster.run($IT)"
# known records keep their venue (ids survive a rerun); FRESH=1 builds the venue list from nothing instead
if [ -z "${FRESH:-}" ] && [ -f data/dedupe/work/prior_links.parquet ]; then
  python -m musicmap.dedupe.persist data/dedupe/work/prior_links.parquet data/dedupe/work/prior_venues.parquet
fi
python -c "from musicmap.dedupe import merge; merge.run($IT)" 2>&1 | grep -v '^chunk'
python -m musicmap.venuefix apply   # curated merges/moves (data/curated/venues.csv); also re-applied after every display build
