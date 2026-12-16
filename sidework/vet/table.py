"""One table row per draft from two test-kit runs (January-February 2027 and late December 2026).

    python -m sidework.vet.table JANFEB_latest.json DEC_latest.json [JANFEB_log.txt DEC_log.txt]

For each draft the window whose sample nights it covers is used (both, when the sample spans both). Prints Markdown.
"""
from __future__ import annotations

import ast
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

CORE = ["start", "event_name", "performers", "price", "ticket_url", "doors", "status"]


def load(p):
    return {r["collector"]: r for r in json.loads(Path(p).read_text())}


def counts(log):
    out = {}
    if not log or not Path(log).exists():
        return out
    for ln in Path(log).read_text().splitlines():
        m = re.match(r"^(v_[0-9a-f]+) .*?(\{.*\})\s*$", ln)
        if m:
            try:
                out[m.group(1)] = ast.literal_eval(m.group(2))
            except Exception:
                pass
    return out


def tally(r):
    found = sum(1 for s in r.get("slots", []) if s["found"])
    total = len(r.get("slots", []))
    ok = bad = 0
    errs = defaultdict(int)
    for s in r.get("slots", []):
        if not s["found"]:
            continue
        for x in s["results"]:
            if x["field"] in CORE and x["outcome"] in ("match", "mismatch", "missing", "extra"):
                if x["outcome"] == "match":
                    ok += 1
                else:
                    bad += 1
                    errs[f'{x["field"]} {x["outcome"]}'] += 1
    return found, total, ok, bad, errs, len(r.get("extra_events", []))


def main(a):
    jf, dec = load(a[0]), load(a[1])
    cj = counts(a[2]) if len(a) > 2 else {}
    cd = counts(a[3]) if len(a) > 3 else {}
    rows = []
    for vid in sorted(set(jf) | set(dec), key=lambda v: (jf.get(v) or dec.get(v))["name"].lower()):
        parts = []
        F = T = OK = BAD = EX = 0
        errs = defaultdict(int)
        for lab, R in (("Jan-Feb", jf.get(vid)), ("Dec", dec.get(vid))):
            if R and R.get("slots"):
                f, t, ok, bad, e, ex = tally(R)
                F, T, OK, BAD, EX = F + f, T + t, OK + ok, BAD + bad, EX + ex
                for k, v in e.items():
                    errs[k] += v
                parts.append(lab)
        name = (jf.get(vid) or dec.get(vid))["name"]
        n_jf = (cj.get(vid) or {}).get("in_window", "")
        n_dec = (cd.get(vid) or {}).get("in_window", "")
        st = (jf.get(vid) or {}).get("status") or (dec.get(vid) or {}).get("status")
        if T:
            score = f"{F}/{T} shows, {OK}/{OK + BAD} core fields"
        else:
            score = {"empty_sample": "nothing to check (no music listed)", "no_output": "no shows from draft",
                     }.get(st, st)
        top = ", ".join(f"{k} x{v}" for k, v in sorted(errs.items(), key=lambda kv: -kv[1])[:3])
        rows.append(f"| {name} | `{vid}` | {' + '.join(parts) or '-'} | {score} | {EX} | {top} | {n_jf} | {n_dec} |")
    print("| venue | draft | window scored | result | extra shows | main errors | Jan-Feb rows | late-Dec rows |")
    print("|---|---|---|---|---|---|---|---|")
    print("\n".join(rows))


if __name__ == "__main__":
    main(sys.argv[1:])
