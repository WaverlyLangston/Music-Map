#!/usr/bin/env bash
# Trigger venue-site jobs via triggers/venuesites.txt, then (optionally) wait and pull.
# usage: scripts/run_venuesites.sh "discover,top:20 collect,v_1e5d1aaec4a2,v_d4aa008dacfb+emit"  [--wait]
#   jobs are space-separated (run in parallel); steps inside a job joined by '+'; words inside a step by ','
set -e
cd "$(dirname "$0")/.."
BR=$(git rev-parse --abbrev-ref HEAD); [ "$BR" != HEAD ] || { echo "detached HEAD: check out main or the run branch"; exit 1; }   # jobs run on, and write to, this branch
# Two runs that collect the same venue overwrite each other's rows (each commits its own copy of the venue's file;
# happened 2026-12-16). Stop while another run is going; FORCE=1 when the venue ids don't overlap.
if [ -z "$FORCE" ]; then
  BUSY=$(curl -s "https://api.github.com/repos/WaverlyLangston/Music-Map/actions/runs?per_page=30" | python3 -c "import sys,json;print(' '.join(str(r['id']) for r in json.load(sys.stdin).get('workflow_runs',[]) if r['name']=='venuesites' and r['status']!='completed'))" || true)
  if [ -n "$BUSY" ]; then echo "NOT triggered: venuesites run $BUSY is still going (FORCE=1 to override)"; exit 1; fi
fi
{ echo "$1"; echo "(First line = jobs for the venuesites workflow. $(date -u +%FT%TZ))"; } > triggers/venuesites.txt
git add -A triggers/
git commit -qm "trigger venuesites@$BR: $1" -- triggers/
git pull -q --rebase --autostash -X theirs origin "$BR"
git push -q origin "HEAD:$BR"      # set -e: a failed pull or push stops here instead of reporting "pushed"
SHA=$(git rev-parse HEAD); echo "pushed $SHA"
[ "$2" = "--wait" ] || exit 0
API=https://api.github.com/repos/WaverlyLangston/Music-Map/actions/runs
for i in $(seq 1 240); do
  sleep 30
  L=$(curl -s "$API?head_sha=$SHA" | python3 -c "import sys,json;rs=[r for r in json.load(sys.stdin).get('workflow_runs',[]) if r['name']=='venuesites'];print(f\"{rs[0]['status']} {rs[0]['conclusion']} {rs[0]['id']}\" if rs else 'queued')")
  echo "$(date +%T) $L"
  case "$L" in completed*) break;; esac
done
git pull -q --rebase --autostash -X theirs origin "$BR"
