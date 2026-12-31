"""L1b (2026-12-31): a "festival parent" that is really one show goes on the map as that show.

The matching step labels an event a festival when its title carries a festival's name ("... (Winter Jazzfest)") or when a
listing runs over two dates, which every night past midnight does. Parents are never mapped, because their performances are.
But when no performance stands for it, the show was simply lost (39 events on 2026-12-31: Alan Walker at Terminal 5,
early sets at Smoke). Here such a parent becomes a performance again, unless it is a container:

  - its title is a pass, a marathon or a set of talks, or its "start" is an early-morning leftover of a longer listing
  - other shown listings that night at the venue cover it: timed acts with their own, smaller bills
  - a shown listing within an hour is the same show; then that one stays and takes the fuller bill
Listings of single acts with no time that belong to it give way to it.
"""
from __future__ import annotations

import json
import re

import pandas as pd

from .text import key
from .title_rules import GROUP_RX, _same_venue, _start_order

CONTAINER_RX = re.compile(r"\b(?:pass(?:es)?|marathon|talks|package|season|subscription)\b", re.I)
FEST_NAME_RX = re.compile(r"\bfest(?:ival)?\b|\bconcert series$|^talks$", re.I)       # the event, not somebody playing at it
NEAR = 60       # minutes


def acts(s) -> list[str]:
    return [x.strip() for x in str(s).split(" · ") if x.strip()] if isinstance(s, str) else []


def _k(a: str) -> str:
    return key(GROUP_RX.sub("", re.sub(r"^the\s+", "", a, flags=re.I)))


def same(a: str, b: str) -> bool:
    x, y = _k(a), _k(b)
    return bool(x and y) and (x == y or (min(len(x), len(y)) >= 6 and (x in y or y in x)))


def shares(a: list[str], b: list[str]) -> int:
    return sum(any(same(x, y) for y in b) for x in a)


def merged_bill(own: list[str], fuller: list[str]) -> list[str]:
    """The fuller bill, plus acts only the first one names ("Wadada Leo Smith/Sylvie Courvoisier" is two acts)."""
    mine = [p.strip() for a in own for p in re.split(r"\s*/\s*", a) if p.strip()]
    return fuller + [a for a in mine if not any(same(a, b) for b in fuller)]


def minutes(s) -> int | None:
    m = _start_order(s) if isinstance(s, str) else 9999
    return None if m == 9999 else m


def promote(ed: pd.DataFrame) -> pd.DataFrame:
    """Changes ed in place (event_kind, displayable, performers); returns what was done, one row per event."""
    log = []
    shown = ed[ed.displayable]
    by_night = {d: g for d, g in shown[shown.event_kind.eq("performance")].groupby("date")}
    for r in shown[shown.event_kind.eq("parent_festival")].sort_values("n_sources", ascending=False).itertuples():
        def note(did, other=None):
            log.append(dict(event_id=r.event_id, date=r.date, start=r.start, venue=r.venue_name, name=r.name, performers=r.performers, did=did, other=other))
        t = minutes(r.start)
        mine = [a for a in acts(r.performers) if not FEST_NAME_RX.search(a)]
        if CONTAINER_RX.search(str(r.name or "")):
            note("left off: a pass, marathon or series")
            continue
        if t is None or not mine or 240 <= t < 480:
            note("left off: no usable start or no performers")
            continue
        g = by_night.get(r.date)
        near_by = [o for o in g.itertuples() if _same_venue(o.venue_name, r.venue_name) and ed.at[o.Index, "displayable"]] if g is not None else []
        twin = next((o for o in near_by if minutes(o.start) is not None and abs(minutes(o.start) - t) <= NEAR
                     and (shares(acts(o.performers), mine) or key(str(o.name or "")) == key(str(r.name or "")))), None)
        if twin is not None:
            theirs = acts(ed.at[twin.Index, "performers"])
            full = merged_bill(theirs, mine)
            if len(full) > len(theirs) and shares(theirs, mine):
                ed.at[twin.Index, "performers"] = " · ".join(full)
            note("same show already shown; it keeps the fuller bill", twin.event_id)
            continue
        parts = [o for o in near_by if minutes(o.start) is not None and acts(o.performers)
                 and shares(acts(o.performers), mine) and len(acts(o.performers)) < len(mine)]
        if len(parts) >= 2:
            note("left off: its acts have their own listings")
            continue
        for o in near_by:
            if minutes(o.start) is None and acts(o.performers) and shares(acts(o.performers), mine) == len(acts(o.performers)):
                ed.at[o.Index, "displayable"] = False
                ed.at[o.Index, "not_displayable_reasons"] = json.dumps([f"part_of:{r.event_id}"])
        ed.at[r.Index, "event_kind"] = "performance"
        ed.at[r.Index, "performers"] = " · ".join(mine)
        note("put on the map as one show")
        by_night[r.date] = pd.concat([g, ed.loc[[r.Index]]]) if g is not None else ed.loc[[r.Index]]
    return pd.DataFrame(log, columns=["event_id", "date", "start", "venue", "name", "performers", "did", "other"])


def clock_minutes(times_text) -> list[int]:
    """'6, 8 & 10 pm' -> [1080, 1200, 1320]"""
    out, ap = [], None
    for h, m, a in reversed(re.findall(r"(\d{1,2})(?::(\d\d))?\s*([ap]m)?", str(times_text))):
        ap = a or ap
        if ap:
            out.append((int(h) % 12 + (12 if ap == "pm" else 0)) * 60 + int(m or 0))
    return out[::-1]


def trim_set_times(ed: pd.DataFrame) -> int:
    """One listing gives all of a night's set times and the later sets are shows of their own too: then each keeps its own time."""
    n, shown = 0, ed[ed.displayable & ed.event_kind.eq("performance")]
    nights = {d: g for d, g in shown.groupby("date")}
    for r in shown[shown.times_text.notna()].itertuples():
        mine = acts(r.performers)
        own = {minutes(o.start) for o in nights[r.date].itertuples() if o.Index != r.Index and _same_venue(o.venue_name, r.venue_name)
               and shares(acts(o.performers), mine)}
        later = [t for t in clock_minutes(r.times_text) if t != minutes(r.start)]
        if later and all(t in own for t in later):
            ed.at[r.Index, "times_text"] = None
            n += 1
    return n
