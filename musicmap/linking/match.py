"""Linking stage 2: candidates, signals, hard constraints, scores and decisions.

Every (event, venue) pair that shares any key, or whose venue sits within 250 m of the event's own geocode with a
similar name, becomes a candidate. Signals are pooled over the event's venue observations (one per source listing):

  name      exact / loose / near normalized name or alias      (generic names never count)
  location  same BIN or same house number + street             (BIN and address count once together)
  platform  same DoNYC / Oh My Rockness / RA / Dice venue id
  website   same venue domain (multi-tenant hosts by path; domains shared by >=3 venues never count)
  phone     same number (numbers shared by >=3 venues never count)
  ledger    confirmed key in the link ledger from an earlier run (never on its own)

A pair is mapped only when >=2 independent signals agree, no hard constraint fires, the venue is eligible and no
other venue comes close (margin). Thresholds live in data/linking/thresholds.json (set from the in-session review).
"""
from __future__ import annotations

import json
import math
import re
from collections import defaultdict
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from ..dedupe import norm as N
from . import prep as P

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/linking"
WORK = OUT / "work"
THRESH = OUT / "thresholds.json"
PIN: dict = {}
IDS: dict = {}          # pid -> (venue_id, status) from the id ledger (earlier runs)
RELNAMES: dict = {}     # venue_id -> confirmed room/alias names (relation ledger, earlier runs)
VNAME: dict = {}
VLOC: dict = {}
LEDGER = OUT / "venue_link_ledger.parquet"

DEFAULT_T = {"min_signals": 2, "min_margin": 3.0, "distance_flag_m": 75, "near_name_sim": 0.88,
             "low_name_sim": 0.5, "spatial_m": 250, "zip_conflict_m": 400,
             "display_name_sim": 0.6, "event_conflict_m": 250}
W = {"name_exact": 3.0, "name_loose": 2.6, "name_near": 2.0, "name_generic": 0.5, "location": 3.0, "platform": 4.0,
     "website": 2.5, "phone": 2.5, "ledger": 1.0,
     "platform_certain_bonus": 1.5}     # an event-source venue id seen with this venue on 4+ earlier events


def near_name(a: str, b: str) -> bool:
    """near-exact: loose forms nearly identical, or one contained in the other covering >=60% of it
    ('kaufmann concert hall' ~ 'kaufmann concert hall 92ny'; not 'carnegie hall' ~ 'ines carnegie')."""
    from rapidfuzz import fuzz
    la, lb = P.loose(a), P.loose(b)
    if not la or not lb:
        return False
    if fuzz.ratio(la, lb) >= 88:
        return True
    sh, lo = sorted((la, lb), key=len)
    return len(sh) >= 5 and sh in lo and len(sh) / len(lo) >= 0.6


def thresholds() -> dict:
    t = dict(DEFAULT_T)
    if THRESH.exists():
        t.update(json.loads(THRESH.read_text()))
    return t


def hav(a1, o1, a2, o2):
    if any(x is None or (isinstance(x, float) and math.isnan(x)) for x in (a1, o1, a2, o2)):
        return None
    r = 6371000.0
    p1, p2 = math.radians(a1), math.radians(a2)
    dp, dl = p2 - p1, math.radians(o2 - o1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h))


