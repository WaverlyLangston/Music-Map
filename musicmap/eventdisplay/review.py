"""In-session review samples (Claude judges them; labels go to data/eventdisplay/review/*.csv).

  python -m musicmap.eventdisplay.review fit_sample        # ~300 events for map fit, stratified, grey over-sampled
  python -m musicmap.eventdisplay.review show_fit <file> <i0> <i1>
  python -m musicmap.eventdisplay.review hard_sample       # ~300 hard field cases
  python -m musicmap.eventdisplay.review show_hard <file> <i0> <i1>
"""
from __future__ import annotations

import json
import sys

import pandas as pd

from musicmap.eventdisplay.common import OUT, REVIEW, con

SEED = 6


def ctx():
    c = con()
    ed = pd.read_parquet(OUT / "event_display.parquet")
    fm = pd.read_parquet(OUT / "map_fit.parquet")
    c.register("ed", ed)
    c.register("fm", fm)
    return c, ed, fm


def fit_sample(n=300):
    c, ed, fm = ctx()
    df = c.execute("""
      select e.event_id, e.scope, e.dj_evidence, e.exclusion_signals, e.source_types, e.n_sources, f.fit_class,
             f.fit_confidence, f.fit_signals
      from ev e join fm f using(event_id) where e.event_kind <> 'parent_series'""").df()
    df["grey"] = df["fit_signals"].str.contains("grey:")
    df["excl"] = df["exclusion_signals"].fillna("[]") != "[]"
    df["dj"] = df["dj_evidence"].fillna("none")
    df["agg"] = df["source_types"].fillna("").str.contains("aggregator|ticketing|api") & (df["n_sources"] == 1)
    df["stratum"] = (df["scope"].fillna("na") + "|" + df["dj"] + "|" + df["excl"].map({True: "x", False: "-"}) +
                     "|" + df["grey"].map({True: "g", False: "-"}) + "|" + df["agg"].map({True: "a", False: "-"}) +
                     "|" + df["fit_class"])
    # proportional allocation with a floor of 3 per stratum, grey/excl/dj strata doubled
    w = df.groupby("stratum").size()
    boost = w.index.to_series().str.contains(r"\|g\||\|x\||vinyl|composer|generic").map({True: 2.0, False: 1.0})
    alloc = ((w * boost) / (w * boost).sum() * n).round().clip(lower=3).astype(int)
    alloc = pd.concat([alloc, w], axis=1).min(axis=1).astype(int)
    parts = [df[df.stratum == s].sample(k, random_state=SEED) for s, k in alloc.items() if k > 0]
    smp = pd.concat(parts).sample(frac=1, random_state=SEED)
    REVIEW.mkdir(parents=True, exist_ok=True)
    smp[["event_id", "stratum", "fit_class", "fit_confidence"]].to_csv(OUT / "work" / "fit_sample.csv", index=False)
    print(len(smp), "sampled;", smp.fit_class.value_counts().to_dict())


def show_fit(path, i0, i1):
    c, ed, fm = ctx()
    smp = pd.read_csv(path).iloc[int(i0):int(i1)]
    for k, r in enumerate(smp.itertuples(), int(i0)):
        o = c.execute("""select o.source, o.title, o.genre_raw, o.category_raw, o.tags_raw, o.dj_evidence,
                                o.exclusion_signals, substr(o.description_excerpt,1,170) ex, v.name_raw venue
                         from lk l join o using(event_obs_id) left join ov v using(event_obs_id)
                         where l.event_id = ?""", [r.event_id]).df()
        p = c.execute("""select list(distinct k.name_raw)[1:5] from lk l join pk k on k.event_obs_id=l.event_obs_id
                         where l.event_id=?""", [r.event_id]).fetchone()[0]
        print(f"[{k}] {r.event_id} fit={r.fit_class}({r.fit_confidence:.2f}) venue={o.venue.dropna().unique()[:2].tolist()}"
              f" perf={p}")
        for x in o.head(3).itertuples():
            meta = " ".join(f"{a}={getattr(x, a)}" for a in ("genre_raw", "category_raw", "tags_raw")
                            if isinstance(getattr(x, a), str))[:140]
            ex = f" | {x.ex}" if isinstance(x.ex, str) else ""
            print(f"    {x.source}: {x.title} | {meta} | dj={x.dj_evidence} excl={x.exclusion_signals}{ex}"[:420])





HARD = {"name": 75, "performers": 50, "start": 40, "venue_name": 30, "ticket_url": 30, "price": 25,
        "age_policy": 15, "status": 15, "doors": 10, "info_url": 10}


def hard_sample():
    fd = pd.read_parquet(OUT / "display_fields.parquet")
    parts = []
    for f, n in HARD.items():
        x = fd[fd.field == f]
        hard = x[(x.alternatives_n > 0) | x.confidence.between(0.55, 0.95)]
        parts.append(hard.sample(min(n, len(hard)), random_state=SEED))
    s = pd.concat(parts).reset_index(drop=True)
    s[["event_id", "field", "display_value", "confidence", "show"]].to_csv(OUT / "work" / "hard_sample.csv", index=False)
    print(len(s), s.field.value_counts().to_dict())


def show_hard(path, i0, i1):
    c, ed, fm = ctx()
    fd = pd.read_parquet(OUT / "display_fields.parquet")
    s = pd.read_csv(path).iloc[int(i0):int(i1)]
    for k, r in enumerate(s.itertuples(), int(i0)):
        row = fd[(fd.event_id == r.event_id) & (fd.field == r.field)].iloc[0]
        col = {"name": "title", "start": "start_local", "doors": "doors_local", "venue_name": "v.name_raw",
               "price": "coalesce(price_text, price_min::varchar||'-'||price_max::varchar)",
               "age_policy": "o.age_policy", "status": "status_raw", "ticket_url": "ticket_url",
               "info_url": "source_url", "performers": "title"}[r.field]
        raw = c.execute(f"""select o.source, {col} from lk l join o using(event_obs_id) left join ov v using(event_obs_id)
                            where l.event_id=?""", [r.event_id]).fetchall()
        raw = "; ".join(f"{a}={str(b)[:70]}" for a, b in raw[:5])
        print(f"[{k}] {r.field} conf={row.confidence:.2f} show={row.show} -> {str(row.display_value)[:90]!r} "
              f"alts={row.alternatives[:120]} | {row.reason[:90]} || {raw[:330]}")


if __name__ == "__main__":
    a = sys.argv[1:]
    {"fit_sample": lambda: fit_sample(), "show_fit": lambda: show_fit(*a[1:4]), "hard_sample": hard_sample,
     "show_hard": lambda: show_hard(*a[1:4])}[a[0]]()
