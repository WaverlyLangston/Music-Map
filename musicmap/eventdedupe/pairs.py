"""Stages 2-6: within-source keys, deterministic event links (profiled), blocking, Splink scoring, pair features
and rule decisions.

Writes data/eventdedupe/work/{recs,link_profile,cand,pairs}.parquet.
"""
from __future__ import annotations

import datetime as dt
import json
import math
from collections import Counter, defaultdict

import duckdb
import numpy as np
import pandas as pd
from rapidfuzz import fuzz
from rapidfuzz.distance import JaroWinkler

from .norm import LISTING_KEYS, PLATFORM_SELLER
from .perfkeys import UF
from .prep import OUT, WORK

SELLER_NS = set(PLATFORM_SELLER) - {"dicex"}
import re as _re
# Venue umbrellas and renames learned in review round 1. A listing site files several rooms under one name
# (DoNYC: Smalls Jazz Club = SmallsLIVE rooms Smalls, Mezzrow, Jazzcultural; Jazz at Lincoln Center = Dizzy's,
# Rose Theater, Appel Room), or a venue changed name (Avant Gardner/Brooklyn Mirage -> Pacha New York).
UMBRELLA = [(n, _re.compile(rx)) for n, rx in [
    ("smallslive", r"^(smalls( jazz club)?|mezzrow|jazzcultural( theater)?)$"),
    ("jalc", r"^(jazz at lincoln center|dizzys club( coca cola)?|dizzys|rose theater|appel room|frederick p rose hall)"),
    ("lincoln_center", r"^(lincoln center presents|david rubenstein atrium)"),
    ("pacha", r"^(pacha( new york| nyc)?|brooklyn pacha|brooklyn mirage.*|avant gardner.*)$"),
    ("carnegie", r"^(carnegie hall|stern auditorium.*|zankel hall|weill recital hall)"),
    ("kaufman", r"^(kaufman music center|merkin (concert )?hall)"),
    ("92ny", r"^(92ny|92nd street y|kaufmann concert hall.*)"),
    ("copa", r"^(copacabana( nightclub)?|the copa( nyc)?|copa nyc)$"),
    ("bowery_palace", r"^bowery (palace|electric)$"),
    ("elsewhere", r"(^elsewhere\b|\belsewhere$)"),
    ("birdland", r"^birdland( jazz club| theater| theatre)?$"),
    ("lpr", r"^(le )?poisson rouge$|^lpr$|^the gallery at lpr$"),
    ("sobs", r"^(sobs|sounds of brazil)$"),
    ("eden", r"^eden( nyc| new york)?$"),
    ("marquee", r"^marquee( new york)?$"),
]]
GENERIC_PK: set = set()
P_NONMATCH, P_MATCH = 0.05, 0.97      # Splink thresholds for rule-borderline pairs (set from the review sample)


def prev_day(d: str) -> str:
    return (dt.date.fromisoformat(d) - dt.timedelta(days=1)).isoformat()