# ------------------------------------------------------------------ candidates --
def candidates(con, t) -> pd.DataFrame:
    con.execute(f"create or replace view eo as select * from '{WORK}/ev_obs.parquet'")
    con.execute(f"create or replace view K as select * from '{WORK}/venue_keys.parquet'")
    con.execute(f"create or replace view V as select * from '{WORK}/venues.parquet'")
    con.execute("""create or replace temp table ek as
        select event_id, 'name' kind, name_base key from eo where name_base <> ''
        union select event_id, 'name', name_n from eo where name_n <> ''
        union select event_id, 'name_loose', name_loose from eo where length(name_loose) >= 3
        union select event_id, 'addr', addr_key from eo where addr_key is not null
        union select event_id, 'addr', addr_key_geo from eo where addr_key_geo is not null
        union select event_id, 'bin', bin from eo where bin is not null
        union select event_id, 'phone', phone from eo where phone is not null
        union select event_id, 'site', site from eo where site is not null
        union select event_id, 'pid', unnest(pids) from eo""")
    keyed = con.execute("""select distinct ek.event_id, K.venue_id from ek join K using(kind, key)""").df()
    # spatial: venues within spatial_m of any event coordinate (rough box, exact distance later)
    d = t["spatial_m"] / 111000
    spatial = con.execute(f"""
        with e as (select distinct event_id, lat, lon from eo where lat is not null),
             vv as (select venue_id, coalesce(d_lat, v_lat) la, coalesce(d_lon, v_lon) lo from V
                    where coalesce(d_lat, v_lat) is not null and (music_candidate or entity_kind = 'business'))
        select distinct e.event_id, vv.venue_id from e join vv
          on vv.la between e.lat - {d} and e.lat + {d} and vv.lo between e.lon - {d * 1.32} and e.lon + {d * 1.32}
    """).df()
    c = pd.concat([keyed.assign(via="key"), spatial.assign(via="near")]).groupby(
        ["event_id", "venue_id"]).via.agg(lambda s: "+".join(sorted(set(s)))).reset_index()
    return c


# ------------------------------------------------------------------ signals --
def load_ledger() -> pd.DataFrame:
    if LEDGER.exists():
        L = pd.read_parquet(LEDGER)
        # entries written by today's run are not evidence for today's run (no self-confirmation)
        from datetime import date
        return L[L.first_seen < date.today().isoformat()] if "first_seen" in L else L
    return pd.DataFrame(columns=["key", "venue_id", "status"])


def ev_side_key(o) -> str:
    """ledger key: platform venue id if any, else source + normalized name + normalized address."""
    pid = next((p for p in list(o["pids"] if o["pids"] is not None else []) if p.split(":")[0] in ("donyc", "omr", "ra", "dice", "ebv", "vs")), None)
    if pid:
        return pid
    return f"{o['source']}|{o['name_base'] or o['name_n']}|{o['addr_key'] or ''}"


