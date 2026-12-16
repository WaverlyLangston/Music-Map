"""Side work (vet-venue-map-work): run the scrapercheck scorer on the side drafts.

Same scorer as `python -m scrapercheck.score`, pointed at
  samples  sidework/vet/samples/<id>.yaml          (hand-checked from the venue pages, SAMPLE_FORMAT.md)
  output   data/venuesites/side/observations/      (or --obs DIR, e.g. a fresh runner collect)
  configs  sidework/*/configs/<id>.yaml            (for the config's own title filters and status)
The window is the project's (config/window.json) unless --start/--end are given.

  python -m sidework.vet.score_side [ids] [--obs DIR] [--start 2026-12-17 --end 2027-02-28] [--out DIR] [--today D]
"""
from __future__ import annotations

import argparse
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--obs", default=str(ROOT / "data/venuesites/side/observations"))
    ap.add_argument("--samples", default=str(ROOT / "sidework/vet/samples"))
    ap.add_argument("--start")
    ap.add_argument("--end")
    ap.add_argument("--out", default="sidework_out/score")
    ap.add_argument("--today")
    a, rest = ap.parse_known_args(argv)
    if a.start and a.end:     # the window is read when the scorer is imported
        os.environ["MUSICMAP_START"], os.environ["MUSICMAP_END"] = a.start, a.end
    from scrapercheck import score as S

    cfgdir = Path(tempfile.mkdtemp(prefix="sidecfg_"))
    for p in (ROOT / "sidework").glob("*/configs/v_*.yaml"):
        shutil.copy(p, cfgdir / p.name)
    S.SAMPLES, S.OBS, S.CONFIGS = Path(a.samples), Path(a.obs), cfgdir
    args = list(a.ids) + ["--out", a.out] + (["--today", a.today] if a.today else []) + rest
    print(f"window {S.WINDOW_START}..{S.WINDOW_END}; output {S.OBS}", file=sys.stderr)
    return S.main(args)


if __name__ == "__main__":
    sys.exit(main())