# ------------------------------------------------------------------ records --
def build_recs() -> pd.DataFrame:
    o = pd.read_parquet(WORK / "obs.parquet")
    pk = pd.read_parquet(OUT / "performer_keys.parquet")
    # performer keys per obs, headliner key first
    pk = pk[pk.link_basis != "ocr"]
    pk = pk.merge(pd.read_parquet(WORK / "perf.parquet", columns=["perf_obs_id", "billing_order"]), on="perf_obs_id")
    pk = pk.sort_values(["event_obs_id", "billing_order"])
    pkeys = pk.groupby("event_obs_id").performer_key.apply(lambda s: list(dict.fromkeys(s))).to_dict()
    head = {}
    head_name = {}
    for eid, g in pk.groupby("event_obs_id"):
        h = g[g.role == "headliner"]
        row = h.iloc[0] if len(h) else g.iloc[0]
        head[eid], head_name[eid] = row.performer_key, row.name_n
    o["pkeys"] = o.obs_id.map(lambda x: pkeys.get(x, []))
    # performer keys used at > 12 venues are generic words that slipped through ("online", "holiday")
    kv = defaultdict(set)
    for ks, vk in zip(o.pkeys, o.venue_keys):
        for k in ks:
            kv[k].add(vk[0] if len(vk) else None)
    GENERIC_PK.clear()
    GENERIC_PK.update(k for k, v in kv.items() if len(v) > 12)
    print("generic performer keys:", len(GENERIC_PK))
    o["head_key"] = o.obs_id.map(head)
    o["head_name"] = o.obs_id.map(head_name).fillna("")
    o["title_n"] = o.title_n.fillna("")
    o["title_main"] = o.title_main.fillna("")
    # all performer names per obs (for title-vs-lineup)
    o["pnames"] = o.obs_id.map(pk.groupby("event_obs_id").name_n.apply(list).to_dict()).apply(
        lambda x: x if isinstance(x, list) else [])
    # venue alias groups: every key on one observation is one venue (names, platform venue ids, sites, socials)
    # a website/social shared by differently named venues is an operator, not a venue (The Meadows and The
    # Brooklyn Monarch share thebrooklynmonarch.com): such keys do not join venue groups
    kn = defaultdict(set)
    for n, ks in zip(o.vname_n, o.venue_keys):
        for k in ks:
            if k.startswith(("web:", "soc:")) and n:
                kn[k].add(n)
    def _rel(a, b):
        ta, tb = set(a.split()) - VGEN, set(b.split()) - VGEN
        return a == b or (ta and tb and (ta <= tb or tb <= ta)) or JaroWinkler.similarity(a, b) >= 0.9
    bad_keys = {k for k, ns_ in kn.items() if any(not _rel(a, b) for a in ns_ for b in ns_)}
    print("operator-level site/social keys excluded from venue groups:", len(bad_keys))
    uf = UF()
    for ks in o.venue_keys:
        ks = [k for k in ks if k not in bad_keys]
        for k in ks:
            uf.f(k)
        for k in ks[1:]:
            uf.u(ks[0], k)
    o["vgroup"] = o.venue_keys.apply(lambda ks: (lambda kk: uf.f(kk[0]) if kk else None)(
        [k for k in ks if k not in bad_keys]))
    # umbrella / rename aliases found in review round 1 (one listing name covers several rooms or a renamed venue)
    def umbrella(n):
        n = n or ""
        for name, rx in UMBRELLA:
            if rx.search(n):
                return name
        return None
    o["umbrella"] = o.vname_n.map(umbrella)
    # noisy headliner: one act named first on many nights at one venue by one source while the rest of the
    # lineup changes (Songkick lists every Mezzrow set as "Bill Cunliffe @ Mezzrow") -> drop it from those rows
    noisy = set()
    for (src, vg, hk), g in o[o.head_key.notna()].groupby(["source", "vgroup", "head_key"]):
        nights = set(g.night)
        multi_nights = int((g.groupby("night").size() >= 2).sum())
        seconds = {x[1] for x in g.pkeys if len(x) >= 2}
        if len(nights) < 15 or multi_nights < 5 or len(seconds) < 5:
            continue
        um = g.umbrella.iloc[0]
        others = o[(o.source != src) & ((o.vgroup == vg) | ((o.umbrella == um) if um else False))]
        confirm = {n for n, ks in zip(others.night, others.pkeys) if hk in ks}
        if len(confirm & nights) < 0.2 * len(nights):
            noisy.add((src, vg, hk))
    def strip(r):
        if (r.source, r.vgroup, r.head_key) in noisy:
            keep = [k for k in r.pkeys if k != r.head_key]
            names = [n for n, k in zip(r.pnames, r.pkeys) if k != r.head_key] if len(r.pnames) == len(r.pkeys) else r.pnames[1:]
            return pd.Series({"pkeys": keep, "head_key": keep[0] if keep else None,
                              "head_name": names[0] if names else "", "pnames": names, "noisy_head": True})
        return pd.Series({"pkeys": r.pkeys, "head_key": r.head_key, "head_name": r.head_name, "pnames": r.pnames,
                          "noisy_head": False})
    o[["pkeys", "head_key", "head_name", "pnames", "noisy_head"]] = o.apply(strip, axis=1)
    print("noisy headliners (source, venue, act):", len(noisy), "rows:", int(o.noisy_head.sum()))
    o["night_prev"] = o.night.map(prev_day)
    # rare title tokens (document frequency <= 15 observations)
    df = Counter(t for ts in o.title_toks for t in set(ts))
    o["rare_toks"] = o.title_toks.apply(lambda ts: [t for t in ts if df[t] <= 15 and len(t) >= 4])
    o["plat"] = o.links.apply(lambda ls: sorted({l for l in ls if l.split(":")[0] in SELLER_NS}))
    o.to_parquet(WORK / "recs.parquet", index=False)
    return o


# ------------------------------------------------------------------ deterministic links --
def link_profile(o: pd.DataFrame):
    """Profile every event link key. A key is identity only if no source uses it for two different
    night/time slots (a venue's generic ticket page) and it spans at most 2 nights and 6 observations."""
    rows = []
    for r in o[["obs_id", "source", "sid", "night", "start_m", "links"]].itertuples(index=False):
        for l in r.links:
            rows.append((l, r.obs_id, r.source, r.sid, r.night, r.start_m))
    k = pd.DataFrame(rows, columns=["key", "obs_id", "source", "sid", "night", "start_m"])
    prof = []
    for key, g in k.groupby("key"):
        n_obs = len(g)
        if n_obs < 2:
            continue
        nights = g.night.nunique()
        # same source, different sid and different slot -> generic
        bad_src = 0
        for s, gs in g.groupby("source"):
            if gs.sid.nunique() > 1:
                slots = {(a, b if b == b else None) for a, b in zip(gs.night, gs.start_m)}
                if len(slots) > 1:
                    bad_src += 1
        ns = key.split(":")[0]
        typ = "seller_id" if ns in SELLER_NS or ns == "dicex" else ("listing_id" if ns in LISTING_KEYS else "url")
        ok = bad_src == 0 and nights <= 2 and n_obs <= 6
        prof.append(dict(key=key, typ=typ, n_obs=n_obs, n_sources=g.source.nunique(), n_nights=nights,
                         same_source_slots=bad_src, identity=ok))
    prof = pd.DataFrame(prof)
    prof.to_parquet(WORK / "link_profile.parquet", index=False)
    good = set(prof[prof.identity].key)
    edges = []
    for key, g in k[k.key.isin(good)].groupby("key"):
        ids = g.obs_id.tolist()
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                a, b = sorted((ids[i], ids[j]))
                edges.append((a, b, key))
    e = pd.DataFrame(edges, columns=["l", "r", "key"]).groupby(["l", "r"]).key.apply(lambda s: sorted(set(s))).reset_index()
    return prof, e


# ------------------------------------------------------------------ Splink --
GAP = ("least(abs(start_m_l-start_m_r), abs(doors_m_l-start_m_r), abs(start_m_l-doors_m_r), abs(doors_m_l-doors_m_r),"
       " list_min(list_transform(sets_l, lambda x: abs(x - coalesce(start_m_r, doors_m_r)))),"
       " list_min(list_transform(sets_r, lambda x: abs(x - coalesce(start_m_l, doors_m_l)))))")