def score_pairs(cands: pd.DataFrame, t) -> pd.DataFrame:
    eo = pd.read_parquet(WORK / "ev_obs.parquet")
    K = pd.read_parquet(WORK / "venue_keys.parquet")
    V = pd.read_parquet(WORK / "venues.parquet").set_index("venue_id")
    ev = pd.read_parquet(WORK / "events.parquet").set_index("event_id")
    vids = set(cands.venue_id)
    K = K[K.venue_id.isin(vids)]
    vkeys = defaultdict(lambda: defaultdict(dict))        # venue -> kind -> key -> [sources]
    for r in K.itertuples(index=False):
        vkeys[r.venue_id][r.kind].setdefault(r.key, set()).add(r.source)
    global IDS, RELNAMES
    from .ledgers import confirmed_relations, load_ids
    ids = load_ids()
    IDS = {r.pid: (r.venue_id, r.status) for r in ids.itertuples(index=False)}
    RELNAMES = confirmed_relations().groupby("venue_id").name_norm.agg(set).to_dict()
    eo["pids"] = eo.pids.map(lambda x: list(x) if x is not None else [])
    eo = eo.astype(object).where(eo.notna(), None)
    obs_by_ev = {e: g.to_dict("records") for e, g in eo.groupby("event_id")}
    led = load_ledger()
    led_ok = {(r.key, r.venue_id) for r in led.itertuples(index=False) if r.status == "confirmed"}
    led_rej = {(r.key, r.venue_id) for r in led.itertuples(index=False) if r.status == "rejected"}
    global ADDR_VENUES
    Ve = set(V.index[V.eligible])
    Ka = K[(K.kind == "addr") & K.venue_id.isin(Ve)]
    ADDR_VENUES = Ka.groupby("key").venue_id.agg(set).to_dict()
    ev_conflict = event_conflicts(obs_by_ev, t)
    out = []
    for r in cands.itertuples(index=False):
        e, v = r.event_id, r.venue_id
        vk = vkeys.get(v, {})
        vr = V.loc[v]
        obs = obs_by_ev.get(e, [])
        sig = {}            # signal -> (level, event_value, venue_value, source)
        name_best, name_sim_best, generic_only = None, 0.0, True
        vnames = list(vk.get("name", {}).keys())
        for o in obs:
            for en in {o["name_base"], o["name_n"]} - {"", None}:
                gen = P.is_generic(en)
                if en in vk.get("name", {}):
                    lvl, sim, vval = "exact", 1.0, en
                elif o["name_loose"] and o["name_loose"] in vk.get("name_loose", {}):
                    lvl, sim, vval = "loose", 0.97, o["name_loose"]
                else:
                    best = max(((N.name_sim(en, vn), vn) for vn in vnames), default=(0.0, None))
                    sim, vval = best
                    lvl = "near" if sim >= t["near_name_sim"] and vval and near_name(en, vval) else None
                name_sim_best = max(name_sim_best, sim)
                if lvl:
                    rank = {"exact": 3, "loose": 2, "near": 1}[lvl]
                    cur = sig.get("name")
                    if gen:
                        if not cur:
                            sig["name"] = ("generic", o["name_raw"], vval, o["source"])
                        continue
                    generic_only = False
                    if not cur or cur[0] == "generic" or rank > {"exact": 3, "loose": 2, "near": 1}[cur[0]]:
                        sig["name"] = (lvl, o["name_raw"], vval, o["source"])
            # location: stated address or BIN of a stated address only (coords alone are not identity)
            if o["bin"] and o["bin"] in vk.get("bin", {}):
                sig.setdefault("location", ("bin", o["bin"], o["bin"], o["source"]))
            for ak in (o["addr_key"], o["addr_key_geo"]):
                if ak and ak in vk.get("addr", {}):
                    if "location" not in sig or sig["location"][0] != "addr":
                        sig["location"] = ("addr", o["address_raw"] or ak, ak, o["source"])
            for p in o["pids"] or []:
                if p in vk.get("pid", {}) and IDS.get(p, ("", ""))[1] != "conflict":
                    hc = IDS.get(p) == (v, "highly_certain") or p.startswith("vs:")
                    if "platform" not in sig or hc:
                        sig["platform"] = ("pid_highly_certain" if hc else "pid", p, p, o["source"])
            if o["site"] and o["site"] in vk.get("site", {}):
                sig.setdefault("website", ("domain", o["website"], o["site"], o["source"]))
            if o["phone"] and o["phone"] in vk.get("phone", {}):
                sig.setdefault("phone", ("number", o["phone"], o["phone"], o["source"]))
            k = ev_side_key(o)
            if (k, v) in led_ok:
                sig.setdefault("ledger", ("confirmed", k, v, "ledger"))
            if (k, v) in led_rej:
                sig["ledger_rejected"] = ("rejected", k, v, "ledger")
        # a source naming a different, specific venue for this event (event dedupe may have merged two shows)
        dissent = []
        for o in obs:
            en = o["name_base"] or o["name_n"]
            if not en or o["generic"] or re.match(r"^\d", en) or en in P.BORO_NORM or "," in (o["name_raw"] or ""):
                continue
            if en in vk.get("name", {}) or (o["name_loose"] and o["name_loose"] in vk.get("name_loose", {})):
                continue
            if max((N.name_sim(en, vn) for vn in vnames), default=0.0) < t["low_name_sim"]:
                dissent.append(f"{o['source']}:{o['name_raw']}")
        strong = [s for s in ("name", "location", "platform", "website", "phone") if s in sig
                  and not (s == "name" and sig[s][0] == "generic")]
        dir_only = [x for x in strong if x != "name" and sig[x][3] == "nycjazzrecord_dir"]
        if len(dir_only) > 1:                 # one directory row = one signal, however many facts it carries
            strong = [x for x in strong if x not in dir_only] + ["directory"]
        # a ledger key built from the listing's own name (+ address) restates those facts: it adds a signal only when
        # the key is a platform venue id, which is independent of the name
        led_pid = "ledger" in sig and "|" not in str(sig["ledger"][1])
        n_strong = len(strong) + (1 if led_pid and strong else 0)
        score = sum(W["name_" + sig["name"][0]] if s == "name" else W[s] for s in sig if s in W or s == "name")
        if sig.get("platform", ("",))[0] == "pid_highly_certain":
            score += W["platform_certain_bonus"]
        # event geocode (geocode of a stated address first, then source coordinates)
        pts = [(o["lat"], o["lon"]) for o in obs if o["lat"] is not None and not (isinstance(o["lat"], float)
                                                                                  and math.isnan(o["lat"]))]
        geo_pts = [(o["lat"], o["lon"]) for o in obs if o["coord_basis"] == "geocode" and o["lat"] is not None
                   and not (isinstance(o["lat"], float) and math.isnan(o["lat"]))]
        use = geo_pts or pts
        elat = float(np.median([p[0] for p in use])) if use else None
        elon = float(np.median([p[1] for p in use])) if use else None
        plat = vr.d_lat if vr.d_lat == vr.d_lat else vr.v_lat
        plon = vr.d_lon if vr.d_lon == vr.d_lon else vr.v_lon
        dist = hav(elat, elon, plat, plon)
        # borough / ZIP constraint
        # borough only from observations that state an address (name-only listings default to Manhattan)
        eb = {o["borough"] for o in obs if o["borough"] and (o["has_stated_addr"] or o["zip"])
              and o["source"] != "nycjazzrecord_dir"}
        ez = {o["zip"] for o in obs if o["zip"]}
        vb = vr.borough_best if isinstance(vr.borough_best, str) else None
        vz = vr.zip_best if isinstance(vr.zip_best, str) else None
        cons = []
        if vb and eb and vb not in eb:
            cons.append(f"borough {'/'.join(sorted(eb))} vs {vb}")
        if vz and ez and vz not in ez and "location" not in sig and (dist is None or dist > t["zip_conflict_m"]):
            cons.append(f"zip {'/'.join(sorted(ez))} vs {vz}")
        if "ledger_rejected" in sig:
            cons.append("ledger rejected")
        dname = vr.d_name if isinstance(vr.d_name, str) else vr.v_name
        dn = N.split_room(dname)[0] or N.norm_name(dname) if isinstance(dname, str) else ""
        display_sim = max((1.0 if en == dn or en in RELNAMES.get(v, ()) else N.name_sim(en, dn) for o in obs
                           for en in {o["name_base"], o["name_n"]} - {"", None}), default=0.0)
        out.append(dict(
            event_id=e, venue_id=v, display_sim=round(display_sim, 3), name_dissent="; ".join(sorted(set(dissent))), event_conflict=ev_conflict.get(e, ""), via=r.via, n_signals=n_strong, strong=",".join(strong), score=round(score, 2),
            name_level=sig.get("name", (None,))[0], name_sim=round(name_sim_best, 3), generic_name=generic_only,
            distance_m=None if dist is None else round(dist, 1), event_lat=elat, event_lon=elon,
            constraints=";".join(cons), eligible=bool(vr.eligible), ineligible_reason=vr.ineligible_reason,
            signals=json.dumps([{"signal": s, "level": x[0], "event_value": str(x[1]) if x[1] is not None else None,
                                 "venue_value": str(x[2]) if x[2] is not None else None, "source": x[3]}
                                for s, x in sig.items()])))
    return pd.DataFrame(out)


