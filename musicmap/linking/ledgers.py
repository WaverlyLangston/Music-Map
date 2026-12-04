"""Accumulating ledgers of the linking stage (data/linking/ledger/). Each run adds observations; confidence grows with
independent events, as in the performer ledger: 1 single · 2 probable · 3 very likely · 4+ highly certain.

1. Venue ids from event sources  (id_observations.parquet -> venue_ids.parquet, docs/linking/id_accuracy.md)
   Observed only from high-confidence matches (mapped events). For every event-side venue id on a mapped event:
   which venue the event mapped to, and whether the venue dataset already carries that id for the same venue
   (`agree`), for another venue (`disagree`), or not at all (`unlinked`). An id seen with one venue on 4+ events and
   never with another is `highly_certain`; seen with two venues it is `conflict` (an umbrella label, never trusted).
   match.py: a highly-certain id from an earlier run weighs more than an unseen id; an id the venue dataset doesn't
   carry becomes a platform signal for its venue once highly certain; conflict ids never count.

2. Venue relations — rooms and aliases  (relation_observations.parquet -> venue_relations.parquet)
   From confident events whose own sources place them at a confirmed venue by address (or that mapped there) while a
   source names the venue differently: (venue, other name) observed on that event's date and time. Same 1–4 tiers by
   distinct events. A name also used by another venue, or that is another eligible venue's own name, is `conflict`.
   Confirmed = 4+ distinct events named so by 2+ different sources (one source repeating its own label, like DoNYC's
   "Smalls Jazz Club" for three rooms, never confirms). Confirmed relations become extra names of their venue in prep.py (name signal, and the
   "event name differs from shown name" check accepts them). Relations never feed the id ledger.

Entries written by today's run are not evidence for today's run (both ledgers are read with first_seen < today).
"""
from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

import pandas as pd

from ..dedupe import norm as N
from . import prep as P

ROOT = Path(__file__).resolve().parents[2]
LED = ROOT / "data/linking/ledger"
DOCS = ROOT / "docs/linking"
TODAY = date.today().isoformat()
TIERS = {1: "single", 2: "probable", 3: "very_likely"}


def tier(n: int) -> str:
    return TIERS.get(n, "highly_certain") if n >= 1 else "none"


def _append(path: Path, new: pd.DataFrame, key: list[str]) -> pd.DataFrame:
    if path.exists():
        old = pd.read_parquet(path)
        new = pd.concat([old, new], ignore_index=True)
    new = new.drop_duplicates(key, keep="first")          # keep first_seen of an observation
    new.to_parquet(path, index=False)
    return new


# ------------------------------------------------------------------------ venue ids --
def observe_ids(eo, D, K) -> pd.DataFrame:
    m = D[D.decision == "match"][["event_id", "venue_id"]]
    vk = K[K.kind == "pid"].groupby("key").venue_id.agg(set).to_dict()
    ev = pd.read_parquet(P.WORK / "events.parquet").set_index("event_id")
    rows = []
    eo = eo[eo.event_id.isin(m.event_id)]
    mv = dict(zip(m.event_id, m.venue_id))
    for o in eo.itertuples(index=False):
        for pid in list(o.pids if o.pids is not None else []):
            v = mv[o.event_id]
            on_side = vk.get(pid, set())
            state = "unlinked" if not on_side else ("agree" if v in on_side else "disagree")
            rows.append(dict(pid=pid, platform=pid.split(":")[0], venue_id=v, event_id=o.event_id, source=o.source,
                             state=state, event_venue_name=o.name_raw, event_address=o.address_raw,
                             event_date=str(ev.loc[o.event_id].date) if o.event_id in ev.index else None,
                             first_seen=TODAY))
    obs = pd.DataFrame(rows, columns=["pid", "platform", "venue_id", "event_id", "source", "state",
                                      "event_venue_name", "event_address", "event_date", "first_seen"])
    LED.mkdir(parents=True, exist_ok=True)
    return _append(LED / "id_observations.parquet", obs, ["pid", "event_id"])


