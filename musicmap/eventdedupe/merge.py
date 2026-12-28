"""Stage 9: merge clusters into events; relations; values with provenance; date/time conflicts; source reliability.

Outputs in data/eventdedupe/: events.parquet, event_values*.parquet, links.parquet, relations.parquet,
date_conflicts.parquet, registry.parquet; docs/events/2-dedupe/date-reliability.md.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections import Counter, defaultdict

import numpy as np
import pandas as pd

from .cluster import series_key, stable_id
from .perfkeys import UF
from .prep import OUT, ROOT, WORK, jl

SELLER_SOURCES = {"eb": {"eventbrite", "eventbrite_api"}, "dice": {"dice"}, "ra": {"resident_advisor"},
                  "hx": {"humanitix", "humanitix_events"}, "pf": {"partiful"}, "tw": {"ticketweb_events"}}
# fallback order for date/time when no seller page is in the cluster (replaced by measured reliability below)
DATE_RANK = ["dice", "ticketweb_events", "eventbrite_api", "eventbrite", "resident_advisor", "ohmyrockness", "songkick", "donyc", "jambase",
             "nycnoise", "salsavida", "nycjazzrecord", "brooklynpaper_events", "amny_events", "humanitix_events",
             "humanitix", "partiful", "clubfreetime", "classicalvoice", "allevents"]
TITLE_RANK = ["ohmyrockness", "dice", "ticketweb_events", "resident_advisor", "donyc", "eventbrite_api", "eventbrite", "songkick", "jambase",
              "nycnoise", "nycjazzrecord", "salsavida", "humanitix_events", "brooklynpaper_events", "amny_events",
              "partiful", "humanitix", "clubfreetime", "classicalvoice", "allevents"]
PERF_RANK = ["songkick", "resident_advisor", "dice", "donyc", "ohmyrockness", "jambase", "eventbrite", "nycnoise",
             "nycjazzrecord", "eventbrite_api", "brooklynpaper_events"]
VENUE_RANK = ["dice", "ticketweb_events", "resident_advisor", "ohmyrockness", "donyc", "songkick", "eventbrite_api", "eventbrite", "jambase",
              "nycnoise", "nycjazzrecord", "brooklynpaper_events", "amny_events", "salsavida", "humanitix_events",
              "humanitix", "partiful", "allevents", "clubfreetime", "classicalvoice"]
BILL: dict = {}
DJ_ORDER = {"vinyl": 3, "composer": 3, "generic": 2, "none": 1, None: 0}
SCOPE_ORDER = {"keep": 3, "borderline": 2, "drop": 1, None: 0}


def night_sources(o: pd.DataFrame, ev_of: dict) -> dict[str, set]:
    """event -> the sources that list it. Two events that share a source are two shows in that source's own words."""
    out: dict[str, set] = {}
    for ob, src in zip(o.obs_id, o.source):
        out.setdefault(ev_of[ob], set()).add(src)
    return out


def rank(order, s):
    return order.index(s) if s in order else len(order)


def hhmm(m):
    if m is None or m != m:
        return None
    m = int(m) % 1440
    return f"{m // 60:02d}:{m % 60:02d}"


def seller_of(row) -> str | None:
    """the platform that sells this observation's event, if the observation IS that platform's own page"""
    for k in row.plat:
        ns = k.split(":")[0]
        if ns in SELLER_SOURCES and row.source in SELLER_SOURCES[ns]:
            return ns
    return None


def classify_time_gap(a, b) -> str:
    d = abs(a - b)
    if abs(d - 720) <= 15:
        return "am_pm_swap"
    if abs(d - 300) <= 15 or abs(d - 240) <= 15:
        return "utc_offset"
    if d <= 120:
        return "doors_vs_show"
    return "other"