def same_place_dup(best, rv) -> bool:
    """An ineligible record of the same place (room record, unpinned duplicate): same base name and it shares the
    best venue's location key. Not a rival; the eligible record carries the point."""
    a = VNAME.get(best.venue_id, "")
    b = VNAME.get(rv.venue_id, "")
    return bool(a) and a == b and VLOC.get(best.venue_id, set()) & VLOC.get(rv.venue_id, set()) != set()


ADDR_VENUES: dict = {}


def same_venue_addr(a, b) -> bool:
    """both addresses belong to one venue record (its current and a previous address after a move)."""
    va = set().union(*(ADDR_VENUES.get(k, set()) for k in (a["addr_key"], a["addr_key_geo"]) if k))
    vb = set().union(*(ADDR_VENUES.get(k, set()) for k in (b["addr_key"], b["addr_key_geo"]) if k))
    return bool(va & vb)


def near_number(a, b) -> bool:
    """same street, house numbers within 4 (one building with several numbers: 1158/1160 Broadway)."""
    if not a or not b:
        return False
    ha, _, sa = a.partition(" ")
    hb, _, sb = b.partition(" ")
    return sa == sb and ha.isdigit() and hb.isdigit() and abs(int(ha) - int(hb)) <= 4


def lone_bad_address(groups: list[list[dict]]) -> bool:
    """L7: two or more sources place the show at one address, and each other address comes from a single source that
    gives the venue the same name: that source has the address wrong, not the venue (Brooklyn Paper prints Brooklyn Steel
    in Salem, Illinois)."""
    nm = lambda o: re.sub(r"[^a-z0-9]+", "", re.sub(r"\b(nyc|new york|brooklyn, ny|the)\b", "", str(o.get("name_raw") or "").lower()))
    g = sorted(groups, key=lambda x: len({o["source"] for o in x}), reverse=True)
    names = {nm(o) for o in g[0]} - {""}
    return len({o["source"] for o in g[0]}) >= 2 and all(
        len({o["source"] for o in x}) == 1 and {nm(o) for o in x} <= names for x in g[1:]) and bool(names)


