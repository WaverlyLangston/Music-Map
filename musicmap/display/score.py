"""Choose and score the display value for each in-scope venue × field.

Scoring follows POI-conflation practice (Overture / OSM conflation, Google Places-style source trust):
weight each *independent source* by how much it is trusted for that field, add agreement across sources,
apply field-specific penalties and hard rejects, then turn (top score, margin over the best competing value)
into a 0–1 confidence. Thresholds per field are calibrated on in-session judgements (review.py).
"""
from __future__ import annotations

import json
import math
import re
from collections import defaultdict

import numpy as np
import pandas as pd

from ..dedupe import norm as N
from . import names as NM
from .common import (BORO_BY_BIN, CITY_OF_BORO, NEAR_AREA, NYC_AREA, TOLL_FREE, clip, fmt_phone, hav, in_nyc)
from .sitecheck import clean_url

# ------------------------------------------------------------------ weights --
NAME_W = {"site": 1.0, "curated": 0.85, "reference": 0.75, "open": 0.6, "civic_gov": 0.6, "curated_junky": 0.35,
          "licence": 0.5, "licence_hist": 0.3, "org_registry": 0.35, "event_permit": 0.5, "building": 0.0, "other": 0.2}
NAME_W_CIVIC = {**NAME_W, "civic_gov": 1.0}
NAME_W_ORG = {**NAME_W, "org_registry": 0.6}
KIND_W = {"name": 1.0, "dba": 1.0, "ld_name": 1.0, "alt": 0.55, "legal": 0.3}
COMPANY_CATS = re.compile(r"theatrical_production|musician|record_label|music_production|public_relations|"
                          r"event_photography|party_and_event_planning|movie_television_studio|publisher|"
                          r"talent_agency|media_news_company|marketing|advertising", re.I)

ADDR_W = {"site": 0.8, "curated": 0.8, "reference": 0.6, "open": 0.6, "civic_gov": 0.9, "curated_junky": 0.5,
          "licence": 0.8, "licence_hist": 0.4, "org_registry": 0.25, "event_permit": 0.3, "building": 0.3, "other": 0.2}
ORG_GOOD_ADDR = {"dcla_orgs", "dcla_cig"}       # DCLA lists the organisation's public site address
PHONE_W = {"site": 1.0, "curated": 0.8, "reference": 0.6, "open": 0.6, "civic_gov": 0.8, "curated_junky": 0.6,
           "licence": 0.45, "licence_hist": 0.25, "org_registry": 0.4, "event_permit": 0.0, "building": 0.0, "other": 0.2}
WEB_W = {"site": 0.0, "curated": 0.8, "reference": 0.7, "open": 0.55, "civic_gov": 0.8, "curated_junky": 0.4,
         "licence": 0.3, "licence_hist": 0.2, "org_registry": 0.4, "event_permit": 0.0, "building": 0.0, "other": 0.2}
OVERTURE_WEB_W = 0.45


def conf_of(top: float, second: float, k: float) -> float:
    if top <= 0:
        return 0.0
    m = top / (top + max(second, 0.0))
    return round((1 - math.exp(-k * top)) * (0.45 + 0.55 * m), 4)


def _src_sum(rows: list[tuple[str, float]]) -> float:
    """Sum over distinct sources of the best weight each gives (agreement without double counting)."""
    best: dict[str, float] = {}
    for s, w in rows:
        best[s] = max(best.get(s, 0.0), w)
    return sum(best.values())


# ------------------------------------------------------------------ site evidence --
def site_index(S: pd.DataFrame) -> dict[str, dict]:
    """host -> site-check row (dict)."""
    out = {}
    for r in S.to_dict("records"):
        h = r.get("host_k") or N.host_of(r.get("url"))
        if h and (h not in out or r.get("check_source") == "display_sitecheck"):
            out[h] = r
    return out


def site_texts(chk: dict | None) -> list[str]:
    if not chk:
        return []
    return [x for x in (chk.get("ld_name"), chk.get("og_site_name"), chk.get("md_name"), chk.get("title")) if
            isinstance(x, str) and x.strip()]


