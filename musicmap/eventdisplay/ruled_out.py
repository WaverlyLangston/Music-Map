"""Keep a record of every event judged not to belong on the map, with the wording that led there.

A reference only: nothing reads it back. Later it can show which titles, categories and words the ruled-out events share,
to improve the filters (Waverly, 2026-12-16). One file per window, data/events/ruled_out/<window>.csv; an event a site
has since removed keeps its row. `decision`: 'ruled out' (fit class out) or 'leaning out' (unlikely_fit, for a named reason).
Descriptions stay in the private repo (joined by description_hash); short matched excerpts are here.

  python -m musicmap.eventdisplay.ruled_out [--root <checkout of another commit> --window 2026-12]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

OUT = Path(__file__).resolve().parents[2] / "data/events/ruled_out"


def _join(s, n=6):
    return " | ".join(dict.fromkeys(str(x).strip() for x in s if isinstance(x, str) and x.strip() not in ("", "[]")))[:600]


def _excerpts(s):
    out = []
    for x in s:
        try:
            out += [d if isinstance(d, str) else ": ".join(str(d[k]) for k in ("kind", "signal", "match", "excerpt") if d.get(k))
                    for d in json.loads(x)]
        except (TypeError, ValueError, AttributeError):
            continue
    return _join(out)


def record(root: Path) -> pd.DataFrame:
    fit = pd.read_parquet(root / "data/eventdisplay/map_fit.parquet")
    fit = fit[(fit.fit_class == "out") | ((fit.fit_class == "unlikely_fit") & ~fit.fit_category.isin(["other", None, ""])
                                         & fit.fit_category.notna())]
    disp = pd.read_parquet(root / "data/eventdisplay/event_display.parquet").set_index("event_id")
    links = pd.read_parquet(root / "data/eventdedupe/links.parquet", columns=["event_obs_id", "event_id"])
    links = links[links.event_id.isin(fit.event_id)]
    cols = ["event_obs_id", "source", "source_url", "title", "genre_raw", "tags_raw", "category_raw", "description_hash",
            "exclusion_signals"]
    obs = pd.concat([pd.read_parquet(f).reindex(columns=cols) for f in
                     sorted((root / "data/events/observations/events").glob("*.parquet"))])
    g = links.merge(obs, on="event_obs_id").groupby("event_id")
    rows = []
    for r in fit.itertuples():
        if r.event_id not in disp.index:
            continue
        d, o = disp.loc[r.event_id], g.get_group(r.event_id) if r.event_id in g.groups else obs.iloc[0:0]
        rows.append({"event_id": r.event_id, "date": str(d.date)[:10], "venue": d.venue_name, "event_name": d["name"],
                     "performers": d.performers, "titles": _join(o.title),
                     "decision": "ruled out" if r.fit_class == "out" else "leaning out", "category": r.fit_category,
                     "reasons": r.fit_reasons, "method": r.method, "confidence": r.fit_confidence,
                     "genres": _join(o.genre_raw), "tags": _join(o.tags_raw), "source_categories": _join(o.category_raw),
                     "matched_wording": _excerpts(o.exclusion_signals), "sources": _join(o.source),
                     "source_urls": _join(o.source_url), "description_hashes": _join(o.description_hash)})
    return pd.DataFrame(rows)


def main() -> None:
    from musicmap import window
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=OUT.parents[2])
    ap.add_argument("--window", default=None)
    a = ap.parse_args()
    fn = OUT / f"{a.window or window.label()}.csv"
    new = record(a.root)
    if fn.exists():
        old = pd.read_csv(fn)
        known = set(pd.read_parquet(a.root / "data/eventdisplay/map_fit.parquet", columns=["event_id"]).event_id)
        new = pd.concat([new, old[~old.event_id.isin(known)]], ignore_index=True)   # re-judged events follow the new verdict
    fn.parent.mkdir(parents=True, exist_ok=True)
    new.sort_values(["category", "date", "event_id"]).to_csv(fn, index=False)
    print(f"{fn.name}: {len(new)} events; " + ", ".join(f"{k} {v}" for k, v in new.category.value_counts().items()))


if __name__ == "__main__":
    main()