OVL = "(len(list_intersect(pkeys_l, pkeys_r))::double / least(len(pkeys_l), len(pkeys_r)))"
TJAC = ("(len(list_intersect(title_toks_l, title_toks_r))::double / "
        "greatest(1, len(list_distinct(list_concat(title_toks_l, title_toks_r)))))")
HEAD_IN_TITLE = ("(length(head_name_r) >= 4 and contains(title_n_l, head_name_r)) or "
                 "(length(head_name_l) >= 4 and contains(title_n_r, head_name_l))")


def splink_input(o: pd.DataFrame) -> pd.DataFrame:
    df = pd.DataFrame({
        "unique_id": o.obs_id, "source": o.source, "night": o.night, "night_prev": o.night_prev,
        "start_m": o.start_m.astype("float"), "doors_m": o.doors_m.astype("float"), "alt_m": o.alt_m.astype("float"),
        "sets": o.set_times.apply(lambda x: [float(v) for v in x]),
        "vgroup": o.vgroup, "vname_n": o.vname_n.replace("", None), "bin": o.bin, "umbrella": o.umbrella,
        "vfirst": o.vname_n.fillna("").map(lambda n: next((t for t in n.split() if t not in VGEN and len(t) >= 4), None)),
        "pkeys": o.pkeys, "head_key": o.head_key, "head_name": o.head_name.fillna(""),
        "title_n": o.title_n.fillna(""), "title_main": o.title_main.replace("", None),
        "title_toks": o.title_toks.apply(list), "rare_toks": o.rare_toks.apply(list),
        "plat": o.plat.apply(list), "plat_ns": o.plat.apply(lambda ls: sorted({l.split(":")[0] for l in ls})),
        "price_min": o.price_min.astype("float"),
    })
    for c in ("pkeys", "title_toks", "rare_toks", "plat", "plat_ns", "sets"):
        df[c] = df[c].apply(lambda x: list(x) if x is not None else [])
    return df


BLOCKS = [
    "l.night = r.night and l.vgroup = r.vgroup",
    "l.night = r.night and l.bin = r.bin",
    "l.night = r.night and l.umbrella = r.umbrella",
    "l.night = r.night and l.title_main = r.title_main",
    "l.night = r.night and l.vfirst = r.vfirst",
    "l.night = r.night and list_has_any(l.pkeys, r.pkeys)",
    "l.night = r.night and list_has_any(l.rare_toks, r.rare_toks)",
    "(l.night = r.night_prev or r.night = l.night_prev) and l.vgroup = r.vgroup",
    "(l.night = r.night_prev or r.night = l.night_prev) and list_has_any(l.pkeys, r.pkeys)",
]


def splink_settings():
    import splink.comparison_library as cl
    import splink.comparison_level_library as cll
    from splink import SettingsCreator

    venue = cl.CustomComparison(comparison_description="venue", comparison_levels=[
        cll.CustomLevel("(vgroup_l is null or vgroup_r is null) and (bin_l is null or bin_r is null)", "null")
        .configure(is_null_level=True),
        cll.CustomLevel("vgroup_l = vgroup_r", "same venue group (name/platform id/site)"),
        cll.CustomLevel("umbrella_l = umbrella_r", "venue umbrella / rename alias"),
        cll.CustomLevel("jaro_winkler_similarity(vname_n_l, vname_n_r) >= 0.92 or (length(vname_n_l)>=5 and "
                        "length(vname_n_r)>=5 and (contains(vname_n_l, vname_n_r) or contains(vname_n_r, vname_n_l)))",
                        "venue name ~"),
        cll.CustomLevel("bin_l = bin_r", "same BIN"),
        cll.CustomLevel("jaro_winkler_similarity(vname_n_l, vname_n_r) >= 0.80", "venue name JW>=.8"),
        cll.ElseLevel()])
    time = cl.CustomComparison(comparison_description="time", comparison_levels=[
        cll.CustomLevel(f"{GAP} is null", "no clock on one side").configure(is_null_level=True),
        cll.CustomLevel(f"night_l = night_r and {GAP} <= 30", "<=30 min"),
        cll.CustomLevel(f"night_l = night_r and {GAP} <= 120", "30-120 min"),
        cll.ElseLevel()])
    perf = cl.CustomComparison(comparison_description="performers", comparison_levels=[
        cll.CustomLevel("len(pkeys_l) = 0 or len(pkeys_r) = 0", "null").configure(is_null_level=True),
        cll.CustomLevel("head_key_l = head_key_r", "same headliner"),
        cll.CustomLevel(f"{OVL} >= 0.5", "overlap>=.5"),
        cll.CustomLevel("list_has_any(pkeys_l, pkeys_r)", "any shared"),
        cll.ElseLevel()])
    title = cl.CustomComparison(comparison_description="title", comparison_levels=[
        cll.CustomLevel("title_main_l is null or title_main_r is null", "null").configure(is_null_level=True),
        cll.ExactMatchLevel("title_main").configure(tf_adjustment_column="title_main", tf_adjustment_weight=1.0),
        cll.CustomLevel(f"{TJAC} >= 0.6 or {HEAD_IN_TITLE}", "tokens>=.6 or title=lineup"),
        cll.CustomLevel(f"{TJAC} >= 0.3", "tokens>=.3"),
        cll.ElseLevel()])
    plat = cl.CustomComparison(comparison_description="platform", comparison_levels=[
        cll.CustomLevel("len(list_intersect(plat_ns_l, plat_ns_r)) = 0", "no common platform").configure(is_null_level=True),
        cll.CustomLevel("list_has_any(plat_l, plat_r)", "same platform id"),
        cll.ElseLevel()])
    return SettingsCreator(
        link_type="dedupe_only", unique_id_column_name="unique_id",
        probability_two_random_records_match=1 / 3000,
        comparisons=[venue, time, perf, title, plat],
        blocking_rules_to_generate_predictions=BLOCKS,
        retain_intermediate_calculation_columns=False,
        additional_columns_to_retain=["source"])