def event_conflicts(obs_by_ev, t) -> dict:
    """Events whose own sources state two different places: observations are joined when they share an address key
    or BIN or sit within event_conflict_m of each other; more than one group = the sources disagree (the event dedupe
    may have merged two shows, or a source lists the wrong venue)."""
    out = {}
    for e, obs in obs_by_ev.items():
        L = [o for o in obs if o["addr_key"] or o["bin"]]
        if len(L) < 2:
            continue
        par = list(range(len(L)))

        def f(i):
            while par[i] != i:
                par[i] = par[par[i]]
                i = par[i]
            return i
        for i in range(len(L)):
            for j in range(i + 1, len(L)):
                a, b = L[i], L[j]
                d = hav(a["lat"], a["lon"], b["lat"], b["lon"])
                if same_venue_addr(a, b) or near_number(a["addr_key"], b["addr_key"]) or \
                        (a["addr_key"] and a["addr_key"] in (b["addr_key"], b["addr_key_geo"])) or \
                        (a["addr_key_geo"] and a["addr_key_geo"] in (b["addr_key"], b["addr_key_geo"])) or \
                        (a["bin"] and a["bin"] == b["bin"]) or (d is not None and d <= t["event_conflict_m"]):
                    par[f(i)] = f(j)
        groups = defaultdict(list)
        for i, o in enumerate(L):
            groups[f(i)].append(f"{o['source']}:{o['name_raw'] or ''} @ {o['address_raw']}")
        if len(groups) > 1 and not lone_bad_address([[L[i] for i in range(len(L)) if f(i) == g] for g in groups]):
            out[e] = " | ".join("; ".join(sorted(set(g))[:2]) for g in groups.values())[:300]
    return out


