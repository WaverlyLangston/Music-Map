"""python -m musicmap <step> [<step> ...]

Steps (run in order given):
  probe       reachability/parseability check of every source
  reference   ZCTA polygons, SLA, DOHMH, OSM, Overture -> data/reference
  leads       venue leads + listing-site events from event sources -> data/leads
  geocode     NYC GeoSearch -> BIN/BBL/lat/lon for leads and reference records
  match       deterministic + Splink matching -> venues, venue_source_ids, rooms
  websites    discover venue websites' event pages + platform widgets
  events      fetch events (venue sites > band sites > listings), resolve, dedup, artists
  health      venue health check (zero upcoming events / parser failures)
  walk        H3 grid + r5py walking matrix (<= 30 min)
  export      static JSON for the PWA (web/data)
  vet         draw stratified vetting samples (+ read back any labels)
  quality     rule-based data-quality checks -> docs/quality.md (before/after per run)
  metrics     data-quality metrics report -> docs/metrics.md
"""
import json
import sys
import time
import traceback


def main(argv: list[str]) -> int:
    steps = argv or ["probe"]
    failures = []
    for s in steps:
        t0 = time.time()
        print(f"\n===== {s} =====", flush=True)
        try:
            out = run_step(s)
            print(json.dumps(out, indent=1, default=str)[:4000], flush=True)
        except Exception:
            traceback.print_exc()
            failures.append(s)
        print(f"----- {s} done in {time.time()-t0:.0f}s", flush=True)
    if failures:
        print("FAILED steps:", failures)
    return 1 if failures else 0


def run_step(s: str):
    if s == "probe":
        from . import probe; return probe.run()["fetch_stats"]
    if s == "reference":
        from .sources import reference
        out = {}
        for k, fn in reference.ALL.items():
            try:
                out[k] = fn()
            except Exception as e:
                traceback.print_exc(); out[k] = f"ERROR {e}"
        return out
    if s.startswith("leads"):
        from .sources import leads
        only = s.split(":", 1)[1].split(",") if ":" in s else None
        return leads.run(only)
    if s == "explore":  # cache URLs listed in triggers/urls.txt (robots respected) for offline inspection
        from . import config
        from .fetch import Fetcher
        f = Fetcher("explore", min_interval=2)
        urls = [u.strip() for u in (config.ROOT / "triggers" / "urls.txt").read_text().splitlines() if u.strip() and not u.startswith("#")]
        return {u: (f.get(u, max_age_h=6).status, ) for u in urls}
    if s == "geocode":
        from . import geocode; return geocode.run()
    if s == "match":
        from .match import build; return build.run()
    if s == "websites":
        from .events import websites; return websites.run()
    if s == "events":
        from .events import pipeline; return pipeline.run()
    if s == "health":
        from .events import health; return health.run()
    if s == "walk":
        from .walk import matrix; return matrix.run()
    if s == "export":
        from . import export; return export.run()
    if s == "vet":
        from . import vetting; return vetting.run()
    if s == "quality":
        from . import quality; return quality.run()
    if s == "metrics":
        from . import metrics; return metrics.run()
    raise SystemExit(f"unknown step {s}")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