def run_splink(o: pd.DataFrame, key_edges: pd.DataFrame) -> pd.DataFrame:
    from splink import DuckDBAPI, Linker, block_on

    df = splink_input(o)
    db = DuckDBAPI()
    linker = Linker(db.register(df, table_name="ev_input"), splink_settings())
    linker.training.estimate_u_using_random_sampling(max_pairs=2e6, seed=11)
    lab = key_edges.rename(columns={"l": "unique_id_l", "r": "unique_id_r"})[["unique_id_l", "unique_id_r"]]
    lab = lab.assign(source_dataset_l="__splink__input_table_0", source_dataset_r="__splink__input_table_0")
    try:
        linker.training.estimate_m_from_pairwise_labels(db.register(lab, table_name="labels"))
        print("m seeded from", len(lab), "link pairs")
    except Exception as ex:
        print("label seeding failed:", ex)
    for br in ("l.night = r.night and l.vgroup = r.vgroup", "l.night = r.night and list_has_any(l.pkeys, r.pkeys)"):
        try:
            linker.training.estimate_parameters_using_expectation_maximisation(br, fix_u_probabilities=True)
        except Exception as ex:
            print("EM failed on", br, ex)
    linker.misc.save_model_to_json(str(WORK / "splink_model.json"), overwrite=True)
    pred = linker.inference.predict(threshold_match_probability=0.0).as_pandas_dataframe()
    keep = [c for c in pred.columns if c in ("unique_id_l", "unique_id_r", "match_weight", "match_probability")
            or c.startswith("gamma_")]
    pred = pred[keep].rename(columns={"unique_id_l": "l", "unique_id_r": "r", "match_probability": "p"})
    sw = pred.l > pred.r
    pred.loc[sw, ["l", "r"]] = pred.loc[sw, ["r", "l"]].values
    print("splink candidate pairs", len(pred))
    return pred


# ------------------------------------------------------------------ features --
def tjac(a, b):
    a, b = set(a), set(b)
    return len(a & b) / max(1, len(a | b))


def _ampm(v):
    """a 05:00-10:59 start for an evening listing is often an AM/PM slip: also try +12 h"""
    return [v + 720] if v is not None and v == v and 300 <= v < 660 else []


USE_ALT = False   # Club Free Time 'Z' times checked against Eventbrite/DoNYC: the UTC reading is right


def gap(a, b):
    """smallest start/doors/(alt)/set gap in minutes; None if one side has no clock time."""
    xs = [a.start_m, a.doors_m] + ([a.alt_m] if USE_ALT else [])
    ys = [b.start_m, b.doors_m] + ([b.alt_m] if USE_ALT else [])
    xs = [x for x in xs if x == x and x is not None]
    ys = [y for y in ys if y == y and y is not None]
    xs += [z for x in xs for z in _ampm(x)]
    ys += [z for y in ys for z in _ampm(y)]
    xs2 = xs + list(a.set_times)
    ys2 = ys + list(b.set_times)
    if not xs2 or not ys2:
        return None
    if a.night != b.night:
        return None
    return min(abs(x - y) for x in xs2 for y in ys2)


def start_gap(a, b):
    """gap between the primary stated times only (no alt/sets)."""
    xs = [x for x in (a.start_m, a.doors_m) if x == x and x is not None]
    ys = [y for y in (b.start_m, b.doors_m) if y == y and y is not None]
    if not xs or not ys or a.night != b.night:
        return None
    return min(abs(x - y) for x in xs for y in ys)


VGEN = {"the", "nyc", "ny", "new", "york", "brooklyn", "bar", "club", "room", "hall", "theater", "theatre", "lounge",
        "at", "and", "of", "main", "stage", "jazz", "music", "cafe", "rooftop", "hotel"}


def venue_level(a, b) -> int:
    va, vb = (a.vgroup if isinstance(a.vgroup, str) else None), (b.vgroup if isinstance(b.vgroup, str) else None)
    if not va and not vb and not a.bin:
        return -1
    if va is None or vb is None:
        if a.bin and b.bin and a.bin == b.bin:
            return 1
        return -1
    if a.vgroup == b.vgroup:
        return 3
    if a.umbrella and a.umbrella == b.umbrella:
        return 2
    na, nb = a.vname_n or "", b.vname_n or ""
    ta, tb = set(na.split()) - VGEN, set(nb.split()) - VGEN
    if ta and tb and (ta <= tb or tb <= ta) and max(len(x) for x in (ta if len(ta) <= len(tb) else tb)) >= 4:
        return 2
    if na and nb and (JaroWinkler.similarity(na, nb) >= 0.92 or (min(len(na), len(nb)) >= 5 and (na in nb or nb in na))):
        return 2
    if a.bin and b.bin and a.bin == b.bin:
        return 1
    return 0


OWN = {"eb": {"eventbrite", "eventbrite_api"}, "dice": {"dice"}, "ra": {"resident_advisor"},
       "hx": {"humanitix", "humanitix_events"}, "pf": {"partiful"}}
DAY_RX = _re.compile(r"\b(daytime|day party|matinee|brunch|afternoon|early show)\b", _re.I)
PARTY_GENERIC = {"party", "parrty", "night", "nights", "dance", "edition", "celebration", "presents", "nyc", "new", "york",
                 "legendary", "bar", "club", "rooftop", "latin", "reggaeton", "holiday", "christmas", "xmas", "nye",
                 "eve", "years", "year", "live", "music", "jazz", "show", "concert", "tour", "special", "guests",
                 "friends", "event", "experience", "dj", "djs", "the", "and", "with", "featuring", "evening",
                 "saturday", "friday", "sunday", "monday", "tuesday", "wednesday", "thursday", "saturdays",
                 "fridays", "sundays", "mondays", "tuesdays", "wednesdays", "thursdays", "weekly", "brooklyn",
                 "manhattan", "queens", "vol", "volume", "day", "free", "rsvp", "21", "18"}