def name_in_texts(name_n: str, texts: list[str]) -> bool:
    if not name_n:
        return False
    c = N.core(name_n) or name_n
    for t in texts:
        tn = N.norm_name(t)
        if not tn:
            continue
        if f" {c} " in f" {tn} " or N.name_sim(name_n, tn) >= 0.85:
            return True
        # title segments: "Home - The Sultan Room", "Elsewhere | Live music..."
        for seg in re.split(r"\s+[|–—\-:•·]\s+", t):
            if N.name_sim(name_n, N.norm_name(seg)) >= 0.85:
                return True
    return False


def site_status(chk: dict | None) -> str:
    """live | redirected | dead | parked | blocked | unknown"""
    if not chk:
        return "unchecked"
    st = chk.get("status_code")
    st = None if st is None or (isinstance(st, float) and math.isnan(st)) else int(st)
    if chk.get("blocked"):
        return "blocked"
    if chk.get("parked") is True:
        return "parked"
    if st is None:
        return "unknown"
    if 200 <= st < 300:
        fu, u = chk.get("final_url"), chk.get("url")
        if fu and u and N.host_of(fu) != N.host_of(u):
            return "redirected"
        return "live"
    if st in (404, 410) or st == -1 or st >= 500 and st not in (503, 520, 522, 524):
        return "dead"
    return "unknown"


# ------------------------------------------------------------------ NAME --
def score_names(df: pd.DataFrame, kind: str, site_txt: list[str]) -> dict:
    W = NAME_W_CIVIC if kind == "outdoor_or_civic_place" else NAME_W_ORG if kind == "organization_only" else NAME_W
    has_dba = (df["kind"].isin(["dba", "name", "ld_name"]) & ~df["tier"].isin(["org_registry"])).any()
    groups: dict[str, dict] = {}
    company_only_obs = set()
    for r in df.itertuples(index=False):
        cleaned, notes = NM.clean(r.value, r.source)
        if "junk" in notes or not cleaned:
            continue
        nn = N.norm_name(cleaned)
        if not nn:
            continue
        base, room = N.split_room(cleaned)
        w = W.get(r.tier, 0.2) * KIND_W.get(r.kind, 0.5)
        if r.kind == "legal" and has_dba:
            w *= 0.3
        if r.source == "overture" and COMPANY_CATS.search(r.category_raw or ""):
            w *= 0.35
            company_only_obs.add(r.obs_id)
        if r.source == "nyc_permitted_events_hist" or r.source == "nyc_permitted_events":
            cleaned = re.split(r"\s*:\s*", cleaned)[0]
            nn = N.norm_name(cleaned)
        g = groups.setdefault(nn, {"variants": [], "src": [], "notes": set(), "room": room, "base": base,
                                   "obs": set(), "sources": set(), "tiers": set()})
        g["variants"].append((cleaned, r.source, r.tier, r.kind, w))
        g["src"].append((r.source, w))
        g["notes"] |= set(notes)
        g["obs"].add(r.obs_id)
        g["sources"].add(r.source)
        g["tiers"].add(r.tier)
    if not groups:
        return {}
    # room names lend 30% of their support to their base group when it exists
    for nn, g in list(groups.items()):
        if g["room"] and g["base"] in groups and g["base"] != nn:
            groups[g["base"]]["src"] += [(s + "#room", w * 0.3) for s, w in g["src"]]
    scored = []
    for nn, g in groups.items():
        s = _src_sum(g["src"])
        pen, why = 1.0, []
        if name_in_texts(nn, site_txt):
            s += 1.0
            g["tiers"].add("site_check")
            why.append("on own site")
        if NM.is_generic(nn):
            pen *= 0.3; why.append("generic")
        best_variant = max(g["variants"], key=lambda v: v[4])[0]
        person = NM.looks_like_person(best_variant) or "attn_removed" in g["notes"] and NM.looks_like_person(best_variant)
        if person:
            pen *= 0.15; why.append("person name")
        if g["room"] and g["base"] in groups and g["base"] != nn:
            pen *= 0.45; why.append("room suffix")
        if NM.is_addressish(best_variant):
            pen *= 0.3; why.append("address-like")
        if "schedule_text" in g["notes"] or "rip_removed" in g["notes"]:
            why.append("cleaned schedule/RIP text")
        if len(best_variant) > 60:
            pen *= 0.5; why.append("long")
        if g["obs"] and g["obs"] <= company_only_obs:
            why.append("company/show listing")
        scored.append((s * pen, nn, g, why, person))
    scored.sort(key=lambda x: -x[0])
    top_s, top_n, top_g, why, person = scored[0]
    second = 0.0
    for s, nn, g, _, _ in scored[1:]:
        if N.name_sim(nn, top_n) >= 0.85 or N.contains(nn, top_n) or g["room"] and g["base"] == top_n:
            continue
        second = s
        break
    disp = choose_variant(top_g, top_n, site_txt)
    conf = conf_of(top_s, second, 1.1)
    if person:
        conf = min(conf, 0.2)
    srcs = sorted(top_g["sources"])
    return {"value": top_n, "display_value": disp, "confidence": conf, "sources": srcs,
            "obs_ids": sorted(top_g["obs"]), "alternatives_n": len(scored) - 1, "person": person,
            "closed_hint": "closed_hint" in top_g["notes"], "top": top_s, "second": second,
            "reason": clip(f"{len(srcs)} src ({','.join(sorted(top_g['tiers']))}); " + "; ".join(why) +
                           (f"; rival {second:.2f}" if second else ""), 200),
            "alts": [(nn, round(s, 2)) for s, nn, g, _, _ in scored[1:4]]}


