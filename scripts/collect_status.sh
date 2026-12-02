#!/usr/bin/env bash
# Show recent collect runs + their jobs' status (public API, no auth).
API=https://api.github.com/repos/WaverlyLangston/Music-Map/actions
curl -s "$API/workflows/collect.yml/runs?per_page=${1:-3}" | python3 -c "
import sys,json,urllib.request
for r in json.load(sys.stdin).get('workflow_runs',[]):
    print(r['id'], r['status'], r['conclusion'], r['created_at'], r['head_commit']['message'][:60])
    js=json.load(urllib.request.urlopen(f\"$API/runs/{r['id']}/jobs?per_page=100\"))
    for j in js['jobs']:
        print('   ', j['status'], j['conclusion'], j['name'][:90], j.get('started_at'), j.get('completed_at'))
"
