"""Run a sidework config against pages saved by sidework.wordpress.fetch (no network, nothing written to data/).
usage: PYTHONPATH=. python sidework/wordpress/local.py CONFIG.yaml FETCH_OUT_DIR [FETCH_OUT_DIR...]
PAGES_DIR holds index.json (url/final/status/file) from sidework.wordpress.fetch."""
import json, sys, yaml
from pathlib import Path
from datetime import datetime, timezone
import musicmap.fetch as F
import musicmap.venuesite.collect as C

cfgp = Path(sys.argv[1])
pages = {}
for d in sys.argv[2:]:
    d = Path(d)
    for r in json.load(open(d / "index.json")):
        pages[r["url"]] = (r["status"], (d / r["file"]).read_text(errors="replace"), r["final"])
miss = []
def fake_get(self, url, params=None, max_age_h=None, headers=None, **kw):
    if params:
        from urllib.parse import urlencode
        url = url + ("&" if "?" in url else "?") + urlencode(params)
    st, body, fin = pages.get(url, (404, "", url))
    if url not in pages:
        miss.append(url)
    return F.Page(url=fin, status=st, body=body, fetched_at=datetime.now(timezone.utc).isoformat(), from_cache=False)
F.Fetcher.get = fake_get
F.Fetcher.allowed = lambda self, url: True
cfg = yaml.safe_load(cfgp.read_text())
C.load = lambda vid: cfg
store = {}
C._write_obs = lambda vid, rows, s: store.setdefault("obs", rows)
C._write_private = lambda vid, rows: None
C.RUNS = Path("/tmp/mmruns")
rec = C.run_one(cfg["venue_id"])
import pandas as pd
df = pd.DataFrame(store["obs"])
if df is not None:
    w = df[(df.in_window == True) & (df.run_id == C.RUN_ID)].sort_values(["date", "start_local"])
    for _, o in w.iterrows():
        perf = ", ".join(x["name"] for x in json.loads(o.performers)) if isinstance(o.performers, str) else ""
        print(o.date, o.start_local, "|", o.title, "|", perf, "|", o.price_raw if isinstance(o.price_raw, str) else "", "|", o.event_url)
print("missing pages:", miss)