def choose_variant(g: dict, nn: str, site_txt: list[str]) -> str:
    """Surface form in the venue's own style: site JSON-LD > mixed-case curated/reference/open > others."""
    rank = {"site": 0, "curated": 1, "reference": 2, "open": 2, "civic_gov": 2, "licence": 4, "curated_junky": 3,
            "licence_hist": 5, "org_registry": 4, "event_permit": 4}
    vs = g["variants"]
    # a site title segment that matches the group is the best evidence of the venue's own style
    own = None
    for t in site_txt:
        for seg in re.split(r"\s+[|–—\-:•·]\s+", t):
            seg = seg.strip()
            if seg and N.norm_name(seg) == nn and not NM.needs_case_fix(seg) and len(seg) <= 60:
                own = seg
                break
        if own:
            break

    def key(v):
        txt, src, tier, kind, w = v
        mixed = 0 if not NM.needs_case_fix(txt) else 1
        stylised = 0 if re.search(r"[()’'!.&]", txt) and mixed == 0 else 1
        return (rank.get(tier, 5) if tier != "site" else -1, mixed, stylised, -w)

    best = own or sorted(vs, key=key)[0][0]
    # "The": keep only if the venue itself uses it (site / most mixed-case variants)
    the_votes = [bool(re.match(r"^the\s", v[0], re.I)) for v in vs if not NM.needs_case_fix(v[0]) and v[2] in
                 ("site", "curated", "reference", "open", "civic_gov")]
    keep_the = bool(re.match(r"^the\s", best, re.I)) if own else (
        sum(the_votes) > len(the_votes) / 2 if the_votes else bool(re.match(r"^the\s", best, re.I)))
    return NM.style(best, keep_the)


# ------------------------------------------------------------------ ADDRESS --
ORD = {"1": "st", "2": "nd", "3": "rd"}
ST_TYPE = {"st": "St", "ave": "Ave", "blvd": "Blvd", "pl": "Pl", "rd": "Rd", "dr": "Dr", "pkwy": "Pkwy", "ln": "Ln",
           "sq": "Sq", "ter": "Ter", "ct": "Ct", "expy": "Expy", "hwy": "Hwy", "tpke": "Tpke", "plz": "Plaza",
           "broadway": "Broadway", "bowery": "Bowery", "way": "Way", "aly": "Alley", "slip": "Slip", "loop": "Loop"}
DIR = {"w": "W", "e": "E", "n": "N", "s": "S"}


def ordinal(n: str) -> str:
    if not n.isdigit():
        return n
    if n[-2:] in ("11", "12", "13"):
        return n + "th"
    return n + ORD.get(n[-1], "th")


