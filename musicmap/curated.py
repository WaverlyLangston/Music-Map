"""Waverly's curated facts: what a person has checked outranks every automatic value.

Inputs (one reviewed decision per row; columns `id, action, …, reason, evidence, decided, by`), all in data/curated/:

  venues.csv            applied by musicmap.venuefix (merge, relink_obs, successor, set_status, set_field, add, vetted)
  events.csv            event_id, action, field, value      applied in place after every event display build
                          set     show `value` for `field` (a column of event_display: name, performers, date, start,
                                  doors, end, venue_name, room, ticket_url, info_url, price, age_policy, status)
                          hide    never display this event
                          show    display this event although a rule held it back (a person checked that it takes place)
                          vetted  a person checked this event's shown values
  performers.csv        performer_id, action, field, value  applied wherever performer display values are read
                          set     show `value` for `field` (display_name or a <site>_url column)
                          hide    never show this performer's card
                          vetted  a person checked this performer
  aliases.csv           venue_id, name, kind, action        read by the linking stage's rooms/aliases ledger
                          add     `name` is a room or alias of the venue (counts as confirmed at once)
                          reject  `name` is not (never confirmed, whatever the ledger counts)
  source_venue_ids.csv  pid, venue_id, action               read with the event-source venue id ledger
                          confirm the event site's venue id `pid` (platform:id) is this venue (highly certain)
                          reject  never use this id for this venue

    python -m musicmap.curated events      # after python -m musicmap.eventdisplay.build (eventdisplay_all.sh)
    python -m musicmap.curated check       # validate every file (ids exist, actions known)
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CUR = ROOT / "data/curated"
EVD = ROOT / "data/eventdisplay/event_display.parquet"

ACTIONS = {"events": {"set", "hide", "show", "vetted"}, "performers": {"set", "hide", "vetted"},
           "aliases": {"add", "reject"}, "source_venue_ids": {"confirm", "reject"},
           "venues": {"merge", "relink_obs", "successor", "set_status", "set_field", "vetted", "add"}}


def read(name: str) -> pd.DataFrame:
    p = CUR / f"{name}.csv"
    if not p.exists():
        return pd.DataFrame(columns=["id", "action"])
    d = pd.read_csv(p, dtype=str).fillna("")
    d["action"] = d.action.str.strip().str.lower()
    bad = set(d.action) - ACTIONS[name]
    if bad:
        raise ValueError(f"data/curated/{name}.csv: unknown action(s) {sorted(bad)}")
    return d


def _value(col: pd.Series, v: str):
    if pd.api.types.is_bool_dtype(col):
        return v.lower() in ("1", "true", "yes")
    if pd.api.types.is_numeric_dtype(col):
        return float(v) if v else None
    return v or None


# ------------------------------------------------------------------------ events --
def apply_events() -> int:
    """In place on data/eventdisplay/event_display.parquet (rebuilt from scratch by every display build)."""
    C = read("events")
    E = pd.read_parquet(EVD)
    E["vetted"] = False
    E["curated"] = None
    for c in C.itertuples(index=False):
        j = E.event_id == c.event_id
        if not j.any():
            print(f"[curated] {c.id}: event {c.event_id} not in this build (kept for later runs)")
            continue
        if c.action == "set":
            if c.field not in E or c.field.startswith(("conf_", "displayable")):
                raise ValueError(f"{c.id}: field {c.field!r} can't be set")
            E.loc[j, c.field] = _value(E[c.field], c.value)
            if f"conf_{c.field}" in E:
                E.loc[j, f"conf_{c.field}"] = 1.0
        elif c.action == "hide":
            E.loc[j, "displayable"] = False
            E.loc[j, "not_displayable_reasons"] = '["curated_hide"]'
        elif c.action == "show":
            need = E.loc[j, ["name", "performers", "date", "venue_name"]].isna().any(axis=1)
            if need.any():
                raise ValueError(f"{c.id}: {c.event_id} can't be shown without a name, performers, date and venue")
            E.loc[j, "displayable"], E.loc[j, "not_displayable_reasons"] = True, "[]"
        elif c.action == "vetted":
            E.loc[j, "vetted"] = True
        E.loc[j, "curated"] = E.loc[j, "curated"].fillna("").map(lambda x: ",".join(filter(None, [x, c.id])))
    E.to_parquet(EVD, index=False)
    print(f"[curated] events: {len(C)} rows applied")
    return len(C)


# -------------------------------------------------------------------- performers --
def apply_performers(P: pd.DataFrame) -> pd.DataFrame:
    """Overrides on a performer_display frame at read time (the stored display values stay untouched, so the
    performer display stage's incremental merge never mistakes a curated value for its own)."""
    C = read("performers")
    P = P.copy()
    P["vetted"] = False
    for c in C.itertuples(index=False):
        j = P.performer_id == c.performer_id
        if c.action == "set":
            if c.field not in P:
                raise ValueError(f"{c.id}: field {c.field!r} not in performer_display")
            P.loc[j, c.field] = c.value or None
        elif c.action == "hide":
            P.loc[j, "display_ok"] = False
        elif c.action == "vetted":
            P.loc[j, "vetted"] = True
    return P


# ---------------------------------------------------------------- aliases / ids --
def aliases() -> tuple[pd.DataFrame, set]:
    """(added [venue_id, name_norm, kind], rejected {(venue_id, name_norm)}) with names normalised like the ledger."""
    from .dedupe import norm as N
    C = read("aliases")
    if C.empty:
        return pd.DataFrame(columns=["venue_id", "name_norm", "name", "kind"]), set()
    C["name_norm"] = C.name.map(N.norm_name)
    add = C[C.action == "add"][["venue_id", "name_norm", "name", "kind"]]
    rej = set(zip(C[C.action == "reject"].venue_id, C[C.action == "reject"].name_norm))
    return add, rej


def source_venue_ids() -> pd.DataFrame:
    C = read("source_venue_ids")
    return C[["pid", "venue_id", "action"]] if not C.empty else pd.DataFrame(columns=["pid", "venue_id", "action"])


# ------------------------------------------------------------------------- check --
def check() -> None:
    V = set(pd.read_parquet(ROOT / "data/dedupe/venues.parquet", columns=["venue_id"]).venue_id)
    E = set(pd.read_parquet(EVD, columns=["event_id"]).event_id)
    P = set(pd.read_parquet(ROOT / "data/performerdisplay/performer_display.parquet", columns=["performer_id"]).performer_id)
    for name, col, ids in (("venues", "venue_id", V), ("events", "event_id", E), ("performers", "performer_id", P),
                           ("aliases", "venue_id", V), ("source_venue_ids", "venue_id", V)):
        d = read(name)
        if d.empty:
            print(f"{name}: 0 rows")
            continue
        miss = d[~d[col].isin(ids)]
        dup = d.id[d.id.duplicated()].tolist()
        print(f"{name}: {len(d)} rows; unknown {col}: {len(miss)}{' ' + str(miss.id.tolist()) if len(miss) else ''}"
              f"{'; duplicate ids ' + str(dup) if dup else ''}")


if __name__ == "__main__":
    {"events": apply_events, "check": check}[(sys.argv[1:] or ["check"])[0]]()
