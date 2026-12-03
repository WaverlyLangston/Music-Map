"""Stage 7: Claude review of borderline pairs, in-session.

  python -m musicmap.eventdedupe.review export <iter>   -> data/eventdedupe/work/review_<iter>_<k>.txt (batches of 80)
  labels are written by Claude to data/eventdedupe/review/labels_<iter>.csv  (id,label,reason)
     label: m match | s sibling (same night, other set) | pc parent-child | n non-match | u unsure
  python -m musicmap.eventdedupe.review stats <iter>
"""
from __future__ import annotations

import sys

import pandas as pd

from .prep import OUT, WORK

REV = OUT / "review"


def t(x, n=70):
    return x[:n] if isinstance(x, str) else ("" if x is None or x != x else str(x))


def line(o) -> str:
    tm = t(o.start_local, 16)[11:] or "--:--"
    dr = t(o.doors_local, 16)[11:]
    perf = ", ".join(list(o.pnames)[:5])
    return (f"{o.source[:6]:6}|{t(o.title, 60)}|{o.night[5:]} {tm}{'/d' + dr if dr and dr != tm else ''}"
            f"{' sets=' + str(list(o.set_times)) if len(o.set_times) else ''}|{t(o.venue_name, 26)}|{t(perf, 55)}")


def sample(f: pd.DataFrame, it: int) -> pd.DataFrame:
    """All review pairs + calibration strata (auto decisions) so thresholds can be checked."""
    seed = 100 + it
    rv = f[f.decision.str.startswith("review")].assign(stratum=lambda d: d.decision)
    cal = []
    for name, cond, n in [("cal_splink_nonmatch", (f.party == "splink") & (f.decision == "nonmatch"), 60),
                          ("cal_splink_match", (f.party == "splink") & (f.decision == "match"), 30),
                          ("cal_rule_match", (f.party == "rule") & (f.decision == "match"), 50),
                          ("cal_sibling", f.decision == "sibling", 25)]:
        d = f[cond]
        cal.append(d.sample(min(n, len(d)), random_state=seed).assign(stratum=name))
    s = pd.concat([rv] + cal).drop_duplicates(["l", "r"]).reset_index(drop=True)
    s["id"] = [f"{it}-{i:04d}" for i in range(len(s))]
    return s


def export(it: int, batch: int = 80):
    f = pd.read_parquet(WORK / "pairs.parquet")
    o = pd.read_parquet(WORK / "recs.parquet").set_index("obs_id")
    s = sample(f, it)
    REV.mkdir(parents=True, exist_ok=True)
    s.to_parquet(WORK / f"review_sample_{it}.parquet", index=False)
    for k in range(0, len(s), batch):
        out = []
        for r in s.iloc[k:k + batch].itertuples():
            p = f"{r.p:.2f}" if r.p == r.p else "-"
            g = "" if r.gap is None or r.gap != r.gap else int(r.gap)
            out.append(f"#{r.id[2:]} {r.stratum[:7]} {t(r.reason, 50)} p={p} g={g} v={r.venue}")
            out.append("   A " + line(o.loc[r.l]))
            out.append("   B " + line(o.loc[r.r]))
        (WORK / f"review_{it}_{k // batch}.txt").write_text("\n".join(out))
    print(len(s), "pairs,", (len(s) + batch - 1) // batch, "batches;", s.stratum.value_counts().to_dict())


def labels(it: int | None = None) -> pd.DataFrame:
    fs = sorted(REV.glob("labels_*.csv")) if it is None else [REV / f"labels_{it}.csv"]
    out = []
    for fp in fs:
        d = pd.read_csv(fp, dtype=str, keep_default_na=False)
        it_ = int(fp.stem.split("_")[1])
        smp = pd.read_parquet(WORK / f"review_sample_{it_}.parquet")[["id", "l", "r", "stratum", "decision"]]
        out.append(d.merge(smp, on="id", how="left").assign(iteration=it_))
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame(columns=["id", "label", "reason", "l", "r"])


def stats(it: int):
    lab = labels(it)
    print(pd.crosstab(lab.stratum, lab.label, margins=True).to_string())


if __name__ == "__main__":
    cmd, it = sys.argv[1], int(sys.argv[2])
    {"export": export, "stats": stats}[cmd](it)