def fmt_street(street_n: str) -> str:
    toks = street_n.split()
    out = []
    for i, t in enumerate(toks):
        nxt = toks[i + 1] if i + 1 < len(toks) else ""
        if t in DIR and (i == 0 or i < len(toks) - 1) and len(toks) > 1:
            out.append(DIR[t])
        elif t.isdigit() and (nxt in ST_TYPE or i == len(toks) - 1 or nxt in DIR):
            out.append(ordinal(t))
        elif t in ST_TYPE and i > 0:
            out.append(ST_TYPE[t])
        elif t == "st" and i == 0:
            out.append("St")
        elif len(t) == 1 and i == len(toks) - 1:
            out.append(t.upper())                   # Ave A
        else:
            out.append(NM._cap_word(t, True))
    return " ".join(out)


FLOOR_RX = re.compile(r"\b((\d{1,2})(st|nd|rd|th)?\s*(fl|floor|flr)\b|(fl|floor|flr)\.?\s*(\d{1,2})\b|"
                      r"basement|bsmt|lower level|rooftop|roof|mezzanine|penthouse|ground fl(oor)?|cellar)", re.I)


def floor_of(rows) -> str | None:
    votes = defaultdict(int)
    for raw in rows:
        if not isinstance(raw, str):
            continue
        m = FLOOR_RX.search(raw)
        if not m:
            continue
        g = m.group(0).lower()
        num = m.group(2) or m.group(6)
        if num:
            if num in ("1", "01"):
                continue                            # ground floor: no help to a visitor
            votes[f"{ordinal(str(int(num)))} Fl"] += 1
        elif "base" in g or "bsmt" in g or "cellar" in g or "lower" in g:
            votes["Basement"] += 1
        elif "roof" in g or "penthouse" in g:
            votes["Rooftop"] += 1
    if not votes:
        return None
    best, n = max(votes.items(), key=lambda kv: kv[1])
    return best if n >= 1 else None


