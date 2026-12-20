"""Runs of nights: one show playing several nights at one venue (rules ED8, ES15, ES16 in docs/rules.md).

A run is found once and its evidence is shared: what is confidently known about one night (name, performers, venue,
and, when the confident nights all agree, start, doors, price, age) is used for the other nights of the same run.
Each night must still be stated by a source itself: a date is never made up, and "sold out" never moves between nights.

Two kinds of group:
  run        the same page lists every night, or the same title plays the venue with at most 3 days between nights
  recurring  the same title comes back further apart (a weekly residency): only its shared page is used, not its details
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from datetime import date

import pandas as pd

from musicmap.eventdedupe.cluster import series_key
from musicmap.eventdedupe.norm import canon_url, unwrap
from musicmap.eventdisplay import linkinfo as LI
from musicmap.eventdisplay.common import SELLERS, VENUE_SITE
from musicmap.eventdisplay.text import clean_venue, key

MAX_GAP = 3                                   # days between two nights of a run
ALWAYS = ("name", "performers", "venue_name")  # carried from any confident night that agrees
IF_AGREED = ("start", "doors", "price", "age_policy")  # carried only when 2+ confident nights agree and none differs
CARRIED = 0.9                                 # a carried value never claims more than this
# a seller address that names one performance; on several nights it can only be right for one of them
ONE_NIGHT_RX = re.compile(r"(performanceid=|/event/|/events/|/e/)", re.I)


def page_of(u) -> str | None:
    if not isinstance(u, str) or not u.startswith("http"):
        return None
    k = canon_url(unwrap(u.strip()))
    return k if k and not LI.GENERIC_PATH.match(LI.path_of(k)) else None


def title_key(t) -> str:
    return series_key(key(t)) if isinstance(t, str) else ""


class Pages:
    """Which nights and which shows each address is given for, over all listings."""

    def __init__(self, obs: pd.DataFrame):
        self.nights, self.titles, self.listed = defaultdict(set), defaultdict(set), defaultdict(set)
        for r in obs.itertuples():
            for col in ("ticket_url", "source_url"):
                k = page_of(getattr(r, col))
                if not k:
                    continue
                self.nights[k].add(r.date)
                self.titles[k].add(title_key(r.title))
                # the venue's own calendar names this page for this night, or the ticket seller's own listing is the page
                # (Resident Advisor lists many shows it does not sell)
                if r.source in VENUE_SITE or (r.source in SELLERS - {"resident_advisor"} and col == "source_url"):
                    self.listed[k].add(r.event_id)

    def shared(self, k) -> bool:
        return len(self.nights.get(k, ())) > 1

    def is_calendar(self, k) -> bool:
        """A page given for three or more different shows is a listing page, not a page for one show."""
        return len(self.titles.get(k, ())) >= 3

    def lists(self, k, event_id) -> bool:
        return event_id in self.listed.get(k, ()) and not self.is_calendar(k)

    def wrong_night(self, u, k) -> bool:
        """A one-performance seller address given for several nights: right for one of them at most."""
        return self.shared(k) and LI.tier(u) == "seller" and bool(ONE_NIGHT_RX.search(u))


def groups(obs: pd.DataFrame, nights: dict[str, str], pages: Pages) -> list[dict]:
    """[{kind, events}] over events on 2+ nights. `nights`: event_id -> date."""
    parent = {e: e for e in nights}

    def f(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    by_page, by_title = defaultdict(set), defaultdict(set)
    for r in obs.itertuples():
        if r.event_id not in parent or not nights[r.event_id]:
            continue
        v = key(clean_venue(r.venue_raw) or "") if isinstance(r.venue_raw, str) else ""
        t = title_key(r.title)
        if v and len(t) >= 4:
            by_title[(v, t)].add(r.event_id)
            for col in ("ticket_url", "source_url"):
                k = page_of(getattr(r, col))
                if k and pages.shared(k) and not pages.is_calendar(k):
                    by_page[(v, t, k)].add(r.event_id)
    out, paged = [], set()
    for (v, t, k), es in by_page.items():
        if len({nights[e] for e in es}) > 1:
            es = sorted(es)
            for e in es[1:]:
                parent[f(e)] = f(es[0])
            paged |= set(es)
    for es in by_title.values():        # consecutive nights, gaps of up to MAX_GAP days
        s = sorted(es, key=lambda e: (nights[e], e))
        for a, b in zip(s, s[1:]):
            if (date.fromisoformat(nights[b]) - date.fromisoformat(nights[a])).days <= MAX_GAP:
                parent[f(b)] = f(a)
    g = defaultdict(list)
    for e in parent:
        g[f(e)].append(e)
    for es in g.values():
        ns = sorted({nights[e] for e in es if nights[e]})
        if len(ns) < 2:
            continue
        gap = max((date.fromisoformat(b) - date.fromisoformat(a)).days for a, b in zip(ns, ns[1:]))
        out.append({"kind": "run" if gap <= MAX_GAP else "recurring", "events": sorted(es), "nights": ns,
                    "paged": bool(paged & set(es))})
    return out


def _same(field: str, a, b) -> bool:
    if field == "venue_name":
        return key(clean_venue(str(a)) or str(a)) == key(clean_venue(str(b)) or str(b))
    return key(str(a)) == key(str(b))


def _clock(v) -> str:
    """Time of day of a start / doors value ('2026-12-16T19:00' -> '19:00')."""
    return str(v)[-5:]


def carry(recs: dict[str, dict], grps: list[dict], thr: dict) -> list[dict]:
    """Fill or lift low-confidence fields of a run's nights from its confident nights, in place.
    recs: event_id -> {'rec': {field: record}, 'night': date}. Returns one log row per value carried."""
    log = []
    for g in grps:
        if g["kind"] != "run":
            continue
        es = [e for e in g["events"] if e in recs]
        for f in ALWAYS + IF_AGREED:
            good = [(e, recs[e]["rec"][f]) for e in es if recs[e]["rec"].get(f)
                    and recs[e]["rec"][f]["confidence"] >= thr.get(f, 0.8)
                    and recs[e]["rec"][f].get("display_value") not in (None, "") and not recs[e]["rec"][f].get("carried_from")]
            if not good:
                continue
            val = (lambda r: _clock(r["value"])) if f in ("start", "doors") else (lambda r: key(str(r["display_value"])))
            kinds = Counter(val(r) for _, r in good)
            if f in IF_AGREED and (len(kinds) > 1 or len({recs[e]["night"] for e, _ in good}) < 2):
                continue        # the nights differ, or only one night says so: nothing to carry
            if len(kinds) > 1 and f != "venue_name":
                continue
            if f == "performers" and not g["paged"]:
                # a shared title proves the same act only when the act is in it ("Jam Session" has a new host each night)
                lead = key(re.split(r" · ", str(good[0][1]["display_value"]))[0])
                if not lead or any(lead not in key(str((recs[e]["rec"].get("name") or {}).get("display_value") or ""))
                                   for e in es):
                    continue
            donor_e, donor = max(good, key=lambda x: x[1]["confidence"])
            for e in es:
                r = recs[e]["rec"].get(f)
                if any(e == x for x, _ in good):
                    continue
                if r and (r.get("tier") == "conflict" or "conflict" in (r.get("reason") or "")):
                    continue    # this night's own sources disagree: that is not settled by another night
                if r and r.get("display_value") not in (None, ""):
                    own = val(r) if f in ("start", "doors") else None
                    if (own != val(donor)) if own is not None else not _same(f, r["display_value"], donor["display_value"]):
                        continue    # says something else about this night: kept as it is
                new = dict(donor)
                if f in ("start", "doors"):
                    d0, d1 = recs[donor_e]["night"], recs[e]["night"]
                    shift = (date.fromisoformat(d1) - date.fromisoformat(d0)).days
                    ts = pd.Timestamp(donor["value"]) + pd.Timedelta(days=shift)
                    new["value"] = ts.strftime("%Y-%m-%dT%H:%M")
                new.update(confidence=round(max(min(donor["confidence"], CARRIED if thr.get(f, .8) <= CARRIED else thr[f]),
                                                r["confidence"] if r else 0), 3),
                           method="run", reason=f"same run as {recs[donor_e]['night']} ({donor_e}), {len(good)} confident night(s)",
                           carried_from=donor_e)
                recs[e]["rec"][f] = new
                log.append({"event_id": e, "date": recs[e]["night"], "field": f, "value": str(new["display_value"])[:200],
                            "from_event": donor_e, "from_date": recs[donor_e]["night"],
                            "own_confidence": r["confidence"] if r else None, "nights": len(g["nights"])})
    return log