def summarize_ids(obs: pd.DataFrame) -> pd.DataFrame:
    out = []
    for pid, g in obs.groupby("pid"):
        vc = g.groupby("venue_id").event_id.nunique().sort_values(ascending=False)
        v, n = vc.index[0], int(vc.iloc[0])
        names = g.event_venue_name.dropna().map(N.norm_name)
        addrs = g.event_address.dropna().map(P.addr_key).dropna()
        n_dis = int((g.state == "disagree").sum())
        status = "conflict" if len(vc) > 1 or n_dis else ("highly_certain" if n >= 4 else tier(n))
        out.append(dict(pid=pid, platform=g.platform.iloc[0], venue_id=v, n_events=n, n_venues=len(vc),
                        n_agree=int((g.state == "agree").sum()), n_unlinked=int((g.state == "unlinked").sum()),
                        n_disagree=n_dis, tier=tier(n), status=status,
                        name_consistency=round(names.value_counts(normalize=True).iloc[0], 3) if len(names) else None,
                        address_consistency=round(addrs.value_counts(normalize=True).iloc[0], 3) if len(addrs) else None,
                        top_name=g.event_venue_name.dropna().mode().iat[0] if g.event_venue_name.notna().any() else None,
                        first_seen=g.first_seen.min(), last_seen=g.first_seen.max()))
    S = pd.DataFrame(out)
    S.to_parquet(LED / "venue_ids.parquet", index=False)
    return S


def id_report(S: pd.DataFrame, G: pd.DataFrame) -> None:
    """How often each matching method agrees on high-confidence matches (event-source ids vs address vs name)."""
    sig = G.signals.map(lambda s: {x["signal"] for x in json.loads(s)})
    n = len(G)
    lines = [f"# Event-source venue ids — accuracy ledger ({TODAY})", "",
             "Built only from high-confidence matches (mapped events). `agree`: the venue dataset already carries the id "
             "for the same venue; `unlinked`: the venue dataset doesn't carry it (confidence comes from matches alone); "
             "`disagree`: the venue dataset carries it for another venue. Tiers by distinct events: 1 single, 2 probable, "
             "3 very likely, 4+ highly certain; an id seen with two venues is `conflict` and never counts.", "",
             "## By platform", "", "| platform | ids | events | agree | unlinked | disagree | highly certain | conflict |",
             "|---|---|---|---|---|---|---|---|"]
    for p, g in S.groupby("platform"):
        lines.append(f"| {p} | {len(g)} | {int(g.n_events.sum())} | {int(g.n_agree.sum())} | {int(g.n_unlinked.sum())} | "
                     f"{int(g.n_disagree.sum())} | {int((g.status == 'highly_certain').sum())} | "
                     f"{int((g.status == 'conflict').sum())} |")
    lines += ["", f"## Which signals carried this run's {n} high-confidence matches", "",
              "| signal | share of mapped events |", "|---|---|"]
    for s_ in ["name", "location", "platform", "website", "phone", "ledger"]:
        lines.append(f"| {s_} | {sig.map(lambda x: s_ in x).mean():.1%} |")
    c = S[S.status == "conflict"]
    if len(c):
        lines += ["", "## Conflict ids (never used as a signal)", "", "| id | venues | events |", "|---|---|---|"]
        for r in c.itertuples(index=False):
            lines.append(f"| {r.pid} | {r.n_venues} | {r.n_events} |")
    (DOCS / "id_accuracy.md").write_text("\n".join(lines) + "\n")


def load_ids() -> pd.DataFrame:
    """venue_ids from earlier runs only (an id's confidence is never evidence for the run that observed it)."""
    p = LED / "id_observations.parquet"
    if not p.exists():
        return pd.DataFrame(columns=["pid", "venue_id", "status"])
    obs = pd.read_parquet(p)
    obs = obs[obs.first_seen < TODAY]
    return summarize_ids(obs) if len(obs) else pd.DataFrame(columns=["pid", "venue_id", "status"])


# ------------------------------------------------------------------- rooms / aliases --
def _usable(name_raw, n) -> bool:
    if not n or not isinstance(name_raw, str) or P.is_generic(n):
        return False
    if re.match(r"^\d", n) or "," in name_raw or n in P.BORO_NORM:      # addresses and "Brooklyn, NY" as names
        return False
    return True


