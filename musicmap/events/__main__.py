"""python -m musicmap.events <step> [<step> ...]

Steps:
  probe[:<file>]          Phase 1 probes of candidate URLs (default musicmap/events/probe_urls.txt) -> data/events/probes/
  <source>[@i/n]          run one event collector (optionally shard i of n)
  reset:<source>[@i/n]    clear a collector's checkpoint
  images:<source>         free OCR (Tesseract) of flyer images for that source's thin observations already collected
  ticketvenue             fetch umbrella-venue ticket pages (SmallsLIVE) -> data/events/corrections/ticket_venue.parquet
  geocode                 GeoSearch venue addresses not yet cached (data/events/geocache) and apply to venue rows
  summary                 data/events/sources.parquet + docs/sources.md + data/events/events.duckdb
  keys                    report which API-key secrets are present (names only) -> data/events/stats/_keys.json
  list                    print registered collectors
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
from .util import Blocked, EvCtx

DEADLINE = float(os.environ.get("COLLECT_DEADLINE", time.time() + 5.5 * 3600))
KEY_ENVS = ["TICKETMASTER_KEY", "SEATGEEK_CLIENT_ID", "EVENTBRITE_TOKEN", "BANDSINTOWN_APP_ID", "JAMBASE_KEY",
            "SONGKICK_KEY", "PRIVATE_DATA_TOKEN"]


def git_commit(msg: str):
    if os.environ.get("COLLECT_COMMIT") != "1":
        return
    root = str(schema.config.ROOT)
    sh = lambda *a: subprocess.run(list(a), cwd=root, capture_output=True, text=True)  # noqa: E731
    for d in ("data/events", "data/sources", "docs/events/1-collect", "docs/sources.md"):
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
    ctx = EvCtx(source=name, source_type=S.source_type, shard=shard, shard_i=i, shard_n=n, deadline=DEADLINE,
                url=S.url, method=S.method, found_how=S.found_how)
    ctx.restore_seen()
    t0 = time.time()
    try:
        S.fn(ctx)
    except Blocked as e:
        ctx.status = "blocked" if not ctx.stats.get("kept") else "partial"
        ctx.notes.append(f"blocked: {e}")
    except Exception as e:  # noqa: BLE001  one broken source must not sink the run
        traceback.print_exc()
        ctx.status = "partial" if ctx.stats.get("kept") else "error"
        ctx.notes.append(f"{type(e).__name__}: {e}"[:400])
    ctx.flush()
    if ctx.image_queue and os.environ.get("EVENTS_OCR", "1") == "1":  # free OCR fallback for thin observations
        from .images import enrich
        try:
            ctx.stats["image_ocr"] = enrich(ctx, ctx.image_queue)
        except Exception as e:  # noqa: BLE001
            ctx.notes.append(f"image OCR failed: {type(e).__name__}: {e}"[:300])
    if (schema.OBS / "image_extract").exists():   # FL1: flyers read in an earlier run
        from .images import carry_over
        try:
            ctx.stats["image_carried"] = carry_over(name)["listings"]
        except Exception as e:  # noqa: BLE001
            ctx.notes.append(f"flyer acts not carried over: {type(e).__name__}: {e}"[:300])
    if ctx.status == "done" and not ctx.stats.get("kept"):
        ctx.status = "empty" if not ctx.stats.get("seen") else "done"
    st = {"source": name, "shard": shard, "source_type": S.source_type, "tier": S.tier, "url": ctx.url or S.url,
          "found_how": S.found_how, "method": ctx.method or S.method, "robots": ctx.robots, "key": S.key,
          "terms": S.terms, "status": ctx.status, "runtime_s": round(time.time() - t0),
          "notes": "; ".join(ctx.notes)[:1500], "stats": ctx.stats, "fetch": ctx.fetch_stats(),
          "run_id": schema.RUN_ID, "finished_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    sp = schema.STATS_DIR / (f"{name}__{shard}.json" if shard else f"{name}.json")
    hist = json.loads(sp.read_text()).get("history", []) if sp.exists() else []
    hist = (hist + [{k: st[k] for k in ("run_id", "status", "runtime_s", "finished_at")} | {"kept": ctx.stats.get("kept", 0)}])[-20:]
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
                    print(f"{v.tier:2} {k:28} {v.source_type:10} {v.status_hint:8} {v.url}")
                continue
            if s.startswith("probe"):
                from .probe import run
                fn = s.split(":", 1)[1] if ":" in s else "musicmap/events/probe_urls.txt"
                out = run((schema.config.ROOT / fn).read_text().splitlines())
            elif s == "keys":
                out = {k: bool(os.environ.get(k)) for k in KEY_ENVS}
                tok = os.environ.get("PRIVATE_DATA_TOKEN")
                if tok:
                    r = subprocess.run(["git", "ls-remote", f"https://x-access-token:{tok}@github.com/WaverlyLangston/Music-Map-private.git"],
                                       capture_output=True, text=True, timeout=60, cwd="/")  # outside the checkout: its GITHUB_TOKEN header would override
                    out["private_repo_reachable"] = r.returncode == 0
                    out["private_repo_has_commits"] = bool(r.stdout.strip())
                    out["private_repo_error"] = r.stderr.replace(tok, "***")[:200] if r.returncode else None
                (schema.STATS_DIR / "_keys.json").write_text(json.dumps({**out, "checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}, indent=1))
            elif s.startswith("after:"):
                out = wait_for_run(s[6:], DEADLINE)
            elif s.startswith("reset:"):
                name, shard, _, _ = parse_shard(s[6:])
                from .util import Checkpoint
                Checkpoint(name + (f"__{shard}" if shard else "")).reset()
                out = {"reset": s[6:]}
            elif s.startswith("images:"):
                from .images import backfill
                src = s.split(":", 1)[1]
                ctx = EvCtx(source=src, source_type="listing", deadline=DEADLINE)
                out = backfill(src, ctx)
                st_path = schema.STATS_DIR / f"_images_{src}.json"
                st_path.write_text(json.dumps({**out, "notes": ctx.notes, "run_id": schema.RUN_ID,
                                               "finished_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}, indent=1))
            elif s == "ticketvenue":
                from .ticketvenue import run
                out = run(deadline=DEADLINE - 300)
            elif s == "geocode":
                from .geo import run
                out = run(deadline=DEADLINE - 300)
            elif s == "summary":
                from .summary import run
                out = run()
            else:
                if time.time() > DEADLINE:
                    print("deadline passed; skipping", s)
                    continue
                out = run_source(s)
            print(json.dumps(out, indent=1, default=str)[:6000], flush=True)
        except Exception:  # noqa: BLE001
            traceback.print_exc()
        print(f"----- {s} done in {time.time() - t0:.0f}s", flush=True)
        git_commit(f"events: {s} (run {schema.RUN_ID})")
    return 0


if __name__ == "__main__":
    rc = main(sys.argv[1:])
    sys.stdout.flush()
    os._exit(rc)
