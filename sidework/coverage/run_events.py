"""Run draft event sources (sidework/coverage/sources.py) with the events pipeline's own runner. The drafts are
registered only inside this process, so `python -m musicmap.events` and the events workflow never see them.
Usage: python -m sidework.coverage.run_events name ..."""
import json
import sys

from musicmap.events.registry import load_all
import sidework.coverage.sources  # noqa: F401  (registers the drafts)
from musicmap.events.__main__ import run_source

if __name__ == "__main__":
    load_all()
    for n in sys.argv[1:]:
        print(f"===== {n} =====", flush=True)
        st = run_source(n)
        print(json.dumps({k: st[k] for k in ("status", "runtime_s", "notes", "stats")}, default=str, indent=1), flush=True)
