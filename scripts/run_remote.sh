#!/usr/bin/env bash
# Dev helper: trigger pipeline steps in Actions via triggers/run.txt, wait, pull results.
set -e
cd "$(dirname "$0")/.."
STEPS="$*"
{ echo "$STEPS"; echo "(First line = steps to run in GitHub Actions when this file is pushed. $(date -u +%FT%TZ))"; } > triggers/run.txt
git add triggers/run.txt && git commit -qm "trigger: $STEPS" && git pull -q --rebase origin main && git push -q
SHA=$(git rev-parse HEAD)
API=https://api.github.com/repos/WaverlyLangston/Music-Map/actions/runs
for i in $(seq 1 120); do
  sleep 30
  L=$(curl -s "$API?head_sha=$SHA" | python3 -c "import sys,json;rs=[r for r in json.load(sys.stdin).get('workflow_runs',[]) if r['name']=='pipeline'];print(f\"{rs[0]['status']} {rs[0]['conclusion']} {rs[0]['id']}\" if rs else 'queued')")
  echo "$(date +%T) $L"
  case "$L" in completed*) break;; esac
done
git pull -q --rebase origin main
tail -n 60 data/last_run.log 2>/dev/null || true