def build():
    recs = pd.read_parquet(WORK / "recs.parquet")
    cl = pd.read_parquet(WORK / "clusters.parquet")
    d = pd.read_parquet(WORK / "decided.parquet")
    relr = pd.read_parquet(WORK / "relations_raw.parquet")
    pk = pd.read_parquet(OUT / "performer_keys.parquet")
    o = recs.merge(cl[["obs_id", "event_id"]], on="obs_id")
    o["seller"] = o.apply(seller_of, axis=1).astype(object)
    o.loc[o.seller.isna(), "seller"] = None
    ev_of = dict(zip(o.obs_id, o.event_id))

    # ---------------------------------------------------------------- reliability vs seller pages --
    rel_rows = []
    for eid, g in o.groupby("event_id"):
        s = g[g.seller.notna()]
        if s.empty or len(g) < 2:
            continue
        ref = s.iloc[0]
        for r in g.itertuples(index=False):
            if r.obs_id == ref.obs_id or isinstance(r.seller, str):
                continue
            same_date = r.night == ref.night
            d_start = None
            if r.start_m == r.start_m and r.start_m is not None and ref.start_m == ref.start_m and same_date:
                d_start = r.start_m - ref.start_m
            d_alt = None
            if r.alt_m == r.alt_m and r.alt_m is not None and ref.start_m == ref.start_m and same_date:
                d_alt = r.alt_m - ref.start_m
            rel_rows.append(dict(source=r.source, seller=ref.source, same_date=same_date, d_start=d_start,
                                 d_alt=d_alt, ref_doors=ref.doors_m == ref.doors_m and ref.doors_m is not None))
    relt = pd.DataFrame(rel_rows)
    rel_summary = []
    if len(relt):
        for src, g in relt.groupby("source"):
            ds = g.d_start.dropna()
            rel_summary.append(dict(
                source=src, n=len(g), date_agree=g.same_date.mean(), n_time=len(ds),
                time_within_30=(ds.abs() <= 30).mean() if len(ds) else np.nan,
                median_offset_min=ds.median() if len(ds) else np.nan,
                share_earlier_60=(ds <= -45).mean() if len(ds) else np.nan,
                share_later_60=(ds >= 45).mean() if len(ds) else np.nan,
                alt_within_30=(g.d_alt.dropna().abs() <= 30).mean() if g.d_alt.notna().any() else np.nan))
    rel_summary = pd.DataFrame(rel_summary, columns=["source", "n", "date_agree", "n_time", "time_within_30",
                                                     "median_offset_min", "share_earlier_60", "share_later_60",
                                                     "alt_within_30"])
    rel_summary.to_parquet(WORK / "reliability.parquet", index=False)
    date_rel = {r.source: (r.date_agree if r.n >= 5 else 0.5) for r in rel_summary.itertuples()} if len(rel_summary) else {}

    def date_order(g):
        """seller page first, then measured date reliability, then the fallback rank"""
        return g.assign(_s=g.seller.isna(), _r=g.source.map(lambda s: -date_rel.get(s, 0.5)),
                        _k=g.source.map(lambda s: rank(DATE_RANK, s))).sort_values(["_s", "_r", "_k"])

    # ---------------------------------------------------------------- conflicts inside events --
    conf_rows = []
    for eid, g in o.groupby("event_id"):
        if len(g) < 2:
            continue
        gs = date_order(g)
        ref = gs.iloc[0]
        rows = gs.to_dict("records")
        for i in range(len(rows)):
            for j in range(i + 1, len(rows)):
                a, b = rows[i], rows[j]
                if a["night"] != b["night"]:
                    da = (pd.Timestamp(a["date"]) - pd.Timestamp(b["date"])).days
                    typ = "plus_minus_1_day" if abs(da) == 1 else "other_date"
                    if a["date"] and b["date"] and a["date"][5:7] != b["date"][5:7]:
                        typ = "month_day_swap"
                    sup = ref["night"] if isinstance(ref["seller"], str) else None
                    conf_rows.append(dict(event_id=eid, field="date", obs_a=a["obs_id"], obs_b=b["obs_id"],
                                          source_a=a["source"], source_b=b["source"], value_a=a["night"],
                                          value_b=b["night"], gap=float(da) * 1440, type=typ,
                                          seller=ref["source"] if isinstance(ref["seller"], str) else None,
                                          seller_supports=sup))
                    continue
                xa = [x for x in (a["start_m"], a["doors_m"]) if x == x and x is not None]
                xb = [x for x in (b["start_m"], b["doors_m"]) if x == x and x is not None]
                if not xa or not xb:
                    continue
                gp = min(abs(x - y) for x in xa for y in xb)
                alt = [x for x in (a["alt_m"], b["alt_m"]) if x == x and x is not None]
                if gp > 120 or (a["source"] == "clubfreetime" or b["source"] == "clubfreetime") and gp > 30:
                    typ = classify_time_gap(xa[0], xb[0])
                    if alt and (a["source"] == "clubfreetime" or b["source"] == "clubfreetime"):
                        typ = "utc_suffix_read_as_utc"
                    sup = None
                    if isinstance(ref["seller"], str):
                        sup = hhmm(ref["start_m"])
                    conf_rows.append(dict(event_id=eid, field="start", obs_a=a["obs_id"], obs_b=b["obs_id"],
                                          source_a=a["source"], source_b=b["source"], value_a=hhmm(xa[0]),
                                          value_b=hhmm(xb[0]), gap=float(gp), type=typ,
                                          seller=ref["source"] if isinstance(ref["seller"], str) else None, seller_supports=sup))
    # cross-event date-conflict candidates (rules flagged, not merged)
    oi = o.set_index("obs_id")
    night_srcs = night_sources(o, ev_of)
    for r in d[d.decision == "date_conflict"].itertuples(index=False):
        a, b = oi.loc[r.l], oi.loc[r.r]
        if a.night != b.night and night_srcs[ev_of[r.l]] & night_srcs[ev_of[r.r]]:
            continue        # ED9: one source lists both nights: a run of two shows, not a disagreement
        for e in dict.fromkeys((ev_of[r.l], ev_of[r.r])):      # ED9: flag the event on each side
            conf_rows.append(dict(event_id=e, field="date",
                                  obs_a=r.l, obs_b=r.r, source_a=a.source, source_b=b.source, value_a=a.night,
                                  value_b=b.night, gap=float((pd.Timestamp(a.night) - pd.Timestamp(b.night)).days * 1440),
                                  type="unmerged_candidate", seller=None, seller_supports=None))
    conf = pd.DataFrame(conf_rows)
    conf.to_parquet(OUT / "date_conflicts.parquet", index=False)

    # ---------------------------------------------------------------- relations --
    rel = []
    # siblings -> same_night_group
    uf = UF()
    for r in relr[relr.kind == "sibling"].itertuples(index=False):
        uf.u(r.a, r.b)
        rel.append(dict(from_event=r.a, to_event=r.b, relation="sibling", method=r.method, evidence=r.evidence))
    snight = {}
    for e in set(relr[relr.kind == "sibling"].a) | set(relr[relr.kind == "sibling"].b):
        snight[e] = stable_id("n_", uf.f(e))
    # multi-set listings: a NYC Jazz Record line with several set times covers its sibling sets
    ob = o.set_index("obs_id")
    for r in relr[relr.kind == "sibling"].itertuples(index=False):
        for x, y in ((r.l, r.r), (r.r, r.l)):
            st = list(ob.at[x, "set_times"])
            if len(st) >= 2 and ob.at[y, "start_m"] == ob.at[y, "start_m"] and any(
                    abs(t - ob.at[y, "start_m"]) <= 15 for t in st[1:]):
                rel.append(dict(from_event=ev_of[x], to_event=ev_of[y], relation="listing_covers", method="rule",
                                evidence=f"multi-set listing {ob.at[x, 'times_text']}"[:200], obs_id=x))
    # parent-child from pair decisions: parent = festival-titled / larger lineup / longer span
    parent_of = {}
    addon_ev = set()
    for r in relr[relr.kind == "parent_child"].itertuples(index=False):
        A, B = ob.loc[r.l], ob.loc[r.r]
        if (A.obs_kind == "addon") != (B.obs_kind == "addon"):
            p, c = (r.b, r.a) if A.obs_kind == "addon" else (r.a, r.b)
            if c not in parent_of:
                parent_of[c] = p
                addon_ev.add(c)
                rel.append(dict(from_event=p, to_event=c, relation="addon_of", method=r.method, evidence=r.evidence))
            continue
        sa = (A.obs_kind == "festival", A.multi_day, len(A.pnames))
        sb = (B.obs_kind == "festival", B.multi_day, len(B.pnames))
        p, c = (r.a, r.b) if sa >= sb else (r.b, r.a)
        parent_of[c] = p
        rel.append(dict(from_event=p, to_event=c, relation="parent_child", method=r.method, evidence=r.evidence))
    # festival listings: multi-day or festival-titled events with child performances at the same venue in range
    evg = o.groupby("event_id")
    fest = o[(o.obs_kind == "festival")].groupby("event_id").head(1)
    from .norm import title_tokens
    gen = {"festival", "fest", "jazz", "music", "series", "concert", "new", "york", "nyc", "annual", "winter", "holiday",
           "night", "day", "presents", "the", "and", "of", "showcase", "brooklyn", "manhattan", "live", "2026", "2027"}
    for r in fest.itertuples(index=False):
        g = evg.get_group(r.event_id)
        start = min(g.night)
        end = max([x[:10] for x in g.end_local.dropna()] + [max(g.night)])
        if r.multi_day:
            end = max(end, max(x[:10] for x in g.end_local.dropna()))
        name = [t for t in title_tokens(r.title_main.split(":")[0] if ":" in r.title_main else r.title_main)
                if t not in gen]
        if not name:
            continue
        lineup = set(k for ks in g.pkeys for k in ks)
        cand = o[(o.event_id != r.event_id) & (o.night >= start) & (o.night <= end) & (
            (o.vgroup == r.vgroup) | ((o.umbrella == r.umbrella) if isinstance(r.umbrella, str) else False))]
        for c in cand.itertuples(index=False):
            ct = set(c.title_toks)
            by_name = len(name) >= 1 and all(t in ct for t in name[:2])
            by_lineup = bool(lineup) and c.head_key in lineup and (r.multi_day or len(lineup) >= 3)
            if (by_name and (r.multi_day or len(lineup) >= 3 or len(c.pkeys) == 0 or c.obs_kind != "festival")) or by_lineup:
                if c.event_id in parent_of or ev_of[c.obs_id] == r.event_id:
                    continue
                # a child must itself be narrower: one night, smaller lineup
                if len(set(k for ks in evg.get_group(c.event_id).pkeys for k in ks)) >= max(3, len(lineup)) and not r.multi_day:
                    continue
                parent_of[c.event_id] = r.event_id
                rel.append(dict(from_event=r.event_id, to_event=c.event_id, relation="parent_child", method="rule",
                                evidence=("festival name in title" if by_name else "act in festival lineup")))
    parents = {p for c, p in parent_of.items() if c not in addon_ev}
    # series: Eventbrite series ids; one title at one venue on >= 3 nights; one act at one venue on >= 3 nights
    series_of = {}
    series_rows = {}
    ev1 = o.sort_values(["fetched_at"]).groupby("event_id").head(1).set_index("event_id")

    def add_series(key, events, how, title, venue):
        sid = stable_id("es_", key)
        for e in events:
            if e not in series_of and e not in parents:
                series_of[e] = sid
                rel.append(dict(from_event=sid, to_event=e, relation="series_member", method="rule", evidence=how))
        series_rows[sid] = dict(event_id=sid, title=title, venue=venue, how=how, n=len(events))

    for sid_eb, g in o[o.eb_series.notna()].groupby("eb_series"):
        es = sorted(set(g.event_id))
        if len(es) >= 2 and g.night.nunique() >= 2:
            add_series("eb:" + sid_eb, es, "Eventbrite series id", g.title.iloc[0], g.venue_name.iloc[0])
    o["skey"] = o.title_main.map(series_key)
    for (vg, sk), g in o[o.vgroup.notna() & (o.skey.str.len() >= 4)].groupby(["vgroup", "skey"]):
        es = sorted(set(g.event_id))
        if g.night.nunique() >= 3 and len(es) >= 3:
            add_series(f"t:{vg}:{sk}", es, "same title at one venue on 3+ nights", g.title.mode().iat[0],
                       g.venue_name.mode().iat[0] if g.venue_name.notna().any() else None)
    for (vg, hk), g in o[o.vgroup.notna() & o.head_key.notna()].groupby(["vgroup", "head_key"]):
        es = sorted(set(g.event_id))
        if g.night.nunique() >= 3 and len(es) >= 3:
            add_series(f"a:{vg}:{hk}", es, "same act at one venue on 3+ nights (residency)",
                       f"{g.head_name.mode().iat[0]} at {g.venue_name.mode().iat[0]}" if g.venue_name.notna().any()
                       else g.head_name.mode().iat[0], g.venue_name.mode().iat[0] if g.venue_name.notna().any() else None)
    relations = pd.DataFrame(rel)
    relations.to_parquet(OUT / "relations.parquet", index=False)

    # ---------------------------------------------------------------- unsure / claude flags --
    touched_unsure = set(ev_of[x] for x in d[d.decision == "unsure"].l) | set(ev_of[x] for x in d[d.decision == "unsure"].r)
    m = d[d.decision == "match"]
    same = m[[ev_of[a] == ev_of[b] for a, b in zip(m.l, m.r)]].copy()
    same["event_id"] = same.l.map(ev_of)
    same["pp"] = np.where(same.party.isin(["key", "link", "claude"]), 1.0, same.p_cal.fillna(1.0))
    minp = same.groupby("event_id").pp.min().to_dict()
    claude_ev = set(same[same.party == "claude"].event_id)
    obs_method = {}
    for r in same.sort_values("pp", ascending=False).itertuples(index=False):
        meth = {"model": "splink"}.get(r.party, r.party)
        for x in (r.l, r.r):
            if x not in obs_method or (r.party in ("key", "link") and obs_method[x][0] not in ("key", "link")):
                obs_method[x] = (meth, float(r.pp), str(r.dreason)[:200] if r.party not in ("link",) else
                                 ",".join(r.link_keys)[:200] if isinstance(r.link_keys, (list, np.ndarray)) else str(r.dreason)[:200])

    # ---------------------------------------------------------------- events + values --
    global BILL
    BILL = dict(pd.read_parquet(WORK / "perf.parquet", columns=["perf_obs_id", "billing_order"]).values)
    pk_by_obs = pk.groupby("event_obs_id")
    perf_all = {e: g for e, g in pk_by_obs}
    perf_rows = {e: g for e, g in pk[pk.link_basis != "ocr"].groupby("event_obs_id")}
    events, values = [], []
    conf_ev = set(conf[conf.event_id.notna()].event_id) if len(conf) else set()
    date_conf_ev = set(conf[(conf.field == "date") & conf.event_id.notna()].event_id) if len(conf) else set()
    time_conf_ev = set(conf[(conf.field == "start") & conf.event_id.notna()].event_id) if len(conf) else set()

    def addv(eid, field, rows, best=None):
        """rows: list of (value, value_norm, source, obs_id)"""
        agg = defaultdict(lambda: [None, set(), set()])
        for v, vn, s, oid in rows:
            if v is None or (isinstance(v, float) and v != v) or v == "":
                continue
            k = str(vn if vn is not None else v)
            agg[k][0] = agg[k][0] or v
            agg[k][1].add(s)
            agg[k][2].add(oid)
        for k, (v, ss, os_) in agg.items():
            values.append(dict(event_id=eid, field=field, value=str(v)[:500], value_norm=k[:500],
                               sources=sorted(ss), obs_ids=sorted(os_), n_sources=len(ss),
                               is_best=(best is not None and k == str(best))))

    for eid, g in o.groupby("event_id"):
        gd = date_order(g)
        top = gd.iloc[0]
        gt = g.assign(_k=g.source.map(lambda s: rank(TITLE_RANK, s))).sort_values("_k")
        gv = g.assign(_k=g.source.map(lambda s: rank(VENUE_RANK, s)), _n=g.venue_name.isna()).sort_values(["_n", "_k"])
        # performers from the best performer source with performers
        pr = [x for x in g.obs_id if x in perf_rows]
        perf_list = []
        if pr:
            best_obs = sorted(pr, key=lambda x: rank(PERF_RANK, ob.at[x, "source"]))[0]
            pp = perf_rows[best_obs].assign(_b=lambda x: x.perf_obs_id.map(BILL)).sort_values("_b")
            for r in pp.itertuples(index=False):
                perf_list.append(dict(name=r.name_raw, role=r.role, role_basis=r.role_basis, key=r.performer_key))
            head = next((p["name"] for p in perf_list if p["role"] == "headliner"), perf_list[0]["name"] if perf_list else None)
        else:
            head = None
        title = gt.title.dropna().iloc[0] if gt.title.notna().any() else None
        if isinstance(title, str) and gt.source.iloc[0] == "songkick":
            title = re.sub(r"\s+@\s+.*$", "", title)
        kind = "performance"
        if eid in parents or (g.multi_day.any() and (g.obs_kind == "festival").any()):
            kind = "parent_festival"
        elif eid in addon_ev or (g.obs_kind == "addon").all():
            kind = "listing_only"
        elif (g.obs_kind == "placeholder").all():
            kind = "listing_only"
        vkeys = sorted({k for ks in g.venue_keys for k in ks if not k.startswith("vn:")} |
                       {"bin:" + b for b in g.bin.dropna()})
        tix = sorted(set(g.ticket_url.dropna()))
        prices_min = g.price_min.dropna()
        prices_max = g.price_max.dropna()
        st = g.status.dropna().astype(str).str.lower()
        status = "cancelled" if st.str.contains("cancel").any() else ("postponed" if st.str.contains("postpon").any() else (
            "rescheduled" if st.str.contains("reschedul|moved").any() else (st.mode().iat[0] if len(st) else None)))
        if g.title.fillna("").str.contains(r"\[POSTPONED\]|POSTPONED|CANCELL?ED", regex=True).any() and status is None:
            status = "postponed_or_cancelled_in_title"
        excl = sorted({x for s in g.exclusion_signals.dropna() for x in (jl(s) or [])})
        gen = sorted({x for s in g.genres.dropna() for x in (jl(s) or [] if isinstance(jl(s), list) else [])})
        events.append(dict(
            event_id=eid, event_kind=kind, title=title, date=top.night, start_local=top.start_local,
            doors_local=top.doors_local, end_local=top.end_local,
            venue_name=gv.venue_name.dropna().iloc[0] if gv.venue_name.notna().any() else None,
            venue_keys=json.dumps(vkeys), headliner=head, performers=json.dumps(perf_list),
            ticket_urls=json.dumps(tix),
            price_min=float(prices_min.min()) if len(prices_min) else None,
            price_max=float(prices_max.max()) if len(prices_max) else None,
            free=bool(g.free.fillna(False).astype(bool).any()) and not (prices_min > 0).any(),
            genres=json.dumps(gen[:20]), age_policy=g.age_policy.dropna().mode().iat[0] if g.age_policy.notna().any() else None,
            status=status, parent_id=parent_of.get(eid), addon_of=parent_of.get(eid) if eid in addon_ev else None, same_night_group=snight.get(eid), series_id=series_of.get(eid),
            scope=max(g.scope.fillna("keep"), key=lambda s: SCOPE_ORDER.get(s, 0)),
            music_evidence_n=int(g.music_evidence_n.sum()),
            dj_evidence=max(g.dj_evidence, key=lambda s: DJ_ORDER.get(s if isinstance(s, str) else None, 0)),
            exclusion_signals=json.dumps(excl), date_conflict=eid in date_conf_ev, time_conflict=eid in time_conf_ev,
            n_obs=len(g), n_sources=g.source.nunique(), source_types=json.dumps(sorted(set(g.source_type))),
            sources=json.dumps(sorted(set(g.source))), borough=g.borough.dropna().mode().iat[0] if g.borough.notna().any() else None,
            min_link_prob=minp.get(eid, 1.0 if len(g) == 1 else None),
            review="unsure" if eid in touched_unsure else ("claude" if eid in claude_ev else "auto"),
        ))
        # values
        rows = list(zip(g.title, g.title_n, g.source, g.obs_id))
        addv(eid, "title", rows, best=top_title_norm(gt))
        addv(eid, "date", list(zip(g.night, g.night, g.source, g.obs_id)), best=top.night)
        addv(eid, "date_listed", list(zip(g.date, g.date, g.source, g.obs_id)))
        addv(eid, "start_local", list(zip(g.start_local, g.start_local, g.source, g.obs_id)), best=top.start_local)
        addv(eid, "doors_local", list(zip(g.doors_local, g.doors_local, g.source, g.obs_id)), best=top.doors_local)
        addv(eid, "end_local", list(zip(g.end_local, g.end_local, g.source, g.obs_id)), best=top.end_local)
        vbest = gv.vname_n.dropna().iloc[0] if gv.vname_n.notna().any() else None
        addv(eid, "venue_name", list(zip(g.venue_name, g.vname_n, g.source, g.obs_id)), best=vbest)
        addv(eid, "room", list(zip(g.room, g.room, g.source, g.obs_id)))
        addv(eid, "venue_key", [(k, k, s, x) for ks, s, x in zip(g.venue_keys, g.source, g.obs_id) for k in ks
                                if not k.startswith("vn:")] + [("bin:" + b, "bin:" + b, s, x) for b, s, x in
                                                                zip(g.bin, g.source, g.obs_id) if isinstance(b, str)])
        addv(eid, "borough", list(zip(g.borough, g.borough, g.source, g.obs_id)))
        prow = []
        for x in g.obs_id:
            if x in perf_all:
                for r in perf_all[x].itertuples(index=False):
                    prow.append((json.dumps({"name": r.name_raw, "role": r.role, "role_basis": r.role_basis}),
                                 r.performer_key, ob.at[x, "source"], x))
        n0 = len(values)
        addv(eid, "performer", prow, best=None)
        best_keys = {p_["key"] for p_ in perf_list}
        for r_ in values[n0:]:
            r_["is_best"] = r_["value_norm"] in best_keys
        addv(eid, "ticket_url", [(u, u, s, x) for u, s, x in zip(g.ticket_url, g.source, g.obs_id) if isinstance(u, str)])
        addv(eid, "event_link", [(k, k, s, x) for ks, s, x in zip(g.links, g.source, g.obs_id) for k in ks])
        addv(eid, "platform_event_id", [(k, k, s, x) for ks, s, x in zip(g.plat, g.source, g.obs_id) for k in ks])
        addv(eid, "source_url", list(zip(g.source_url, g.source_url, g.source, g.obs_id)))
        addv(eid, "price_min", list(zip(g.price_min, g.price_min, g.source, g.obs_id)))
        addv(eid, "price_max", list(zip(g.price_max, g.price_max, g.source, g.obs_id)))
        addv(eid, "free", list(zip(g.free, g.free, g.source, g.obs_id)))
        addv(eid, "age_policy", list(zip(g.age_policy, g.age_policy, g.source, g.obs_id)))
        addv(eid, "status", list(zip(g.status, g.status, g.source, g.obs_id)))
        addv(eid, "genre", [(x, str(x).lower(), s, oid) for gr, s, oid in zip(g.genres, g.source, g.obs_id)
                            for x in (jl(gr) if isinstance(jl(gr), list) else [])])
        addv(eid, "description_hash", list(zip(g.desc_hash, g.desc_hash, g.source, g.obs_id)))
        addv(eid, "organizer", list(zip(g.organizer, g.organizer, g.source, g.obs_id)))
    # parent_series rows (no observation of their own)
    for sid, srow in series_rows.items():
        mem = [e for e, s in series_of.items() if s == sid]
        if not mem:
            continue
        events.append(dict(event_id=sid, event_kind="parent_series", title=srow["title"], date=None, start_local=None,
                           doors_local=None, end_local=None, venue_name=srow["venue"], venue_keys="[]", headliner=None,
                           performers="[]", ticket_urls="[]", price_min=None, price_max=None, free=None, genres="[]",
                           age_policy=None, status=None, parent_id=None, addon_of=None, same_night_group=None, series_id=None,
                           scope=None, music_evidence_n=0, dj_evidence=None, exclusion_signals="[]",
                           date_conflict=False, time_conflict=False, n_obs=0, n_sources=0, source_types="[]",
                           sources="[]", borough=None, min_link_prob=None, review="auto"))
    E = pd.DataFrame(events)
    # mark the series' member count and how it was found
    E["series_basis"] = E.event_id.map({k: v["how"] for k, v in series_rows.items()})
    # events joined through a same-source double listing (two ids, exact title/time/venue) are merged but flagged
    dbl = set(same[same.dreason.astype(str).str.startswith("same-source double listing")].event_id)
    E["review_flag"] = np.where(E.event_id.isin(dbl), "same_source_double_listing", None)
    print("flagged same-source double listings:", len(dbl))
    E.to_parquet(OUT / "events.parquet", index=False)
    V = pd.DataFrame(values)
    # split values table by field group to stay well under 50 MB
    groups = {"core": ["title", "date", "date_listed", "start_local", "doors_local", "end_local", "status",
                       "age_policy", "price_min", "price_max", "free", "genre", "organizer", "description_hash"],
              "venue": ["venue_name", "room", "venue_key", "borough"],
              "performers": ["performer"], "links": ["ticket_url", "event_link", "platform_event_id", "source_url"]}
    for name, flds in groups.items():
        V[V.field.isin(flds)].to_parquet(OUT / f"event_values_{name}.parquet", index=False)
    old = OUT / "event_values.parquet"
    if old.exists():
        old.unlink()
    # links: every observation once
    L = []
    for r in o.itertuples(index=False):
        meth = obs_method.get(r.obs_id)
        kind = E.set_index("event_id").at[r.event_id, "event_kind"] if False else None
        L.append(dict(event_obs_id=r.obs_id, event_id=r.event_id,
                      role="parent_listing" if r.event_id in parents or (r.multi_day and r.obs_kind == "festival")
                      else "member",
                      method=meth[0] if meth else "singleton", prob=meth[1] if meth else None,
                      key_or_reason=meth[2] if meth else None))
    L = pd.DataFrame(L)
    assert L.event_obs_id.is_unique and len(L) == len(recs)
    L.to_parquet(OUT / "links.parquet", index=False)
    # registry (source, source_event_id) -> event_id, for incremental runs
    reg = o[["source", "sid", "obs_id", "event_id", "run_id", "fetched_at"]].rename(columns={"sid": "source_event_id"})
    reg.to_parquet(OUT / "registry.parquet", index=False)
    write_reliability(rel_summary, conf)
    print("events", len(E), E.event_kind.value_counts().to_dict())
    print("values", len(V), "links", len(L), "relations", len(relations), relations.relation.value_counts().to_dict())
    print("conflicts", len(conf), conf.groupby(["field", "type"]).size().to_dict() if len(conf) else {})
    return E, V, L, relations, conf


