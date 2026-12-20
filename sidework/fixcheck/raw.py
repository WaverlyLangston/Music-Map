"""Save the raw HTML of a few event pages, fetched the way the collectors fetch them (requests, project User-Agent),
so a collector fix can be written against the markup the collector actually sees.

  python -m sidework.fixcheck.raw --out DIR url [url ...]
"""
from __future__ import annotations

import argparse
import hashlib
import time
from pathlib import Path

import requests

from musicmap.config import USER_AGENT
from sidework.vet.snapshot import allowed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("urls", nargs="+")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for u in a.urls:
        if not allowed(u):
            print("robots.txt disallows", u)
            continue
        r = requests.get(u, headers={"User-Agent": USER_AGENT}, timeout=30)
        h = hashlib.sha1(u.encode()).hexdigest()[:10]
        (out / f"{h}.html").write_text(r.text, encoding="utf-8", errors="replace")
        (out / "index.tsv").open("a").write(f"{h}\t{r.status_code}\t{len(r.text)}\t{u}\n")
        print(r.status_code, len(r.text), u, flush=True)
        time.sleep(3)


if __name__ == "__main__":
    main()
