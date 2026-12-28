"""python -m musicmap.collect <step> [<step> ...]

Steps:
  catalog                 Socrata catalog sweep (NYC + NYS) -> data/collect/catalog/*.json
  <source>[@i/n]          run one collector (optionally shard i of n), e.g. donyc, websites@2/8
  reset:<source>[@i/n]    clear a collector's checkpoint (next run starts fresh)
  geocode[@i/n]           GeoSearch every not-yet-cached address (shard i of n)
  geoapply                refresh geo_* columns on all observation files from the cache
  summary                 sources.parquet + docs/sources.md + DuckDB rebuild
  list                    print registered sources
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import traceback
from datetime import datetime, timezone

from ..gitbranch import run_branch, wait_for_run
from . import schema
from .registry import load_all
from .util import Blocked, Ctx

DEADLINE = float(os.environ.get("COLLECT_DEADLINE", time.time() + 5.5 * 3600))


def git_commit(msg: str):
    if os.environ.get("COLLECT_COMMIT") != "1":
        return
    root = str(schema.config.ROOT)
    sh = lambda *a: subprocess.run(list(a), cwd=root, capture_output=True, text=True)
    for d in ("data/collect", "data/sources", "docs/venues/1-collect", "docs/sources.md"):
        if (schema.config.ROOT / d).exists():
            sh("git", "add", "-A", d)
    if sh("git", "diff", "--cached", "--quiet").returncode == 0:
        return
    sh("git", "commit", "-qm", msg)
    for i in range(6):
        r = sh("git", "pull", "--rebase", "-X", "theirs", "origin", run_branch())
        if r.returncode != 0:
            sh("git", "rebase", "--abort")
        if sh("git", "push", "origin", f"HEAD:refs/heads/{run_branch()}").returncode == 0:
            print(f"[commit] {msg}", flush=True)
            return
        time.sleep(5 + 5 * i)
    print(f"[commit] FAILED to push: {msg}", flush=True)


def parse_shard(s: str):
    if "@" not in s:
        return s, None, 0, 1
    name, sh = s.split("@", 1)
    i, n = (int(x) for x in sh.split("/"))
    return name, f"{i}of{n}", i, n


def run_source(token: str) -> dict:
    srcs = load_all()
    name, shard, i, n = parse_shard(token)
    S = srcs[name]
    ctx = Ctx(source=name, source_type=S.source_type, shard=shard, shard_i=i, shard_n=n, deadline=DEADLINE,
              url=S.url, method=S.method)
    t0 = time.time()
    err = None
    try:
        S.fn(ctx)
    except Blocked as e:
        ctx.status = "blocked"; ctx.notes.append(f"blocked: {e}")
    except Exception as e:  # one broken source must not sink the run
        traceback.print_exc()
        err = f"{type(e).__name__}: {e}"[:400]
        ctx.status = "partial" if (ctx.written or ctx.rows) else "error"
        ctx.notes.append(err)
    ctx.flush()
    if ctx.status == "done" and ctx.written == 0 and not ctx.stats.get("records"):
        ctx.status = "empty"
    st = {"source": name, "shard": shard, "source_type": S.source_type, "group": S.group, "url": ctx.url or S.url,
          "method": ctx.method or S.method, "robots": ctx.robots, "status": ctx.status,
          "records_fetched": int(ctx.stats.get("records", 0)), "observations": ctx.written,
          "runtime_s": round(time.time() - t0), "notes": "; ".join(ctx.notes)[:1500],
          "stats": {k: v for k, v in ctx.stats.items() if k != "records"}, "fetch": ctx.fetch_stats(),
          "run_id": schema.RUN_ID, "finished_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    sp = schema.STATS_DIR / (f"{name}__{shard}.json" if shard else f"{name}.json")
    hist = json.loads(sp.read_text()).get("history", []) if sp.exists() else []
    hist = (hist + [{k: st[k] for k in ("run_id", "status", "observations", "runtime_s", "finished_at")}])[-20:]
    sp.write_text(json.dumps({**st, "history": hist}, indent=1, default=str))
    return st


def main(argv):
    steps = argv or ["list"]
    for s in steps:
        t0 = time.time()
        print(f"\n===== {s} =====", flush=True)
        try:
            if s == "list":
                for k, v in load_all().items():
                    print(f"{v.group:2} {k:28} {v.source_type:10} {v.url}")
                continue
            if s.startswith("explore"):
                from .explore import run
                fn = s.split(":", 1)[1] if ":" in s else "triggers/explore.txt"
                out = run((schema.config.ROOT / fn).read_text().splitlines())
            elif s == "catalog":
                from .catalog import run; out = run()
            elif s.startswith("after:"):
                out = wait_for_run(s[6:], DEADLINE)
            elif s.startswith("reset:"):
                name, shard, _, _ = parse_shard(s[6:])
                from .util import Checkpoint
                Checkpoint(name + (f"__{shard}" if shard else "")).reset(); out = {"reset": s[6:]}
            elif s.startswith("geocode"):
                _, _, i, n = parse_shard(s)
                from .geo import run; out = run(i, n, deadline=DEADLINE - 300)
            elif s == "geoapply":
                from .geo import apply_all; out = apply_all()
            elif s == "summary":
                from .summary import run, report; out = run(); print(report())
            else:
                if time.time() > DEADLINE:
                    print("deadline passed; skipping", s); continue
                out = run_source(s)
            print(json.dumps(out, indent=1, default=str)[:5000], flush=True)
        except Exception:
            traceback.print_exc()
        print(f"----- {s} done in {time.time() - t0:.0f}s", flush=True)
        git_commit(f"collect: {s} (run {schema.RUN_ID})")
    return 0


if __name__ == "__main__":
    rc = main(sys.argv[1:])
    sys.stdout.flush()
    os._exit(rc)  # don't wait on abandoned worker threads (slow hosts) at interpreter exit