def score_address(df: pd.DataFrame, vrow: dict) -> dict:
    out_base = {"withheld": False}
    dm = bool(df["dm_private"].any())
    A = df[df["addr_key"].notna() & ~df["withheld"]]
    boro_votes = [b for b in df["borough"].dropna() if b in CITY_OF_BORO]
    v_boro = vrow.get("v_borough") if vrow.get("v_borough") in CITY_OF_BORO else (
        max(set(boro_votes), key=boro_votes.count) if boro_votes else None)
    if dm or (A.empty and df["withheld"].any()):
        return {"withheld": True, "value": None, "display_value": v_boro, "confidence": 0.9 if v_boro else 0.0,
                "sources": sorted(set(df.loc[df["withheld"], "source"])), "obs_ids": sorted(set(df.loc[df["withheld"], "obs_id"])),
                "alternatives_n": 0, "reason": "address withheld (DIY 'DM for address' / DOS row): borough only",
                "lat": None, "lon": None, "flags": []}
    if A.empty:
        return {}
    groups = {}
    for key, g in A.groupby("addr_key"):
        src = []
        for r in g.itertuples(index=False):
            w = ADDR_W.get(r.tier, 0.2)
            if r.source in ORG_GOOD_ADDR:
                w = 0.6
            if not r.geo_ok:
                w *= 0.6
            if r.out_of_nyc:
                w *= 0.2
            src.append((r.source, w))
        geo = g[g["geo_ok"]]
        bins = geo["bin_n"].dropna()
        b = bins.mode().iloc[0] if len(bins) else None
        lat = geo["lat_n"].median() if len(geo) else g["lat_n"].median()
        lon = geo["lon_n"].median() if len(geo) else g["lon_n"].median()
        zips = (geo["zip_n"].dropna() if len(geo) and geo["zip_n"].notna().any() else g["zip_n"].dropna())
        groups[key] = {"src": src, "rows": g, "bin": b, "lat": lat, "lon": lon, "geo_ok": len(geo) > 0,
                       "zip": zips.mode().iloc[0] if len(zips) else None,
                       "tiers": set(g["tier"]), "sources": set(g["source"])}
    # same building lends half its support
    for k, g in groups.items():
        g["s"] = _src_sum(g["src"])
    for k, g in groups.items():
        g["s2"] = g["s"] + sum(0.5 * h["s"] for kk, h in groups.items()
                               if kk != k and g["bin"] and h["bin"] == g["bin"])
    order = sorted(groups, key=lambda k: -groups[k]["s2"])
    top = groups[order[0]]
    second = 0.0
    for k in order[1:]:
        h = groups[k]
        same_bldg = (top["bin"] and h["bin"] == top["bin"])
        d = hav(top["lat"], top["lon"], h["lat"], h["lon"])
        if same_bldg or (d is not None and d <= 60):
            continue
        second = h["s2"]
        break
    flags, why = [], []
    bins_all = {g["bin"] for g in groups.values() if g["bin"] and g["s"] >= 0.5}
    if len(bins_all) > 1:
        flags.append("multi_building")
    lat, lon = top["lat"], top["lon"]
    if lat is None or (isinstance(lat, float) and math.isnan(lat)):
        lat, lon = vrow.get("v_lat"), vrow.get("v_lon")
    if lat is not None and not (isinstance(lat, float) and math.isnan(lat)) and not in_nyc(lat, lon):
        flags.append("outside_nyc")
    if top["zip"] and not re.fullmatch(r"1(0[0-4]\d\d|1[0-6]\d\d)", top["zip"]):
        flags.append("outside_nyc")
    d_v = hav(lat, lon, vrow.get("v_lat"), vrow.get("v_lon"))
    if d_v is not None and d_v > 150:
        flags.append("far_from_venue_coords")
    # display form
    key = order[0]
    hn, st = key.split(" ", 1) if " " in key else ("", key)
    surfaces = []
    for r in top["rows"].itertuples(index=False):
        for raw in (r.street, r.address_raw):
            if isinstance(raw, str) and not NM.needs_case_fix(raw.split(",")[0]):
                h2, s2, _ = N.parse_addr(raw)
                if h2 == hn and s2 == st:
                    surfaces.append(raw.split(",")[0].strip())
    st_disp = fmt_street(st)
    unit = floor_of(list(top["rows"]["address_raw"]) + list(top["rows"]["street"]) + list(top["rows"]["unit"]))
    boro = BORO_BY_BIN.get(str(top["bin"])[:1]) if top["bin"] else None
    if not boro:
        bv = [b for b in top["rows"]["borough"].dropna() if b in CITY_OF_BORO]
        boro = max(set(bv), key=bv.count) if bv else v_boro
    city = CITY_OF_BORO.get(boro) if boro else None
    zp = top["zip"] or (vrow.get("v_zip") if isinstance(vrow.get("v_zip"), str) else None)
    line1 = f"{hn} {st_disp}".strip() + (f", {unit}" if unit else "")
    disp = line1 + (f", {city}, NY" if city else "") + (f" {zp}" if zp else "")
    value = f"{hn} {st}".strip() + (f" | {unit}" if unit else "") + f" | {boro or ''} | {zp or ''}"
    conf = conf_of(top["s2"], second, 1.2)
    tiers = top["tiers"]
    if not top["geo_ok"]:
        conf *= 0.85; why.append("not geocoder-confirmed")
    if tiers <= {"org_registry"} and not (top["sources"] & ORG_GOOD_ADDR):
        conf = min(conf, 0.35); why.append("org registry (mailing) only")
    if tiers <= {"event_permit", "building"}:
        conf = min(conf, 0.5)
    if "outside_nyc" in flags:
        conf = min(conf, 0.2)
    if "far_from_venue_coords" in flags:
        conf *= 0.8
    if "multi_building" in flags and second:
        why.append("several buildings")
    if not hn:
        conf = min(conf, 0.3); why.append("no house number")
    srcs = sorted(top["sources"])
    return {**out_base, "value": value, "display_value": disp, "confidence": round(conf, 4), "sources": srcs,
            "obs_ids": sorted(top["rows"]["obs_id"]), "alternatives_n": len(groups) - 1, "flags": sorted(set(flags)),
            "lat": None if lat is None or (isinstance(lat, float) and math.isnan(lat)) else round(float(lat), 6),
            "lon": None if lon is None or (isinstance(lon, float) and math.isnan(lon)) else round(float(lon), 6),
            "bin": top["bin"], "geo_ok": top["geo_ok"], "top": top["s2"], "second": second,
            "reason": clip(f"{len(srcs)} src ({','.join(sorted(tiers))}){'; BIN ' + str(top['bin']) if top['bin'] else ''}; "
                           + "; ".join(why + flags) + (f"; rival {second:.2f}" if second else ""), 200),
            "alts": [(k, round(groups[k]["s2"], 2)) for k in order[1:4]]}


