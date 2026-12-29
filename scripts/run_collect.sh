#!/usr/bin/env bash
# Dev helper: trigger collect jobs via triggers/collect.txt, then (optionally) wait and pull.
# usage: scripts/run_collect.sh "job1 job2+step ..."  [--wait]
set -e
cd "$(dirname "$0")/.."
BR=$(git rev-parse --abbrev-ref HEAD); [ "$BR" != HEAD ] || { echo "detached HEAD: check out main or the run branch"; exit 1; }   # jobs run on, and write to, this branch
{ echo "$1"; echo "(First line = jobs for the collect workflow; '+' joins steps in one job. $(date -u +%FT%TZ))"; } > triggers/collect.txt
git add -A triggers/collect.txt && git commit -qm "trigger collect@$BR: $1" && git pull -q --rebase origin "$BR" && git push -q origin "HEAD:$BR"
SHA=$(git rev-parse HEAD); echo "pushed $SHA"
[ "$2" = "--wait" ] || exit 0
API=https://api.github.com/repos/WaverlyLangston/Music-Map/actions/runs
for i in $(seq 1 110); do
  sleep 30
  L=$(curl -s "$API?head_sha=$SHA" | python3 -c "import sys,json;rs=[r for r in json.load(sys.stdin).get('workflow_runs',[]) if r['name']=='collect'];print(f\"{rs[0]['status']} {rs[0]['conclusion']} {rs[0]['id']}\" if rs else 'queued')")
  echo "$(date +%T) $L"
  case "$L" in completed*) break;; esac
done
git pull -q --rebase origin "$BR"