def observe_relations(eo, D, S, K, V) -> pd.DataFrame:
    """(venue, other name) on confident events placed at a confirmed venue by address but named differently."""
    ev = pd.read_parquet(P.WORK / "events.parquet").set_index("event_id")
    names = K[K.kind.isin(["name", "name_loose"])].groupby("venue_id").key.agg(set).to_dict()
    elig = set(V.venue_id[V.eligible])
    target = {}
    for r in D[D.decision == "match"].itertuples(index=False):
        target[r.event_id] = (r.venue_id, "mapped")
    loc = S[S.eligible & S.strong.fillna("").str.contains("location") & (S.event_conflict.fillna("") == "")]
    for e, g in loc.sort_values("score", ascending=False).groupby("event_id"):
        if e not in target and len(g):
            target[e] = (g.iloc[0].venue_id, "address")
    rows = []
    for o in eo[eo.event_id.isin(target)].itertuples(index=False):
        v, how = target[o.event_id]
        cands = []
        if _usable(o.name_raw, o.name_base or o.name_n):
            cands.append((o.name_base or o.name_n, o.name_raw, "name"))
        if isinstance(o.room, str) and o.room and not P.is_generic(o.room):
            cands.append((o.room, o.room_raw or o.room, "room_field"))
        vn = names.get(v, set())
        for n, raw, basis in cands:
            if n in vn or P.loose(n) in vn:
                continue
            e = ev.loc[o.event_id] if o.event_id in ev.index else None
            rows.append(dict(venue_id=v, name_norm=n, name_raw=raw, basis=basis, placed_by=how,
                             event_id=o.event_id, source=o.source,
                             event_date=str(e.date) if e is not None else None,
                             event_start=str(e.start) if e is not None and "start" in e else None,
                             first_seen=TODAY))
    obs = pd.DataFrame(rows, columns=["venue_id", "name_norm", "name_raw", "basis", "placed_by", "event_id", "source",
                                      "event_date", "event_start", "first_seen"])
    LED.mkdir(parents=True, exist_ok=True)
    allobs = _append(LED / "relation_observations.parquet", obs, ["venue_id", "name_norm", "event_id"])
    summarize_relations(allobs, K, V, elig)
    return allobs


def summarize_relations(obs, K, V, elig) -> pd.DataFrame:
    # a name that is any other venue record's own name (eligible or not: "Jazz at Lincoln Center", "The Wood Shop")
    # is that venue's, not a room or alias of this one
    real = set(V.venue_id[V.entity_kind.isin(["business", "organization_only"]) | V.music_candidate])
    own = K[(K.kind == "name") & K.venue_id.isin(real)].groupby("key").venue_id.agg(set).to_dict()
    disp = V.set_index("venue_id").d_name
    out = []
    for (v, n), g in obs.groupby(["venue_id", "name_norm"]):
        k = g.event_id.nunique()
        other_venues = obs[(obs.name_norm == n) & (obs.venue_id != v)].venue_id.nunique()
        is_other_venue = bool(own.get(n, set()) - {v})
        base = N.split_room(disp.get(v) if isinstance(disp.get(v), str) else "")[0] or ""
        kind = "room" if (g.basis == "room_field").any() or (base and base in n) else "alias"
        ns = g.source.nunique()
        status = "conflict" if other_venues or is_other_venue else (
            "confirmed" if k >= 4 and ns >= 2 else "candidate")
        out.append(dict(venue_id=v, venue_name=disp.get(v), name_norm=n, name_raw=g.name_raw.mode().iat[0], kind=kind,
                        n_events=k, n_sources=g.source.nunique(), tier=tier(k), status=status,
                        conflict_reason=("another venue record's own name" if is_other_venue else
                                         "seen at another venue" if other_venues else None),
                        placed_by=",".join(sorted(set(g.placed_by))), first_seen=g.first_seen.min(),
                        last_seen=g.first_seen.max()))
    R = pd.DataFrame(out)
    R.to_parquet(LED / "venue_relations.parquet", index=False)
    return R


def confirmed_relations() -> pd.DataFrame:
    """confirmed rooms/aliases from earlier runs: (venue_id, name_norm)."""
    p = LED / "relation_observations.parquet"
    if not p.exists():
        return pd.DataFrame(columns=["venue_id", "name_norm"])
    obs = pd.read_parquet(p)
    obs = obs[obs.first_seen < TODAY]
    if obs.empty:
        return pd.DataFrame(columns=["venue_id", "name_norm"])
    rel = LED / "venue_relations.parquet"
    if not rel.exists():
        return pd.DataFrame(columns=["venue_id", "name_norm"])
    R = pd.read_parquet(rel)
    R = R[(R.status == "confirmed") & (R.first_seen < TODAY)]
    return R[["venue_id", "name_norm"]]
