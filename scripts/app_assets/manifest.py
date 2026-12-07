"""Write MANIFEST.json for the app-assets branch: build date, OSM extract timestamp, file sizes.

    python scripts/app_assets/manifest.py <source.osm.pbf> <out dir>
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


def osm_timestamp(pbf: str) -> str | None:
    for key in ("header.option.osmosis_replication_timestamp", "header.option.timestamp"):
        try:
            v = subprocess.run(["osmium", "fileinfo", "-g", key, pbf], capture_output=True, text=True,
                               check=True).stdout.strip()
            if v:
                return v
        except (subprocess.CalledProcessError, FileNotFoundError):
            pass
    return None


def main(src: str, out: str):
    od = Path(out)
    files = {}
    for p in sorted(od.rglob("*")):
        if p.is_file() and p.name not in ("MANIFEST.json", "README.md"):
            files[p.relative_to(od).as_posix()] = p.stat().st_size
    extra = {}
    wj = od / "graph/walk.json"
    if wj.exists():
        w = json.loads(wj.read_text())
        extra["walk_graph"] = {"nodes": w["nodes"], "edges": w["edges"], "streetNames": len(w["names"]) - 1}
    sj = od / "transit/subway.json"
    if sj.exists():
        s = json.loads(sj.read_text())
        extra["subway"] = {"lines": list(s["lines"]), "stations": len(s["stations"]), "routes": len(s["routes"]),
                           "entrances": sum(len(x["entrances"]) for x in s["stations"])}
    m = {
        "built_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "osm_source": os.environ.get("OSM_URL", Path(src).name),
        "osm_timestamp": osm_timestamp(src),
        "bbox": [float(x) for x in os.environ.get("BBOX", "-74.27,40.48,-73.68,40.93").split(",")],
        "commit": os.environ.get("GITHUB_SHA"),
        "files": files,
        **extra,
        "license": "Data © OpenStreetMap contributors, ODbL 1.0 (https://www.openstreetmap.org/copyright)",
    }
    (od / "MANIFEST.json").write_text(json.dumps(m, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(m, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