def top_title_norm(gt):
    t = gt.title_n.dropna()
    return t.iloc[0] if len(t) else None


def write_reliability(rs: pd.DataFrame, conf: pd.DataFrame):
    p = ROOT / "docs/events/2-dedupe/date-reliability.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    lines = ["# Per-source date and time reliability (self-measured)", "",
             "Each source's date and start time compared with the event's own ticketing page (Eventbrite, Dice,",
             "Resident Advisor, Humanitix, Partiful) when that page is in the same deduplicated event. Offsets are",
             "source minus ticketing page, in minutes. `alt within 30` is Club Free Time's raw clock read as local time",
             "instead of UTC. These are self-estimates from merged events (a wrong merge would show up as a",
             "disagreement), not an independent check.", "",
             "| Source | Events compared | Same date | With both times | Start within 30 min | Median offset | Earlier ≥45 min | Later ≥45 min | Alt clock within 30 |",
             "|---|---|---|---|---|---|---|---|---|"]
    for r in rs.sort_values("n", ascending=False).itertuples():
        f = lambda x: "" if x != x else (f"{x:.0%}" if isinstance(x, float) and x <= 1 and x >= 0 else f"{x:+.0f}")
        lines.append(f"| {r.source} | {r.n} | {r.date_agree:.0%} | {r.n_time} | {f(r.time_within_30)} | "
                     f"{'' if r.median_offset_min != r.median_offset_min else f'{r.median_offset_min:+.0f}'} | "
                     f"{f(r.share_earlier_60)} | {f(r.share_later_60)} | {f(r.alt_within_30)} |")
    if len(conf):
        lines += ["", "## Conflicts inside merged events, by type and source", "",
                  "| Field | Type | Count | Sources involved (top) |", "|---|---|---|---|"]
        for (fl, ty), g in conf.groupby(["field", "type"]):
            srcs = Counter(list(g.source_a) + list(g.source_b)).most_common(4)
            lines.append(f"| {fl} | {ty} | {len(g)} | {', '.join(f'{s} {n}' for s, n in srcs)} |")
    p.write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    build()
