#!/usr/bin/env bash
# Build December 2026 again from its archived listings with today's display, linking and genre rules, and refresh
# data/archive/december-2026 (the dedupe is not repeated, so event ids and people's saved shows stay valid).
# Usage: bash scripts/rebuild_december.sh <new empty folder for the working copy>
set -euo pipefail
MAIN="$(cd "$(dirname "$0")/.." && pwd)"; D="${1:?folder for the working copy}"
A="$MAIN/data/archive/december-2026"
[ -d "$D" ] || git -C "$MAIN" worktree add -q --detach "$D" c350854ae4cc971b3f89cea13587e756ab6e5ce4
git -C "$D" checkout -q c350854ae4cc971b3f89cea13587e756ab6e5ce4 -- data/eventdedupe
for d in musicmap scripts config data/curated data/performers data/performerdisplay data/eventdisplay/venue_history; do
  mkdir -p "$D/$d"; cp -aT "$MAIN/$d" "$D/$d"
done
cp "$MAIN/data/eventdisplay/review/thresholds.json" "$D/data/eventdisplay/review/"
cp "$MAIN"/data/eventdisplay/link_checks/part_12_of_13.parquet "$D/data/eventdisplay/link_checks/"   # links opened again
cp "$MAIN"/data/eventdisplay/{desc_features,venue_site_genres}.parquet "$D/data/eventdisplay/"
find "$MAIN/data/venuesites" -maxdepth 1 -type f -exec cp {} "$D/data/venuesites/" \;
cd "$D"; export MUSICMAP_START=2026-12-01 MUSICMAP_END=2026-12-31 PYTHONPATH="$D"
python -m musicmap.eventdedupe.venuefix
python -m musicmap.eventdisplay.build
python -m musicmap.curated events
# a show that was on the map and only lost points in the music score keeps its place
python - "$MAIN" <<'P'
import subprocess, sys, io, json, pandas as pd
old = pd.read_parquet(io.BytesIO(subprocess.check_output(["git", "-C", sys.argv[1], "show",
      "713d0fb:data/archive/december-2026/eventdisplay/event_display.parquet"])))
p = "data/eventdisplay/event_display.parquet"; d = pd.read_parquet(p)
k = d.event_id.isin(old.event_id[old.displayable]) & ~d.displayable & d.not_displayable_reasons.str.fullmatch(r'\["fit:borderline"\]')
d.loc[k, "displayable"] = True; d.loc[k, "not_displayable_reasons"] = "[]"; d.to_parquet(p, index=False)
print("kept from the earlier map:", int(k.sum()))
P
bash scripts/run_linking.sh      # its genre step writes data/genre/{evidence,events}/2026-12.parquet
cp "$A/core/venue_aliases.parquet" data/core/venue_aliases.parquet
python scripts/export_app_data.py --from 2026-12-01 --no-archive
cp app/public/data/app/app.json "$A/app/app.json"
cp data/eventdisplay/event_display.parquet data/eventdisplay/status_evidence.csv data/eventdisplay/review/run_carried.csv "$A/eventdisplay/"
cp data/linking/event_points.parquet data/linking/event_points.geojson "$A/linking/"
cp data/core/events.parquet data/core/performers.parquet "$A/core/"
mkdir -p "$MAIN/data/genre/evidence" "$MAIN/data/genre/events"
cp data/genre/evidence/2026-12.parquet "$MAIN/data/genre/evidence/"; cp data/genre/events/2026-12.parquet "$MAIN/data/genre/events/"
echo DEC_DONE