def _own(o_, key):
    return o_.source in OWN.get(key.split(":")[0], set())


def distinct_main(x) -> set:
    return {t for t in (x.title_main or "").split() if t not in PARTY_GENERIC and len(t) >= 3 and not t.isdigit()}


def distinct_toks(x) -> set:
    vt = set((x.vname_n or "").split())
    return {t for t in x.title_toks if t not in vt and t not in PARTY_GENERIC and len(t) >= 3}


def features(o: pd.DataFrame, pairs: pd.DataFrame) -> pd.DataFrame:
    R = o.set_index("obs_id")
    rows = []
    for l, r in zip(pairs.l, pairs.r):
        a, b = R.loc[l], R.loc[r]
        pa, pb = set(a.pkeys) - GENERIC_PK, set(b.pkeys) - GENERIC_PK
        inter = pa & pb
        ovl = len(inter) / min(len(pa), len(pb)) if pa and pb else None
        ta_, tb_ = (a.title_n or "").replace(":", ""), (b.title_n or "").replace(":", "")
        hin = (len(b.head_name or "") >= 4 and (b.head_name in ta_)) or (
            len(a.head_name or "") >= 4 and (a.head_name in tb_))
        ha, hb = a.head_name or "", b.head_name or ""
        hcont = bool(ha and hb and ha != hb and (
            (min(len(ha), len(hb)) >= 8 and " " in min(ha, hb, key=len) and (ha in hb or hb in ha))
            or (min(len(ha), len(hb)) >= 4 and (hb.startswith(ha + " ") or ha.startswith(hb + " ")))))
        # title contains a performer name of the other side
        pin = any(len(n) >= 4 and n in ta_ for n in b.pnames) or any(len(n) >= 4 and n in tb_ for n in a.pnames)
        plat_a, plat_b = defaultdict(set), defaultdict(set)
        for x in a.plat:
            plat_a[x.split(":")[0]].add(x)
        for x in b.plat:
            plat_b[x.split(":")[0]].add(x)
        plat_conf = any(ns in plat_b and not (v & plat_b[ns]) and ns in SELLER_NS and ns not in ("kyd", "smalls", "hx")
                        for ns, v in plat_a.items())
        # Eventbrite: the scraped series page carries the parent id that the API gives as series_id
        ebs = bool((a.source == "eventbrite" and b.eb_series == a.sid) or (b.source == "eventbrite" and a.eb_series == b.sid)
                   or (a.eb_series and a.eb_series == b.eb_series and False))
        # a hard cannot-link needs at least one side to be the platform's own page; two listing sites linking
        # different ids (a moved or relisted show) is evidence against, not proof
        seller_side = any(x.split(":")[0] in ("eb", "dice", "ra", "hx", "pf") and _own(o_, x) for o_ in (a, b)
                          for x in o_.plat)
        plat_soft = plat_conf and not seller_side
        if ebs or plat_soft:
            plat_conf = False
        da, db = distinct_toks(a), distinct_toks(b)
        # a title made only of generic party/holiday words ("New Year's Eve", "Friday Nights") is no identity
        gen_t = not distinct_main(a) or not distinct_main(b)
        tconf = bool(da and db and not (da & db))
        day_a, day_b = bool(DAY_RX.search(a.title or "")), bool(DAY_RX.search(b.title or ""))
        same_plat = bool(set(a.plat) & set(b.plat))
        sa, sb = (a.title_main or "").replace(" ", ""), (b.title_main or "").replace(" ", "")
        sq = bool(sa and sb and min(len(sa), len(sb)) >= 6 and (sa in sb or sb in sa))
        tset = fuzz.token_set_ratio(a.title_main or "", b.title_main or "") / 100 if a.title_main and b.title_main else None
        tsort = fuzz.token_sort_ratio(a.title_main or "", b.title_main or "") / 100 if a.title_main and b.title_main else None
        rows.append(dict(
            l=l, r=r, src_l=a.source, src_r=b.source, same_source=a.source == b.source,
            same_night=a.night == b.night, gap=gap(a, b), sgap=start_gap(a, b),
            clock_l=bool(a.has_clock), clock_r=bool(b.has_clock), venue=venue_level(a, b),
            head_eq=bool(a.head_key and a.head_key == b.head_key) or hcont, ovl=ovl, head_cont=hcont, n_shared_perf=len(inter),
            np_l=len(pa), np_r=len(pb), tjac=tjac(a.title_toks, b.title_toks), tset=tset,
            title_eq=bool(a.title_main and a.title_main == b.title_main), title_sq=sq, tsort=tsort,
            date_only_l=not bool(a.has_clock), date_only_r=not bool(b.has_clock), head_in_title=bool(hin), perf_in_title=bool(pin),
            plat_conflict=plat_conf, same_plat=same_plat, eb_series_link=ebs, plat_soft=plat_soft,
            title_conflict=tconf, daytime_conflict=day_a != day_b, title_generic=gen_t,
            addon_ref=bool((da | set(a.title_toks)) & (db | set(b.title_toks)) - PARTY_GENERIC - set((a.vname_n or "").split())
                           - {"add", "addon", "on", "merch", "bundle", "option", "soundcheck", "treat", "box", "vip"}),
            kind_l=a.obs_kind, kind_r=b.obs_kind,
            price_eq=(a.price_min == b.price_min) if a.price_min == a.price_min and b.price_min == b.price_min else None,
            fest_l=a.obs_kind == "festival", fest_r=b.obs_kind == "festival",
            series_eq=bool(a.eb_series and a.eb_series == b.eb_series),
            dj_l=a.dj_evidence, dj_r=b.dj_evidence,
        ))
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ rules --
def time_class(f) -> str:
    g = f.gap
    if g is None or g != g:
        return "none"
    if g <= 30:
        return "close"
    if g <= 120:
        return "mid"
    return "far"


