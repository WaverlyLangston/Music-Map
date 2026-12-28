"""Keep what the earlier venue build had right (VC1-VC4). Runs inside `display build`, before `venuefix`,
against the display table that build replaces. By hand: python -m musicmap.display.carry <earlier venue_display.parquet>

Re-reading 500,000 records also brings noise: a confident venue can fall under a threshold because one more vague record
joined it, or be called closed over a stray note, while nothing about it changed (2026-12-28: five venues on the live map,
one of them listing 55 upcoming shows on its own calendar).
  VC1  a shown name, address (with its pin), phone or website stays unless the new build shows a value it trusts at least as
       much. A newly shown, better supported value replaces it.
  VC2  a venue that was displayable (name and address shown) stays a music venue and stays in the display table.
  VC3  a venue with upcoming shows is open: its accepted reader lists some, or two or more listing sites do.
       A closed venue without upcoming shows stays closed; VC1 and VC2 never reopen one.
  VC4  the word "closed" somewhere in a web page or article does not close a venue that was not closed before; it goes to the
       review list. Lapsed licences and "permanently closed" records still do.
Every change is listed in data/display/review/carried.csv.
"""
from __future__ import annotations

import glob
import re
import shutil
import sys
import tempfile
from pathlib import Path

import pandas as pd

from .. import window

ROOT = Path(__file__).resolve().parents[2]
DISP, DED = ROOT / "data/display/venue_display.parquet", ROOT / "data/dedupe/venues.parquet"
FIELDS = {"name": ["name"], "address": ["address", "lat", "lon", "borough"], "phone": ["phone"], "website": ["website"]}


NOTE_ONLY = r"(?:(?:wikipedia|venue_sites): closed/RIP note(?:; )?)+"


def with_shows(evidence: pd.Series, own: set[str]) -> set[str]:
    n = evidence.fillna("").map(lambda s: len(set(re.findall(r"(\w+) lists events", s))))
    return own | set(n.index[n >= 2])


def own_readers() -> set[str]:
    """Venues whose accepted reader found upcoming shows in its latest run (rooms have their own venue ids in the rows)."""
    from ..venuesite.emit import accepted_venues
    ok, out = accepted_venues(), set()
    for f in glob.glob(str(ROOT / "data/venuesites/observations/v_*.parquet")):
        if Path(f).stem in ok:
            d = pd.read_parquet(f, columns=["run_id", "fetched_at", "date", "venue_id"])
            if len(d):
                d = d[d.run_id == d.sort_values("fetched_at").run_id.iloc[-1]]
                out |= set(d.venue_id[d.date.astype(str) >= window.START.isoformat()].dropna())
    return out


def carry(new: pd.DataFrame, old: pd.DataFrame, ded: pd.DataFrame, shows: set[str]):
    """new, old: venue_display; ded: dedupe venues, all indexed by venue_id. Returns (display, dedupe, log)."""
    new, ded, log = new.copy(), ded.copy(), []
    old = old[(old.status != "merged") & old.index.isin(ded.index) & old.name.notna() & old.address.notna()] \
        if "name" in old.columns else old
    miss = [v for v in old.index if v not in new.index]
    if miss:
        add = old.loc[miss].copy(); add["status"] = ded.status.reindex(miss)
        new = pd.concat([new, add])
        ded.loc[miss, "music_candidate"] = True
        log += [(v, "VC2", "music venue", None, old.at[v, "name"]) for v in miss]
    both = [v for v in old.index if v not in set(miss)]
    for f, cols in FIELDS.items():
        c = f + "_confidence"
        o, n = old.loc[both], new.loc[both]
        keep = o[f].notna() & (n[f].isna() | ((o[f] != n[f]) & (n[c].fillna(0) < o[c].fillna(0))))
        if f == "address":
            keep &= ~n.address_withheld.fillna(False).astype(bool)
        ids = list(keep.index[keep])
        log += [(v, "VC1", f, n.at[v, f], o.at[v, f]) for v in ids]
        for k in [*cols, c]:
            new.loc[ids, k] = old.loc[ids, k]
    for v in old.index:      # VC4
        ev = str(ded.at[v, "status_evidence"] or "")
        if ded.at[v, "status"] == "closed" and old.at[v, "status"] != "closed" and re.fullmatch(NOTE_ONLY, ev):
            log.append((v, "VC4", "closed on a text note only", ev, old.at[v, "status"]))
            ded.at[v, "status"] = new.at[v, "status"] = old.at[v, "status"]
    live = [v for v in shows if v in new.index and v in ded.index and ded.at[v, "status"] != "merged"]
    for v in live:
        if ded.at[v, "status"] == "closed" or new.at[v, "possibly_closed"] == True:  # noqa: E712
            log.append((v, "VC3", "open", ded.at[v, "status_evidence"], "upcoming shows listed"))
            ded.at[v, "status"] = new.at[v, "status"] = "open"
            new.at[v, "possibly_closed"] = False
    return new, ded, pd.DataFrame(log, columns=["venue_id", "rule", "field", "new_build", "kept"])


def stash() -> str | None:
    if not DISP.exists():
        return None
    out = Path(tempfile.mkdtemp()) / "prior.parquet"
    shutil.copy(DISP, out)
    return str(out)


def run(prior: str | None):
    if not prior:
        return
    N, O = (pd.read_parquet(p).set_index("venue_id") for p in (DISP, prior))
    D = pd.read_parquet(DED).set_index("venue_id")
    order = N.columns.tolist()
    n, d, log = carry(N, O, D, with_shows(D.status_evidence, own_readers()))
    n[order].reset_index().to_parquet(DISP, index=False)
    d.reset_index().to_parquet(DED, index=False)
    (ROOT / "data/display/review").mkdir(exist_ok=True, parents=True)
    log.assign(name=log.venue_id.map(n["name"])).to_csv(ROOT / "data/display/review/carried.csv", index=False)
    print("carried:", log.groupby(["rule", "field"]).size().to_dict())


if __name__ == "__main__":
    run(sys.argv[1])
