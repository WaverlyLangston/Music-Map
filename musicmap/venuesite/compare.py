"""Compare each collector's current window with its December 2026 behaviour, by script (no fetching, no agent).

  python -m musicmap.venuesite.compare            -> data/venuesites/window_compare.csv and a printed table

December = the latest observation of each December slot under the newest December config; current = the latest run for
config/window.json. Compared per venue id: events a week over the dates the site lists, the share of distinct shows with
each field, title shapes December never had, the furthest date listed, and the two latest runs (accept.stability).
A flag means "look here", not "wrong": a site that lists little yet, or changed its programme, also trips it.
"""
from __future__ import annotations

import re
from datetime import date

import pandas as pd
import yaml

from . import accept
from .emit import accepted_collectors, accepted_venues
from .tagging import untagged
from .settings import CONFIG, DATA, WINDOW_END, WINDOW_START

BASE = ("2026-12-01", "2026-12-31")
FILL = {"start": "start_local", "doors": "doors_local", "price": None, "performers": "performers",
        "ticket": "ticket_url", "event_type": "event_type"}
DROP = 0.20          # flag a field whose share falls by more than this ...
MIN_ROWS = 8         # ... when both windows have at least this many rows
NEW_SHAPE = 0.25     # flag when this share of rows has a title shape December never had
THIN = 0.5           # flag when events a week fall below this share of December's


def shape(title) -> str:
    """The title's format, not its words: which of the parts a parser relies on are present."""
    t = str(title or "")
    parts = [("time", r"\d{1,2}(:\d\d)?\s*([ap]\.?m|&\s*\d)"), ("date", r"\b\d{1,2}/\d{1,2}\b|\b(jan|feb|dec|nov)[a-z]*\.? \d"),
             ("price", r"\$\s*\d"), ("with", r"\bw/|\bwith\b|\bfeat"), ("colon", r":\s"), ("dash", r"\s[-–—|]\s"), ("comma", r","),
             ("amp", r"\s[&+x]\s|//| / "), ("paren", r"[(\[]"), ("presents", r"\bpresent"), ("quote", r"[\"“”]")]
    return "+".join(n for n, rx in parts if re.search(rx, t, re.I)) or "plain"


def _fill(O: pd.DataFrame) -> dict:
    out = {}
    for k, c in FILL.items():
        if k == "price":
            s = O.price_min.notna() | (O.free == True) | O.price_raw.notna()  # noqa: E712
        else:
            s = O[c].notna() if c in O else pd.Series(False, index=O.index)
        out[k] = round(float(s.mean()), 2) if len(O) else None
    return out


def _weekly(O: pd.DataFrame, lo: str, hi: str) -> float | None:
    if O.empty:
        return 0.0
    n = (pd.Timestamp(min(hi, O.date.max())) - pd.Timestamp(lo)).days + 1
    return round(7 * len(O) / max(n, 7), 1)


def _shows(O: pd.DataFrame) -> pd.DataFrame:
    """One row per distinct title: a 40-set residency counts once in field shares and title shapes."""
    return O.drop_duplicates("title") if len(O) else O


def load(cid: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    O = pd.read_parquet(DATA / "observations" / f"{cid}.parquet")
    O = O[(O.in_window == True) & ~O.extras.fillna("").str.contains('"check_only": true')].copy()  # noqa: E712
    O = untagged(O).copy()
    O["date"] = O.date.astype(str).str[:10]
    O = O.sort_values("fetched_at")
    B = O[O.date.between(*BASE)]
    if len(B):
        B = B[B.config_version.astype(str) == str(B.config_version.iloc[-1])]
        B = B.drop_duplicates(["venue_id", "room", "date", "start_local"], keep="last")
    C = O[O.date.between(WINDOW_START.isoformat(), WINDOW_END.isoformat())]
    if len(C):
        C = C[C.run_id == C.run_id.iloc[-1]]
    return B, C


def run() -> pd.DataFrame:
    ok, rows = accepted_venues(), []
    for cid in accepted_collectors():
        name = yaml.safe_load((CONFIG / f"{cid}.yaml").read_text()).get("name")
        B, C = load(cid)
        st = accept.stability(cid) if len(C) else {}
        for vid in sorted(set(B.venue_id) | set(C.venue_id) | ({cid} & ok)):
            if vid not in ok:
                continue
            b, c = B[B.venue_id == vid], C[C.venue_id == vid]
            sb, sc = _shows(b), _shows(c)
            fb, fc = _fill(sb), _fill(sc)
            wb, wc = _weekly(b, *BASE), _weekly(c, WINDOW_START.isoformat(), WINDOW_END.isoformat())
            flags = []
            if c.empty:
                flags.append("no events")
            elif wb and wc < THIN * wb:
                flags.append(f"thin {wb}->{wc} a week")
            elif wb and len(b) >= MIN_ROWS and wc > 2 * wb:
                flags.append(f"many {wb}->{wc} a week")
            if len(sb) >= MIN_ROWS and len(sc) >= MIN_ROWS:
                flags += [f"{k} {fb[k]:.0%}->{fc[k]:.0%}" for k in FILL if k != "event_type" and fb[k] - fc[k] > DROP]
            tb, tc = sb.title_raw.fillna(sb.title).map(shape), sc.title_raw.fillna(sc.title).map(shape)
            new = tc[~tc.isin(set(tb))]
            if len(sc) >= 4 and len(new) / len(sc) >= NEW_SHAPE:
                flags.append(f"new title shapes {len(new)}/{len(sc)}: {', '.join(new.value_counts().index[:3])}")
            if st.get("slots_stable") is False:
                flags.append(f"unstable slots {st['share']:.0%}")
            if st.get("fields_changed"):
                flags.append("changed between runs: " + ", ".join(f"{k} {v['n']}" for k, v in st["fields_changed"].items()))
            rows.append({"venue_id": vid, "collector": cid, "name": name, "dec_rows": len(b), "rows": len(c),
                         "last_date": c.date.max() if len(c) else None, "dec_week": wb, "week": wc,
                         **{f"dec_{k}": v for k, v in fb.items()}, **fc,
                         "runs_compared": " / ".join(map(str, st.get("runs") or [])) or None, "flags": "; ".join(flags)})
    T = pd.DataFrame(rows)
    T.to_csv(DATA / "window_compare.csv", index=False)
    return T


if __name__ == "__main__":
    T = run()
    pd.set_option("display.width", 250, "display.max_colwidth", 110)
    print(f"{date.today()}  window {WINDOW_START}..{WINDOW_END}  venues {len(T)}  flagged {int((T['flags'] != '').sum())}")
    print(T[["name", "venue_id", "dec_rows", "rows", "last_date", "dec_week", "week", "flags"]].to_string(index=False))