def perf_rel(f) -> str:
    if f.np_l == 0 or f.np_r == 0:
        if f.head_in_title or f.perf_in_title:
            return "title_lineup"
        return "none"
    if f.head_eq:
        return "head"
    if f.ovl is not None and f.ovl >= 0.5:
        return "overlap"
    if f.n_shared_perf > 0:
        return "some"
    return "diff"


def decide(f) -> tuple[str, str]:
    """Ordered rules -> (decision, reason). decisions: match, nonmatch, sibling, cannot, parent_child, borderline."""
    tc, pr = time_class(f), perf_rel(f)
    both_clock = f.clock_l and f.clock_r
    title_rel = (f.title_eq or f.title_sq or (f.tsort or 0) >= 0.9 or f.tjac >= 0.6) and not (
        f.title_conflict and pr in ("none", "diff")) and not f.daytime_conflict and not (f.title_generic and f.venue < 2)
    if f.same_source and f.sid_eq:
        return "match", "same source event id"
    if f.eb_series_link and f.same_night and tc in ("close", "none"):
        return "match", "Eventbrite series page = API occurrence on this date"
    # add-on listings (merch, treat box, soundcheck) belong to the show; linked, never merged
    if (f.kind_l == "addon") != (f.kind_r == "addon") and f.same_night and f.venue >= 2 and f.addon_ref:
        return "parent_child", "add-on listing of the show"
    if f.kind_l == "addon" and f.kind_r == "addon":
        return "nonmatch", "two add-on listings"
    strong_title = (f.title_eq or f.title_sq or (f.tsort or 0) >= 0.85 or f.head_eq) and not (
        f.title_generic and not f.head_eq)
    # one source, one venue, two different clock times: two listings (sets, sessions), never one event
    if f.same_source and f.same_night and f.venue >= 2 and both_clock and (f.sgap or 0) > 45 and not f.link:
        if f.title_eq or f.head_eq:
            return "sibling", "same source lists it twice that night at different times"
        return "cannot", "same source, same venue, different times and titles"
    if f.same_source and not (f.clock_l and f.clock_r) and not (f.title_eq or f.title_sq or (f.tsort or 0) >= 0.9):
        strong_title = False
    # one source listing the same event twice (DoNYC trio/quartet, allevents twice): explicit within-source edge
    if f.same_source and not f.plat_conflict and f.same_night and f.venue >= 2 and strong_title and not f.title_conflict \
            and ((f.gap is not None and f.gap == f.gap and f.gap <= 15) or (not f.clock_l and not f.clock_r)):
        return "match_ws", "within-source duplicate (same slot, same title/act)"
    # one source, two ids, exact same title, start and venue: one event, flagged for review (Waverly, 2026-12-03)
    if f.same_source and f.plat_conflict and f.same_night and f.venue >= 2 and both_clock and f.gap == 0 and f.title_eq:
        return "match_ws", "same-source double listing (two ids, exact title, time and venue) - review"
    if f.plat_conflict and f.same_night:
        return "cannot", "different event ids on one ticket platform"
    # festival listing vs one set: parent-child, never merged
    if f.fest_l != f.fest_r and f.venue >= 2 and f.same_night and (f.np_l != f.np_r) and pr in ("head", "overlap", "some", "title_lineup"):
        big_is_fest = (f.fest_l and f.np_l >= f.np_r) or (f.fest_r and f.np_r >= f.np_l)
        if big_is_fest and max(f.np_l, f.np_r) >= 3 and min(f.np_l, f.np_r) <= 2:
            return "parent_child", "festival listing vs one set (lineup superset)"
    # exact external links: a shared ticket/event link is handled below; a shared performer website/profile link
    # (with related names) at the same venue (or a shared venue website) on one night is very strong evidence
    if f.perf_link_eq and f.same_night and (f.venue >= 2 or f.venue_link_eq) and tc in ("close", "mid", "none") \
            and not f.daytime_conflict and not f.same_source:
        return "match", "shared performer link + " + ("venue link" if f.venue_link_eq else "same venue") + " + time " + tc
    if (f.same_plat or f.link) and f.same_night:
        if tc == "far":
            return "match_time_conflict", "shared event link, start times differ > 2 h"
        why = "same ticket platform event id" if f.same_plat else "shared event link"
        return "match", why + (" (venue names differ)" if f.venue == 0 else "")
    # performer at a different venue within ~3 h -> cannot be the same event
    if pr in ("head", "overlap") and f.venue == 0 and f.same_night and tc in ("close", "mid") and both_clock:
        return "cannot", "same act at different venues at overlapping times"
    # one source lists the same act twice that night at different times -> sets (Cafe Wha? 9 and 10:30)
    if f.same_source and pr == "head" and f.venue >= 2 and f.same_night and both_clock \
            and (f.gap or 0) > 45:
        return "sibling", "same source lists the act twice that night (sets)"
    # multi-set venue: > 1 h apart is another set
    if f.multiset and pr in ("head", "overlap", "title_lineup") and f.venue >= 2 and f.same_night and both_clock \
            and f.gap is not None and f.gap == f.gap and f.gap > 60:
        # iteration 3: only a sibling when some source lists this act more than once that night; two sources
        # that each list a single set 1-2 h apart disagree on the clock (DoNYC's Smalls times), they are one set
        if f.act_twice or f.gap > 120 or f.same_source:
            return "sibling", "multi-set venue, times > 1 h apart"
        return "match", "multi-set venue, each source lists one set, clocks differ <= 2 h"
    # same act, same venue, same night, far apart in time -> sibling sets (no shared event link: checked above)
    if pr in ("head", "overlap", "title_lineup") and f.venue >= 2 and f.same_night and tc == "far" and both_clock \
            and (f.sgap is None or f.sgap > 120):
        if f.same_source or f.multiset:
            return "sibling", "same act and venue, set times > 2 h apart" + (
                " (same source lists both)" if f.same_source else " (venue runs several sets a night)")
        return "borderline", "same act and venue, times > 2 h apart across sources (sets or time error?)"
    if not f.same_night:
        if f.link and f.run_seen:
            return "nonmatch", "shared link across a run of nights (series page)"
        if f.link and pr in ("head", "overlap", "title_lineup", "none") and f.venue >= 1:
            return "date_conflict", "shared event link, dates differ"
        if pr in ("head", "overlap") and f.venue >= 2 and title_rel:
            if f.run_seen:
                return "nonmatch", "same act and venue on consecutive nights in one source (a run)"
            return "date_conflict", "same act, venue and title on adjacent nights"
        return "nonmatch", "different nights"
    if f.link and tc != "far":
        return "match", "shared event link"
    # strong agreement
    if f.venue >= 2 and pr in ("head", "overlap") and tc in ("close", "mid", "none"):
        if tc == "none" and not title_rel and pr == "overlap" and f.np_l + f.np_r > 4:
            return "borderline", "lineup overlap, no clock"
        return "match", f"venue + {pr} + time {tc}"
    if f.venue >= 2 and pr == "title_lineup" and tc in ("close", "mid", "none"):
        return "match", f"venue + title names other side's act + time {tc}"
    if f.venue >= 2 and title_rel and tc in ("close", "none") and pr not in ("diff",):
        if f.kind_l == "placeholder" or f.kind_r == "placeholder":
            if tc == "close":
                return "match", "placeholder: venue + title + time agree"
            return "borderline", "placeholder without clock"
        return "match", f"venue + title + time {tc}"
    if f.venue == 1 and (f.title_eq or f.title_sq or (f.tsort or 0) >= 0.9 or pr == "title_lineup" and f.tjac >= 0.3) \
            and tc in ("close", "none") and pr not in ("diff",):
        return "match", "same building (BIN) + same title/act + time " + tc
    # identical title words at one venue (performer fields parsed from the title disagree in word order)
    if f.venue >= 2 and f.tjac >= 0.99 and not f.title_generic and not f.daytime_conflict and tc in ("close", "mid", "none") \
            and len(str(f.title_l).split()) >= 2:
        return "match", "venue + identical title words + time " + tc
    if f.venue >= 2 and pr == "diff" and f.np_l >= 1 and f.np_r >= 1:
        if title_rel and tc == "close" and f.n_shared_perf == 0 and (f.np_l >= 3 or f.np_r >= 3):
            return "borderline", "same title/time, lineups disagree"
        return "nonmatch", "same venue, different performers"
    if f.venue >= 2 and tc == "far" and both_clock:
        return "nonmatch", "same venue, > 2 h apart, no shared act"
    if f.venue in (0,) and pr in ("none", "diff", "some") and not title_rel:
        return "nonmatch", "different venue, no shared act/title"
    if f.venue == 0 and pr in ("head", "overlap") and tc == "far":
        return "nonmatch", "same act, different venue, far apart in time"
    if f.venue == 0 and pr in ("head", "overlap") and tc == "none":
        return "review_conflict", "same act at two venues on one night (no clock)"
    if f.venue <= 1 and not title_rel and pr in ("none", "diff"):
        return "nonmatch", "weak venue, unrelated title and acts"
    return "borderline", f"venue {f.venue}, perf {pr}, time {tc}, title {round(f.tjac, 2)}"


