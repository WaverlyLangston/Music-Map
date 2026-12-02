"""Stage 7: Claude (in-session) review of borderline pairs.

sample(): stratified sample of borderline pairs -> work/review_sample.parquet (+ printable batches)
record(): writes judgements (match / nonmatch / unsure + reason) -> work/claude_decisions.parquet
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from .keys import load_places
from .prep import WORK

COLS = ["source", "name", "legal_name", "addr_key", "unit", "bin_n", "phone_n", "site", "category_raw", "music"]


def _fmt(r) -> str:
    bits = [f"[{r['source']}] {r['name']}"]
    if r.get("legal_name") and str(r["legal_name"]).lower() != str(r["name"]).lower():
        bits.append(f"legal={r['legal_name']}")
    bits.append(f"@{r['addr_key'] or '-'}{(' ' + r['unit']) if r.get('unit') else ''}")
    if r.get("bin_n"):
        bits.append(f"bin{r['bin_n']}")
    if r.get("phone_n"):
        bits.append(r["phone_n"][-7:])
    if r.get("site"):
        bits.append(r["site"])
    if r.get("category_raw"):
        bits.append(f"cat={str(r['category_raw'])[:40]}")
    if r.get("lic_start"):
        bits.append(f"lic {r['lic_start']}..{r.get('lic_end') or ''}")
    return " ".join(str(b) for b in bits)


def sample(n: int = 500, seed: int = 11, tag: str = "s1", where: str = "borderline") -> pd.DataFrame:
    pr = pd.read_parquet(WORK / "pairs.parquet")
    bl = pr[pr["decision"] == where].copy()
    p = load_places().set_index("obs_id")
    mus = p["music"].gt(0) | p["listingish"]
    bl["music_touch"] = bl["obs_l"].map(mus) | bl["obs_r"].map(mus)
    bl["band"] = pd.cut(bl["p"], [-1, 0.2, 0.5, 0.9, 2], labels=["<.2", ".2-.5", ".5-.9", ">=.9"])
    bl["stratum"] = bl["music_touch"].map({True: "M", False: "o"}) + bl["band"].astype(str) + \
        bl["same_bldg"].map({True: "B", False: "n"})
    rng = np.random.default_rng(seed)
    # music-touching pairs get 40% of the sample; the rest proportional with a floor of 8 per stratum
    parts = []
    for mt, share in ((True, 0.4), (False, 0.6)):
        sub = bl[bl["music_touch"] == mt]
        k = int(n * share)
        sizes = sub.groupby("stratum").size()
        alloc = (sizes / sizes.sum() * k).round().clip(lower=8).astype(int)
        for st, a in alloc.items():
            g = sub[sub["stratum"] == st]
            parts.append(g.sample(min(a, len(g)), random_state=int(rng.integers(1e9))))
    s = pd.concat(parts).drop_duplicates(["obs_l", "obs_r"]).reset_index(drop=True)
    s["weight"] = s["stratum"].map(bl.groupby("stratum").size()) / s["stratum"].map(s.groupby("stratum").size())
    s["rid"] = [f"{tag}-{i:03d}" for i in range(len(s))]
    s.to_parquet(WORK / f"review_{tag}.parquet", index=False)
    print(len(s), "pairs;", s.groupby("stratum").size().to_dict())
    return s


def show(tag: str = "s1", start: int = 0, end: int = 100):
    s = pd.read_parquet(WORK / f"review_{tag}.parquet").iloc[start:end]
    p = load_places().set_index("obs_id")
    for r in s.itertuples():
        a, b = p.loc[r.obs_l].to_dict(), p.loc[r.obs_r].to_dict()
        d = "-" if r.dist is None or r.dist != r.dist else f"{r.dist:.0f}m"
        print(f"{r.rid} p={r.p:.2f} ns={r.ns:.2f} d={d}{' alias:' + r.alias if isinstance(r.alias, str) else ''}"
              f"{' PH' if r.same_phone else ''}{' WEB' if r.same_site else ''}")
        print("   A " + _fmt(a)[:230])
        print("   B " + _fmt(b)[:230])


def record(tag: str, decisions: dict[str, tuple[str, str]], iteration: int = 1):
    """decisions: rid -> (match|nonmatch|unsure, reason)."""
    s = pd.read_parquet(WORK / f"review_{tag}.parquet").set_index("rid")
    path = WORK / "claude_decisions.parquet"
    old = pd.read_parquet(path) if path.exists() else pd.DataFrame()
    rows = []
    for rid, (dec, why) in decisions.items():
        r = s.loc[rid]
        rows.append(dict(rid=rid, obs_l=r["obs_l"], obs_r=r["obs_r"], claude=dec, reason=why[:200],
                         stratum=r["stratum"], weight=r["weight"], p=r["p"], ns=r["ns"], iteration=iteration))
    new = pd.DataFrame(rows)
    out = pd.concat([old[~old["rid"].isin(new["rid"])] if len(old) else old, new], ignore_index=True)
    out.to_parquet(path, index=False)
    print("recorded", len(new), "total", len(out), new["claude"].value_counts().to_dict())


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "sample":
        sample(int(sys.argv[2]) if len(sys.argv) > 2 else 500)
    elif cmd == "show":
        show(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
