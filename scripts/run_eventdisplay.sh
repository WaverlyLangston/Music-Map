#!/usr/bin/env bash
# Trigger event-display (link check) jobs via triggers/eventdisplay.txt, then (optionally) wait and pull.
# usage: scripts/run_eventdisplay.sh "job1 job2+step src@0/2 ..."  [--wait]
set -e
cd "$(dirname "$0")/.."
BR=$(git rev-parse --abbrev-ref HEAD); [ "$BR" != HEAD ] || { echo "detached HEAD: check out main or the run branch"; exit 1; }   # jobs run on, and write to, this branch
{ echo "$1"; echo "(First line = jobs for the eventdisplay workflow; '+' joins steps in one job. $(date -u +%FT%TZ))"; } > triggers/eventdisplay.txt
git add -A triggers/
git commit -qm "trigger eventdisplay@$BR: $1" -- triggers/
git pull -q --rebase --autostash -X theirs origin "$BR"
git push -q origin "HEAD:$BR"      # set -e: a failed pull or push stops here instead of reporting "pushed"
SHA=$(git rev-parse HEAD); echo "pushed $SHA"
[ "$2" = "--wait" ] || exit 0
API=https://api.github.com/repos/WaverlyLangston/Music-Map/actions/runs
for i in $(seq 1 120); do
  sleep 30
  L=$(curl -s "$API?head_sha=$SHA" | python3 -c "import sys,json;rs=[r for r in json.load(sys.stdin).get('workflow_runs',[]) if r['name']=='eventdisplay'];print(f\"{rs[0]['status']} {rs[0]['conclusion']} {rs[0]['id']}\" if rs else 'queued')")
  echo "$(date +%T) $L"
  case "$L" in completed*) break;; esac
done
git pull -q --rebase --autostash -X theirs origin "$BR"