def build(splink: bool = True):
    o = build_recs()
    prof, kedges = link_profile(o)
    print("link keys with >=2 obs:", len(prof), "identity:", int(prof.identity.sum()),
          "| key pairs:", len(kedges))
    # within-source same sid (repeated runs)
    ws = []
    for (s, sid), g in o.groupby(["source", "sid"]):
        if len(g) > 1:
            ids = sorted(g.obs_id)
            ws += [(ids[0], x) for x in ids[1:]]
    print("within-source same-id pairs:", len(ws))
    pred = run_splink(o, kedges) if splink else pd.DataFrame(columns=["l", "r", "p"])
    # union candidate set: splink blocks + link pairs + same-id pairs
    cand = pd.concat([pred[["l", "r"]], kedges[["l", "r"]], pd.DataFrame(ws, columns=["l", "r"])]).drop_duplicates()
    f = features(o, cand)
    f = f.merge(pred, on=["l", "r"], how="left")
    f = f.merge(kedges.rename(columns={"key": "link_keys"}), on=["l", "r"], how="left")
    f["link"] = f.link_keys.apply(lambda x: isinstance(x, (list, np.ndarray)) and len(x) > 0)
    sid = o.set_index("obs_id").sid
    f["sid_eq"] = f.same_source & (f.l.map(sid) == f.r.map(sid))
    # a source that lists the act at the venue on both nights shows a run (residency), not a date error
    seen = set()
    for r in o.itertuples(index=False):
        for k in r.pkeys[:1]:
            seen.add((r.source, k, r.vgroup, r.night))
    R = o.set_index("obs_id")
    def run_seen(l, r):
        a, b = R.loc[l], R.loc[r]
        if a.night == b.night or not a.head_key:
            return False
        return ((a.source, a.head_key, a.vgroup, b.night) in seen or (b.source, b.head_key, b.vgroup, a.night) in seen
                or (a.source, a.head_key, b.vgroup, b.night) in seen or (b.source, b.head_key, a.vgroup, a.night) in seen)
    f["run_seen"] = [run_seen(l, r) for l, r in zip(f.l, f.r)]
    # venues where one source lists the same act at two times > 1 h apart on one night (or a multi-set listing)
    acts, mnights = defaultdict(set), defaultdict(set)
    for (src, hk, vg, nt), g in o[o.head_key.notna()].groupby(["source", "head_key", "vgroup", "night"]):
        ts = sorted(x for x in g.start_m if x == x and 600 <= x)
        if len(ts) >= 2 and 60 < ts[-1] - ts[0] <= 240:
            acts[vg].add(hk)
            mnights[vg].add(nt)
    for vg, hk, st, nt in zip(o.vgroup, o.head_key, o.set_times, o.night):
        if len(st) >= 2:
            acts[vg].add(hk or "?")
            mnights[vg].add(nt)
    tnights = o.groupby("vgroup").night.nunique().to_dict()
    # a multi-set venue runs several sets on a good share of its nights (jazz clubs), not one matinee a month
    multi = {vg for vg, a in acts.items() if len(a) >= 2 and len(mnights[vg]) >= 0.25 * tnights.get(vg, 1)}
    um = {u for vg, u in zip(o.vgroup, o.umbrella) if vg in multi and u}
    def ms(x):
        return x.vgroup in multi or (x.umbrella in um if x.umbrella else False)
    f["multiset"] = [ms(R.loc[l]) or ms(R.loc[r]) for l, r in zip(f.l, f.r)]
    # acts some source lists more than once on a night at a venue (two set times, or a multi-set line)
    twice = set()
    for (src, hk, vg, nt), g in o[o.head_key.notna()].groupby(["source", "head_key", "vgroup", "night"]):
        ts = sorted(x for x in g.start_m if x == x)
        if len(ts) >= 2 and ts[-1] - ts[0] > 45:
            twice.add((hk, vg, nt))
    for hk, vg, st, nt in zip(o.head_key, o.vgroup, o.set_times, o.night):
        if hk and len(st) >= 2:
            twice.add((hk, vg, nt))
    f["act_twice"] = [(R.at[l, "head_key"], R.at[l, "vgroup"], R.at[l, "night"]) in twice or
                      (R.at[r, "head_key"], R.at[r, "vgroup"], R.at[r, "night"]) in twice for l, r in zip(f.l, f.r)]
    f["title_l"] = f.l.map(R.title_main)
    # exact performer and venue website/profile links (iteration 4)
    from .perfkeys import GENERIC_LINK_HOSTS, related
    perf = pd.read_parquet(WORK / "perf.parquet")
    perf = perf[~perf.ocr.fillna(False)]
    plinks = defaultdict(set)
    for eo, links, nm in zip(perf.event_obs_id, perf.links, perf.name_n):
        if links is None:
            continue
        for k in links:
            if not any(g in k for g in GENERIC_LINK_HOSTS):
                plinks[eo].add((k, nm))
    def plink(l, r):
        A, B = plinks.get(l), plinks.get(r)
        if not A or not B:
            return False
        return any(k == k2 and isinstance(n, str) and isinstance(n2, str) and (n == n2 or related(n, n2))
                   for k, n in A for k2, n2 in B)
    VPFX = ("web", "soc", "vurl", "donyc", "omr", "ra", "ebv", "dicev", "tecv")
    vk_names = defaultdict(set)
    for vks, vn in zip(o.venue_keys, o.vname_n):
        for k in (vks if vks is not None else []):
            if k.split(":")[0] in VPFX:
                vk_names[k].add(vn)
    shared_vk = {k for k, v in vk_names.items() if len(v) > 4}      # operator-wide sites (ticketing groups)
    vlinks = {oid: {k for k in (vks if vks is not None else []) if k.split(":")[0] in VPFX and k not in shared_vk}
              for oid, vks in zip(o.obs_id, o.venue_keys)}
    f["perf_link_eq"] = [plink(l, r) for l, r in zip(f.l, f.r)]
    f["venue_link_eq"] = [bool(vlinks.get(l, set()) & vlinks.get(r, set())) for l, r in zip(f.l, f.r)]
    print("pairs with shared performer link:", int(f.perf_link_eq.sum()), "| shared venue link:", int(f.venue_link_eq.sum()))
    print("multi-set venues:", len(multi))
    dec = f.apply(decide, axis=1, result_type="expand")
    f["rule"], f["reason"] = dec[0], dec[1]
    f["decision"], f["party"] = f.rule, "rule"
    f.loc[f.link & f.rule.isin(["match", "match_time_conflict", "date_conflict"]), "party"] = "link"
    b = f.rule == "borderline"
    lo, hi = P_NONMATCH, P_MATCH
    f.loc[b & (f.p < lo), ["decision", "party"]] = ["nonmatch", "splink"]
    strong = b & (f.p >= hi) & (f.venue >= 2) & ~f.reason.str.contains("lineups disagree|times > 2 h|sets or time")
    f.loc[strong, ["decision", "party"]] = ["match", "splink"]
    f.loc[f.decision == "borderline", "decision"] = "review"
    f.loc[f.rule.isin(["review_conflict"]), "decision"] = "review"
    f.loc[(f.rule == "cannot") & f.reason.str.startswith("same act at different venues"), "decision"] = "review_cannot"
    f.to_parquet(WORK / "pairs.parquet", index=False)
    print(f.rule.value_counts().to_string())
    print(f.groupby(["decision", "party"]).size().to_string())
    return f


if __name__ == "__main__":
    build()
