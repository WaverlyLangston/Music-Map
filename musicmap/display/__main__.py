"""python -m musicmap.display <step> [<step> ...]

Steps:
  targets             candidate websites of in-scope venues -> data/display/site_targets.parquet
  sitecheck[@i/n]     light homepage check of shard i of n (Actions: workflow `display`)
  build               score all fields -> data/display/*.parquet + display.duckdb
  review              write the hard-case review sample (data/display/review/)
  calibrate           set per-field show thresholds from the review judgements
  audit[:k]           draw audit sample k / summarise audit judgements
  vetting             vetting sheet rows -> data/display/vetting.csv
"""
from __future__ import annotations

import re
import sys


def main(argv):
    for step in argv or ["build"]:
        m = re.fullmatch(r"sitecheck(?:@(\d+)/(\d+))?", step)
        if step == "targets":
            from .sitecheck import targets
            targets()
        elif m:
            from .sitecheck import run
            run(int(m.group(1) or 0), int(m.group(2) or 1))
        elif step == "build":
            from .build import run
            from ..venuefix.__main__ import apply as _venuefix
            from . import carry
            prior = carry.stash()        # the display table this build replaces
            run()
            carry.run(prior)             # VC1-VC4: details confirmed before stay unless better supported
            _venuefix()    # curated venue corrections (data/curated/venues.csv) go on top
        elif step == "review":
            from .review import sample
            sample()
        elif step == "calibrate":
            from .review import calibrate
            calibrate()
        elif step.startswith("audit"):
            from .audit import main as am
            am(step.split(":", 1)[1] if ":" in step else None)
        elif step == "vetting":
            from .vetting import run
            run()
        else:
            raise SystemExit(f"unknown step {step}\n{__doc__}")


if __name__ == "__main__":
    main(sys.argv[1:])