# ------------------------------------------------------------------ PHONE --
def score_phone(df: pd.DataFrame, stop: set, shared: dict, site_chk: list[dict], vid: str, person: bool) -> dict:
    if df.empty and not site_chk:
        return {}
    site_tel, site_fax = set(), set()
    for c in site_chk:
        for k in ("tel_links",):
            try:
                site_tel |= set(json.loads(c.get(k) or "[]"))
            except ValueError:
                pass
        for k in ("ld_phone", "md_phone"):
            p = N.norm_phone(c.get(k))
            if p:
                site_tel.add(p)
        try:
            site_fax |= set(json.loads(c.get("fax_numbers") or "[]"))
        except ValueError:
            pass
    groups = defaultdict(lambda: {"src": [], "obs": set(), "sources": set(), "tiers": set()})
    for r in df.itertuples(index=False):
        g = groups[r.value]
        g["src"].append((r.source, PHONE_W.get(r.tier, 0.2)))
        g["obs"].add(r.obs_id); g["sources"].add(r.source); g["tiers"].add(r.tier)
    for p in site_tel:
        g = groups[p]
        g["src"].append(("site_check", 1.0)); g["sources"].add("site_check"); g["tiers"].add("site")
    scored = []
    for p, g in groups.items():
        s = _src_sum(g["src"])
        ac = p[2:5]
        rej, why = None, []
        site_ok = "site" in g["tiers"]
        if ("phone:" + p) in stop:
            rej = "stop-listed (shared by chain/agent/management)"
        elif p in site_fax:
            rej = "fax number"
        elif ac in TOLL_FREE and not site_ok:
            rej = "toll-free, not on venue site"
        elif ac not in NYC_AREA and len(g["sources"]) == 1 and not site_ok:
            rej = f"single-source out-of-area ({ac})"
        others = [x for x in shared.get(p, []) if x != vid]
        if others and not rej:
            s *= 0.6; why.append(f"also on {len(others)} other venue(s)")
            if len(g["sources"]) <= 1 and not site_ok:
                rej = "single-source number used by another venue"
        if ac not in NYC_AREA and ac not in TOLL_FREE and not rej:
            s *= 0.85 if ac in NEAR_AREA else 0.7; why.append(f"area {ac}")
        scored.append((0.0 if rej else s, p, g, rej, why))
    if not scored:
        return {}
    scored.sort(key=lambda x: -x[0])
    s, p, g, rej, why = scored[0]
    second = scored[1][0] if len(scored) > 1 else 0.0
    conf = conf_of(s, second, 1.4)
    if g["tiers"] <= {"licence", "licence_hist", "org_registry"}:
        why.append("licence/registry only")
    if person:
        conf = min(conf, 0.1); why.append("person-named entity (privacy)")
    if rej:
        conf = 0.0
    return {"value": p, "display_value": fmt_phone(p), "confidence": round(conf, 4),
            "sources": sorted(g["sources"]), "obs_ids": sorted(g["obs"]), "alternatives_n": len(scored) - 1,
            "top": s, "second": second, "rejected": rej,
            "reason": clip((rej + "; " if rej else "") + f"{len(g['sources'])} src ({','.join(sorted(g['tiers']))}); "
                           + "; ".join(why) + (f"; rival {second:.2f}" if second else ""), 200),
            "alts": [(q, round(x, 2), r) for x, q, _, r, _ in scored[1:4]]}


