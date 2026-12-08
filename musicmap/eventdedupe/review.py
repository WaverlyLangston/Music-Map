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


def sample2(f: pd.DataFrame, it: int, n_unsure=400) -> pd.DataFrame:
    """Round 2+: a stratified sample of the model's 'unsure' pairs (reason bucket x p band) + calibration strata."""
    seed = 100 + it
    lab = labels()
    done = set(zip(lab.l, lab.r)) if len(lab) else set()
    f = f[[(l, r) not in done for l, r in zip(f.l, f.r)]]
    u = f[(f.decision == "unsure")].copy()
    u["band"] = pd.cut(u.p_cal, [0, .4, .7, .9, 1.01], labels=["lo", "mid", "hi", "vhi"]).astype(str)
    u["bucket"] = u.reason.str.replace(r"title [\d.]+", "", regex=True).str[:30] + "|" + u.band
    k = min(n_unsure, len(u))
    sz = u.bucket.value_counts()
    alloc = (sz / sz.sum() * k).round().astype(int).clip(lower=1)
    parts = [u[u.bucket == b].sample(min(n, (u.bucket == b).sum()), random_state=seed) for b, n in alloc.items()]
    rv = pd.concat(parts).assign(stratum="unsure")
    cal = []
    for name, cond, n in [("cal_model_match", (f.party == "model") & (f.decision == "match"), 40),
                          ("cal_model_nonmatch", (f.party == "model") & (f.decision == "nonmatch"), 50),
                          ("cal_rule_ws", f.party == "rule_ws", 35),
                          ("cal_addon", f.reason.str.startswith("add-on"), 15),
                          ("cal_rule_match", (f.party == "rule") & (f.decision == "match"), 30)]:
        d = f[cond]
        cal.append(d.sample(min(n, len(d)), random_state=seed).assign(stratum=name))
    s = pd.concat([rv] + cal).drop_duplicates(["l", "r"]).reset_index(drop=True)
    s["id"] = [f"{it}-{i:04d}" for i in range(len(s))]
    return s


def sample(f: pd.DataFrame, it: int) -> pd.DataFrame:
    """All review pairs + calibration strata (auto decisions) so thresholds can be checked."""
    if it >= 2:
        return sample2(f, it)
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
    f = pd.read_parquet(WORK / ("decided.parquet" if it >= 2 else "pairs.parquet"))
    o = pd.read_parquet(WORK / "recs.parquet").set_index("obs_id")
    s = sample(f, it)
    REV.mkdir(parents=True, exist_ok=True)
    s.to_parquet(WORK / f"review_sample_{it}.parquet", index=False)
    for k in range(0, len(s), batch):
        out = []
        for r in s.iloc[k:k + batch].itertuples():
            p = f"{r.p:.2f}" if r.p == r.p else "-"
            g = "" if r.gap is None or r.gap != r.gap else int(r.gap)
            pc = f" m={r.p_cal:.2f}" if "p_cal" in s.columns and r.p_cal == r.p_cal else ""
            out.append(f"#{r.id[2:]} {r.stratum[:7]} {t(r.reason, 46)} p={p}{pc} g={g} v={r.venue}")
            out.append("   A " + line(o.loc[r.l]))
            out.append("   B " + line(o.loc[r.r]))
        (WORK / f"review_{it}_{k // batch}.txt").write_text("\n".join(out))
    print(len(s), "pairs,", (len(s) + batch - 1) // batch, "batches;", s.stratum.value_counts().to_dict())


def labels(it: int | None = None) -> pd.DataFrame:
    fs = sorted(REV.glob("labels_*.csv")) if it is None else [REV / f"labels_{it}.csv"]
    if any(not (WORK / f"review_sample_{int(fp.stem.split('_')[1])}.parquet").exists() for fp in fs):
        # the review samples live in the gitignored work folder; a fresh checkout uses the committed copy of every
        # Claude pair label (observation ids l, r), saved from pair_decisions on 2026-12-07
        d = pd.read_parquet(REV / "claude_pair_labels.parquet")
        return d.assign(id=None, stratum=None, decision=None, iteration=0)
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
