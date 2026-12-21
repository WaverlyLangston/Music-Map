"""Coverage by target genre family (genre round): shows and venue-nights on the map per family, and the share of
the top 5 venues, for the current core events vs an earlier version of them.

  python -m musicmap.venuesite.genre_coverage [<git rev for 'before'>]   -> docs/venuesites/genre-coverage.md (appends)

A show counts toward every target family its venue is in (genre_rank's targeting labels, accepted venues included),
so family totals overlap. Venue-nights = distinct (venue, date).
"""
from __future__ import annotations

import io
import subprocess
import sys
from datetime import date
from pathlib import Path

import pandas as pd

from . import genre_rank

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/venuesites/genre-coverage.md"
CORE = "data/core/events.parquet"


def _events(rev: str | None) -> pd.DataFrame:
    if rev is None:
        return pd.read_parquet(ROOT / CORE)
    raw = subprocess.run(["git", "-C", str(ROOT), "show", f"{rev}:{CORE}"], capture_output=True, check=True).stdout
    return pd.read_parquet(io.BytesIO(raw))


def table(E: pd.DataFrame, fam: pd.DataFrame) -> pd.DataFrame:
    E = E[E.venue_id.notna()]
    rows = []
    for t, g in fam.groupby("target"):
        x = E[E.venue_id.isin(set(g.venue_id))]
        rows.append({"family": t, "shows": len(x), "venue_nights": x[["venue_id", "date"]].drop_duplicates().shape[0],
                     "venues": x.venue_id.nunique()})
    rows.append({"family": "all", "shows": len(E), "venue_nights": E[["venue_id", "date"]].drop_duplicates().shape[0],
                 "venues": E.venue_id.nunique()})
    return pd.DataFrame(rows)


def top5(E: pd.DataFrame) -> tuple[float, float]:
    E = E[E.venue_id.notna()]
    top = E.venue_id.value_counts().head(5).index
    vn = E[["venue_id", "date"]].drop_duplicates()
    return (round(100 * E.venue_id.isin(top).mean(), 1),
            round(100 * vn.venue_id.isin(vn.venue_id.value_counts().head(5).index).mean(), 1))


def main(argv: list[str]) -> None:
    before_rev = argv[0] if argv else None
    fam = genre_rank.build(include_accepted=True)[["target", "venue_id"]].drop_duplicates()
    after = _events(None)
    a = table(after, fam)
    lines = [f"\n## {date.today().isoformat()} — {argv[1] if len(argv) > 1 else 'coverage'}\n"]
    if before_rev:
        b = table(_events(before_rev), fam).set_index("family")
        a = a.set_index("family")
        a.columns = [f"{c}_after" for c in a.columns]
        m = b.add_suffix("_before").join(a, how="outer").fillna(0).astype(int).reset_index()
        lines.append(f"Before = `{CORE}` at `{before_rev}`; after = this rebuild. Families overlap.\n")
        lines.append("| family | shows before | shows after | venue-nights before | venue-nights after |\n|---|---|---|---|---|")
        for r in m.itertuples():
            lines.append(f"| {r.family} | {r.shows_before} | {r.shows_after} | {r.venue_nights_before} | {r.venue_nights_after} |")
        sb, vb = top5(_events(before_rev))
    else:
        lines.append("| family | shows | venue-nights | venues |\n|---|---|---|---|")
        for r in a.itertuples():
            lines.append(f"| {r.family} | {r.shows} | {r.venue_nights} | {r.venues} |")
        sb = vb = None
    sa, va = top5(after)
    lines.append(f"\nTop-5 venues' share: events {sa}% (before {sb}%), venue-nights {va}% (before {vb}%).\n")
    if not OUT.exists():
        OUT.write_text("# Coverage by target genre family (genre round)\n\nMade by `python -m musicmap.venuesite.genre_coverage`. "
                       "Family labels are targeting labels (genre_rank), not vetted genre.\n")
    with OUT.open("a") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main(sys.argv[1:])