# ------------------------------------------------------------------ decisions --
def decide(S: pd.DataFrame, t) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Per event: best candidate, margin, decision. Returns (pair_decisions, event_decisions)."""
    ev = pd.read_parquet(WORK / "events.parquet")
    Vp = pd.read_parquet(WORK / "venues.parquet", columns=["venue_id", "d_lat", "d_lon", "v_lat", "v_lon"])
    global PIN, VNAME, VLOC
    Vn = pd.read_parquet(WORK / "venues.parquet", columns=["venue_id", "d_name", "v_name"])
    VNAME = {r.venue_id: (N.split_room(r.d_name if isinstance(r.d_name, str) else r.v_name)[0] or "")
             for r in Vn.itertuples(index=False) if isinstance(r.d_name, str) or isinstance(r.v_name, str)}
    Kl = pd.read_parquet(WORK / "venue_keys.parquet")
    Kl = Kl[Kl.kind.isin(["addr", "bin"]) & Kl.venue_id.isin(set(S.venue_id))]
    VLOC = Kl.groupby("venue_id").key.agg(set).to_dict()
    PIN = {r.venue_id: ((r.d_lat if r.d_lat == r.d_lat else r.v_lat), (r.d_lon if r.d_lon == r.d_lon else r.v_lon))
           for r in Vp.itertuples(index=False)}
    S = S.sort_values(["event_id", "n_signals", "score"], ascending=[True, False, False]).copy()
    S["rank"] = S.groupby("event_id").cumcount() + 1
    S["decision"] = "nonmatch"
    S["reason"] = ""
    rows = []
    # VS3 (2026-12-16): the venue an accepted venue site itself names for the event. A second venue that only a listing
    # site names (DoNYC files Dizzy's shows under "Jazz at Lincoln Center") is then not a rival
    eo = pd.read_parquet(WORK / "ev_obs.parquet", columns=["event_id", "source", "source_venue_id"])
    own = eo[eo.source == "venue_site"].groupby("event_id").source_venue_id.agg(lambda s: set(s.dropna())).to_dict()
    groups = dict(tuple(S.groupby("event_id")))
    for e in ev.event_id:
        g = groups.get(e)
        if g is None or g.n_signals.max() == 0 and g.score.max() < 1:
            rows.append(dict(event_id=e, venue_id=None, decision="unmatched", unmatched_reason="no_candidate",
                             margin=None, detail="no venue shares a key or sits nearby"))
            continue
        g = g[(g.score > 0)]
        if g.empty:
            rows.append(dict(event_id=e, venue_id=None, decision="unmatched", unmatched_reason="no_candidate",
                             margin=None, detail="only nearby venues with unrelated names"))
            continue
        viable = g[g.constraints == ""]
        if viable.empty:
            top = g.iloc[0]
            if top.n_signals >= t["min_signals"]:
                rows.append(dict(event_id=e, venue_id=None, decision="unmatched", unmatched_reason="constraint_conflict",
                                 margin=None, detail=top.constraints))
                S.loc[top.name, ["decision", "reason"]] = ["review", top.constraints]
            else:
                rows.append(dict(event_id=e, venue_id=None, decision="unmatched",
                                 unmatched_reason="one_signal_only" if top.n_signals else "no_candidate", margin=None,
                                 detail=f"best has {top.strong or 'no'} only; {top.constraints}"))
                S.loc[top.name, "decision"] = "review"
            continue
        E, I = viable[viable.eligible], viable[~viable.eligible]
        bestE = E.iloc[0] if len(E) else None
        secE = E.iloc[1] if len(E) > 1 else None
        bestI = I.iloc[0] if len(I) else None
        ms = t["min_signals"]
        if bestE is None or bestE.n_signals < ms:
            if bestI is not None and bestI.n_signals >= ms and (bestE is None or bestI.score > bestE.score):
                if bestI.constraints:
                    rows.append(dict(event_id=e, venue_id=None, decision="unmatched",
                                     unmatched_reason="constraint_conflict", margin=None, detail=bestI.constraints))
                    S.loc[bestI.name, ["decision", "reason"]] = ["review", bestI.constraints]
                else:
                    rows.append(dict(event_id=e, venue_id=None, decision="unmatched",
                                     unmatched_reason="venue_ineligible", margin=None,
                                     detail=str(bestI.ineligible_reason)))
                    S.loc[bestI.name, ["decision", "reason"]] = ["review",
                                                                "venue_ineligible:" + str(bestI.ineligible_reason)]
                continue
            top = g.iloc[0]
            reason = "one_signal_only" if top.n_signals >= 1 else "no_candidate"
            rows.append(dict(event_id=e, venue_id=None, decision="unmatched", unmatched_reason=reason, margin=None,
                             detail=f"best has {top.strong or (top.name_level or 'no') + ' name'} only"))
            S.loc[top.name, "decision"] = "review"
            continue
        best = bestE
        idx = best.name
        if bestI is not None and same_place_dup(best, bestI):
            nxt = I[I.venue_id != bestI.venue_id]
            nxt = nxt[[not same_place_dup(best, x) for x in nxt.itertuples()]] if len(nxt) else nxt
            bestI = nxt.iloc[0] if len(nxt) else None
        rivals = [] if own.get(e) == {best.venue_id} else [x for x in (secE, bestI) if x is not None]
        margin = best.score - max((x.score for x in rivals), default=0.0)
        if best.constraints:
            rows.append(dict(event_id=e, venue_id=None, decision="unmatched", unmatched_reason="constraint_conflict",
                             margin=margin, detail=best.constraints))
            S.loc[idx, ["decision", "reason"]] = ["review", best.constraints]
            continue
        close = None
        for rv in rivals:
            if best.score - rv.score < t["min_margin"]:
                close = rv
                break
        if close is None and best.display_sim < 0.9:
            ex = E[(E.display_sim >= 0.999) & (E.n_signals >= ms) & (E.venue_id != best.venue_id)]
            if len(ex):
                close = ex.iloc[0]
        if close is not None:
            rows.append(dict(event_id=e, venue_id=None, decision="unmatched", unmatched_reason="ambiguous",
                             margin=margin, detail=f"next {close.venue_id} {close.strong} score {close.score}"))
            S.loc[[idx, close.name], "decision"] = "review"
            continue
        if best.event_conflict:
            rows.append(dict(event_id=e, venue_id=None, decision="unmatched", unmatched_reason="constraint_conflict",
                             margin=margin, detail="event sources disagree on venue: " + best.event_conflict))
            S.loc[idx, ["decision", "reason"]] = ["review", "event_sources_disagree"]
            continue
        # another eligible venue whose shown name is exactly what a source calls this event's venue, with its own
        # second signal, at a different place (Smalls vs Mezzrow 60 m apart) -> the sources disagree
        twin = None
        for rv in E[(E.venue_id != best.venue_id) & (E.display_sim >= 0.999) & (E.n_signals >= ms)
                    & E.strong.str.contains("location")].itertuples():
            d = hav(PIN.get(best.venue_id, (None, None))[0], PIN.get(best.venue_id, (None, None))[1],
                    PIN.get(rv.venue_id, (None, None))[0], PIN.get(rv.venue_id, (None, None))[1])
            if d is None or d > 25:
                twin = rv
                break
        if twin is not None:
            rows.append(dict(event_id=e, venue_id=None, decision="unmatched", unmatched_reason="constraint_conflict",
                             margin=margin, detail=f"sources name two venues: {twin.venue_id} ({twin.strong}) also "
                                                   f"matches by its shown name"))
            S.loc[[idx, twin.Index], ["decision", "reason"]] = ["review", "event_sources_disagree"]
            continue
        # VS3: the venue's own site names this venue and the address agrees; a listing site's other name (the parent
        # organisation: "Jazz at Lincoln Center" for Dizzy's) is not a disagreement about the place
        own_says = own.get(e) == {best.venue_id} and "location" in str(best.strong).split(",")
        if best.name_dissent and not own_says:
            rows.append(dict(event_id=e, venue_id=None, decision="unmatched", unmatched_reason="constraint_conflict",
                             margin=margin, detail="another source names a different venue: " + best.name_dissent))
            S.loc[idx, ["decision", "reason"]] = ["review", "event_sources_disagree"]
            continue
        if best.display_sim < t["display_name_sim"] and best.n_signals < 3:
            rows.append(dict(event_id=e, venue_id=None, decision="unmatched", unmatched_reason="constraint_conflict",
                             margin=margin, detail=f"event venue name differs from venue's shown name "
                                                   f"(sim {best.display_sim}); matched via alias with {best.strong}"))
            S.loc[idx, ["decision", "reason"]] = ["review", "display_name_mismatch"]
            continue
        # name disagrees strongly while other signals agree: renamed venue, outlet or wrong pin -> review
        if best.name_level is None and best.name_sim < t["low_name_sim"] and best.n_signals < 3:
            rows.append(dict(event_id=e, venue_id=None, decision="unmatched", unmatched_reason="constraint_conflict",
                             margin=margin, detail=f"names disagree (sim {best.name_sim}) with only {best.strong}"))
            S.loc[idx, "decision"] = "review"
            continue
        rows.append(dict(event_id=e, venue_id=best.venue_id, decision="match", unmatched_reason=None, margin=margin,
                         detail=best.strong))
        S.loc[idx, "decision"] = "match"
    D = pd.DataFrame(rows)
    D = sibling_check(D, ev)
    # keep pair decisions in step with the sibling rule
    demoted = set(D[(D.unmatched_reason == "sibling_disagreement")].event_id)
    S.loc[S.event_id.isin(demoted) & (S.decision == "match"), ["decision", "reason"]] = ["review",
                                                                                        "sibling_disagreement"]
    return S, D


def sibling_check(D: pd.DataFrame, ev: pd.DataFrame) -> pd.DataFrame:
    """Same-night siblings and children of one series must point to the same venue."""
    m = D.merge(ev[["event_id", "same_night_group", "series_id", "parent_id"]], on="event_id", how="left")
    bad = set()
    for col in ("same_night_group", "series_id"):
        x = m[m[col].notna() & (m.decision == "match")]
        for k, g in x.groupby(col):
            if g.venue_id.nunique() > 1:
                bad |= set(g.event_id)
    D = D.copy()
    sel = D.event_id.isin(bad)
    D.loc[sel, "detail"] = "siblings point to " + D.loc[sel, "venue_id"].astype(str)
    D.loc[sel, ["decision", "unmatched_reason"]] = ["unmatched", "sibling_disagreement"]
    D.loc[sel, "venue_id"] = None
    return D


def run(rescore: bool = True):
    t = thresholds()
    if not rescore and (WORK / "pairs_raw.parquet").exists():
        S = pd.read_parquet(WORK / "pairs_raw.parquet")
        S, D = decide(S, t)
        S.to_parquet(WORK / "pairs_scored.parquet", index=False)
        D.to_parquet(WORK / "event_decisions.parquet", index=False)
        print(D.decision.value_counts().to_string()); print(D.unmatched_reason.value_counts().to_string())
        return S, D
    con = duckdb.connect()
    c = candidates(con, t)
    S = score_pairs(c, t)
    S.to_parquet(WORK / "pairs_raw.parquet", index=False)
    S, D = decide(S, t)
    S.to_parquet(WORK / "pairs_scored.parquet", index=False)
    D.to_parquet(WORK / "event_decisions.parquet", index=False)
    print(f"candidates {len(c)}  events {len(D)}")
    print(D.decision.value_counts().to_string())
    print(D.unmatched_reason.value_counts().to_string())
    return S, D


if __name__ == "__main__":
    run()