# ------------------------------------------------------------------ WEBSITE --
def score_website(df: pd.DataFrame, stop: set, sidx: dict, name_ns: list[str], person: bool) -> dict:
    W = df[df["site_key"].notna()]
    if W.empty:
        return {}
    groups = {}
    for key, g in W.groupby("site_key"):
        src = []
        for r in g.itertuples(index=False):
            w = OVERTURE_WEB_W if r.source == "overture" else WEB_W.get(r.tier, 0.2)
            src.append((r.source, w))
        urls = [clean_url(u) for u in g["value"]]
        urls = [u for u in urls if u]
        host = N.host_of(urls[0]) if urls else key.split("/")[0]
        chk = sidx.get(host) or sidx.get(key.split("/")[0])
        groups[key] = {"src": src, "rows": g, "urls": urls, "chk": chk, "host": host}
    scored = []
    for key, g in groups.items():
        s = _src_sum(g["src"])
        chk = g["chk"]
        stt = site_status(chk)
        texts = site_texts(chk)
        agree = any(name_in_texts(n, texts) for n in name_ns[:4]) if texts else False
        # other business: structured name / site name present and unrelated to every venue name
        strong = [x for x in ((chk or {}).get("ld_name"), (chk or {}).get("og_site_name")) if isinstance(x, str) and x.strip()]
        other = stt in ("live", "redirected") and bool(strong) and not agree and \
            not any(name_in_texts(n, strong) for n in name_ns[:8])
        rej, why = None, []
        if ("site:" + key) in stop and "/" not in key:
            rej = "chain/group or shared homepage"
        elif stt == "dead":
            rej = f"dead ({int(chk['status_code'])})"
        elif stt == "parked":
            rej = "parked / for sale"
        elif other:
            rej = "site names a different business"
        if stt in ("live", "redirected"):
            s += 1.0 if agree else 0.25
            why.append("live" + (", name matches" if agree else ", name not confirmed"))
            if stt == "redirected":
                why.append(f"redirects to {N.host_of(chk.get('final_url'))}")
        elif stt in ("blocked", "unknown", "unchecked"):
            why.append(f"site {stt}")
        if WIDGET_HOST_RX.match(g["host"] or ""):
            s *= 0.5; why.append("widget subdomain")
        scored.append((0.0 if rej else s, key, g, rej, why, stt, agree, other))
    scored.sort(key=lambda x: -x[0])
    s, key, g, rej, why, stt, agree, other = scored[0]
    second = scored[1][0] if len(scored) > 1 else 0.0
    conf = conf_of(s, second, 1.1)
    if stt not in ("live", "redirected"):
        conf *= 0.75
    if person:
        conf = min(conf, 0.1); why.append("person-named entity (privacy)")
    if rej:
        conf = 0.0
    chk = g["chk"] or {}
    if chk.get("check_source") == "display_sitecheck" and chk.get("final_url") and stt in ("live", "redirected"):
        url = chk["final_url"]
    else:
        u0 = sorted(g["urls"], key=lambda u: (0 if u.startswith("https") else 1, len(u)))[0] if g["urls"] else None
        url = u0
    if url and "/" not in key:     # single-tenant host: canonical homepage
        sp = re.match(r"(https?://[^/]+)", url)
        url = sp.group(1) + "/" if sp else url
    if url and url.startswith("http://") and chk.get("url", "").startswith("https://"):
        url = "https://" + url[7:]
    disp = re.sub(r"^https?://(www\.)?", "", url or "").rstrip("/") if url else None
    possibly_closed = any(x[7] for x in scored) or any(x[5] == "parked" for x in scored)
    return {"value": url, "display_value": disp, "confidence": round(conf, 4),
            "sources": sorted(set(g["rows"]["source"])), "obs_ids": sorted(g["rows"]["obs_id"]),
            "alternatives_n": len(scored) - 1, "site_status": stt, "name_agrees": agree, "rejected": rej,
            "possibly_closed": possibly_closed, "top": s, "second": second,
            "reason": clip((rej + "; " if rej else "") + f"{len(set(g['rows']['source']))} src; " + "; ".join(why) +
                           (f"; rival {second:.2f}" if second else ""), 200),
            "alts": [(k, round(x, 2), r) for x, k, _, r, *_ in scored[1:4]]}


WIDGET_HOST_RX = re.compile(r"^(order|shop|store|tickets?|book|booking|reservations?|menu|app|portal|secure|"
                            r"checkout|members?)\.", re.I)
