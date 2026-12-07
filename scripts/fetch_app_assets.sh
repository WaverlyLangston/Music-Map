#!/usr/bin/env bash
# Copy the map assets (tiles/, graph/, transit/) from the orphan branch `app-assets` into app/public/data/ for local
# development. Those folders are gitignored on main. Re-runnable.
#   bash scripts/fetch_app_assets.sh            # from origin/app-assets
set -euo pipefail
cd "$(dirname "$0")/.."
REMOTE="${REMOTE:-origin}"
git fetch --depth 1 "$REMOTE" app-assets
DEST=app/public/data
mkdir -p "$DEST"
for d in tiles graph transit; do
  rm -rf "${DEST:?}/$d"
done
git archive FETCH_HEAD tiles graph transit | tar -x -C "$DEST"
git show FETCH_HEAD:MANIFEST.json > "$DEST/assets-manifest.json"
du -sh "$DEST"/tiles "$DEST"/graph "$DEST"/transit
