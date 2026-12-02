"""Stage 6: business-versus-building rules on top of Splink + deterministic keys.

Every candidate pair (Splink p >= 0.01, or a deterministic key link) gets features and a decision:
  match / nonmatch / cannot (cannot-link) / successor / borderline / defer_noloc
with the deciding party (key, splink, rule) and a short reason. Borderline pairs go to Claude review.
"""
from __future__ import annotations

import math
import re

import numpy as np
import pandas as pd

from . import norm as N
from .keys import load_places
from .prep import WORK

T_HI, T_LO = 0.9, 0.05            # recalibrated after review; see METHODS.md
LIC_SOURCES = {"nysla_active", "nysla_inactive", "nysla_pending", "dcwp_historical", "dcwp_issued",
               "sidewalk_cafe_hist"}


IDF: dict[str, float] = {}
STOP: set[str] = set()
IDF_MAX = 12.0


def build_idf(names) -> None:
    from collections import Counter
    df = Counter()
    n = 0
    for nm in names:
        if nm:
            n += 1
            df.update(set(nm.split()))
    IDF.clear()
    for t, c in df.items():
        IDF[t] = math.log(n / c)
    global IDF_MAX
    IDF_MAX = math.log(n)


def _idf(t):
    return IDF.get(t, IDF_MAX)


def idf_feats(a: str, b: str) -> tuple[float, float, float]:
    """IDF-weighted (jaccard, containment, shared idf mass) over name tokens."""
    if not a or not b:
        return 0.0, 0.0, 0.0
    if a.replace(" ", "") == b.replace(" ", ""):
        w = sum(_idf(t) for t in set(a.split()))
        return 1.0, 1.0, w
    ta, tb = set(a.split()), set(b.split())
    ca, cb = a.replace(" ", ""), b.replace(" ", "")
    short, long_ = (ca, cb) if len(ca) <= len(cb) else (cb, ca)
    if len(short) >= 6 and short in long_:
        ws = sum(_idf(t) for t in (ta if len(ca) <= len(cb) else tb))
        wl = sum(_idf(t) for t in (tb if len(ca) <= len(cb) else ta))
        return ws / max(wl, ws), 1.0, ws
    # fuzzy token alignment for typos / plurals
    shared = ta & tb
    for x in ta - shared:
        for y in tb - shared:
            if len(x) >= 4 and len(y) >= 4 and (x.rstrip("s") == y.rstrip("s") or N.fuzz.ratio(x, y) >= 85):
                shared = shared | {x}
                tb = (tb - {y}) | {x}
                break
    ws = sum(_idf(t) for t in shared)
    wa, wb = sum(_idf(t) for t in ta), sum(_idf(t) for t in tb)
    wu = wa + wb - ws
    return (ws / wu if wu else 0.0), (ws / min(wa, wb) if min(wa, wb) else 0.0), ws


def best_idf(a, b):
    best = (0.0, 0.0, 0.0)
    for x in _names(a):
        for y in _names(b):
            f = idf_feats(x, y)
            if (f[0], f[1]) > (best[0], best[1]):
                best = f
    return best


def _names(r):
    out = [r.name_n]
    if r.legal_n:
        out.append(r.legal_n)
    if r.name_base and r.name_base != r.name_n:
        out.append(r.name_base)
    out += [a for a in (list(r.alt_n) if r.alt_n is not None else [])][:4]
    return [x for x in out if x]


def best_sim(a, b) -> float:
    return max((N.name_sim(x, y) for x in _names(a) for y in _names(b)), default=0.0)


def alias_ev(a, b) -> str | None:
    if a.name_base and a.name_base == b.name_base and (a.room or b.room):
        return "room/stage suffix"
    for x in _names(a):
        for y in _names(b):
            if N.contains(x, y):
                return "name contains other"
    if a.legal_n and b.legal_n and a.legal_n == b.legal_n:
        return "same legal name"
    if a.legal_n and N.name_sim(a.legal_n, b.name_n) >= 0.9 or b.legal_n and N.name_sim(b.legal_n, a.name_n) >= 0.9:
        return "DBA vs legal name"
    return None


def dist(a, b):
    if a.lat_n is None or b.lat_n is None or (isinstance(a.lat_n, float) and math.isnan(a.lat_n)) \
            or (isinstance(b.lat_n, float) and math.isnan(b.lat_n)):
        return None
    p = math.pi / 180
    d = 0.5 - math.cos((b.lat_n - a.lat_n) * p) / 2 + math.cos(a.lat_n * p) * math.cos(b.lat_n * p) * \
        (1 - math.cos((b.lon_n - a.lon_n) * p)) / 2
    return 12742000 * math.asin(math.sqrt(max(d, 0)))


def has_loc(a) -> bool:
    return bool((a.lat_n is not None and not (isinstance(a.lat_n, float) and math.isnan(a.lat_n)))
                or a.bin_n or a.addr_key)


def lic_period(a):
    if a.source not in LIC_SOURCES or not a.lic_start:
        return None
    end = a.lic_end or ("9999-12-31" if (a.lic_status or "").lower().startswith(("active", "pending")) else None)
    return (a.lic_start, end or a.lic_start)


SCHEDULE_RX = __import__("re").compile(r"(monday|tuesday|wednesday|thursday|friday|saturday|sunday|nightly|weekends?)"
                                       r"|^jazz:|check schedule|/", __import__("re").I)
ADD_BAR_RX = __import__("re").compile(r"^\s*[\{(]|\badd(itiona)?l?\.? bar\b|^addl\b|legitimate theatre\)", __import__("re").I)
LIBRARY_SRC = {"library_computer_centers", "queens_library"}
NON_PLACE_LIC = ("AMUSEMENT", "BINGO", "GAMES OF CHANCE", "RAFFLE", "FAIR")


def _primary(r):
    return [x for x in {r.name_n, r.legal_n, r.name_base} if x]


def rare_shared(a, b) -> float:
    best = 0.0
    for x in _primary(a):
        for y in _primary(b):
            sh = set(x.split()) & set(y.split())
            if sh:
                best = max(best, max(_idf(t) for t in sh))
    return best


def features(a, b, p, key):
    d = dist(a, b)
    same_bin = bool(a.bin_n and a.bin_n == b.bin_n)
    same_addr = bool(a.addr_key and a.addr_key == b.addr_key)
    same_bbl = bool(a.bbl_n and a.bbl_n == b.bbl_n)
    same_bldg = same_bin or same_addr or (d is not None and d < 30)
    ns = best_sim(a, b)
    ij, ic, iw = best_idf(a, b)
    al = alias_ev(a, b)
    if al == "name contains other" and not (ic >= 0.9 and iw >= 8):
        al = None                      # containment of common words only (e.g. "park slope ...")
    pa, pb = lic_period(a), lic_period(b)
    overlap = None
    if pa and pb:
        overlap = pa[0] <= pb[1] and pb[0] <= pa[1]
    return dict(dist=d, same_bin=same_bin, same_addr=same_addr, same_bbl=same_bbl, same_bldg=same_bldg,
                ns=round(ns, 3), idf_j=round(ij, 3), idf_c=round(ic, 3), idf_w=round(iw, 2),
                alias=al, lic_overlap=overlap,
                lic_biz=(a.source in LIC_SOURCES) != (b.source in LIC_SOURCES),
                rare=round(rare_shared(a, b), 2),
                idf_c1=round(max((idf_feats(x, y)[1] for x in _primary(a) for y in _primary(b)), default=0.0), 3),
                diff_sites=bool(a.site and b.site and a.site != b.site),
                nonplace_lic=any(k in str(a.category_raw or "").upper() + str(b.category_raw or "").upper()
                                 for k in NON_PLACE_LIC),
                same_src=a.source == b.source, src=f"{min(a.source, b.source)}|{max(a.source, b.source)}",
                same_phone=bool(a.phone_n and a.phone_n == b.phone_n),
                same_site=bool(a.site and a.site == b.site),
                noloc=not (has_loc(a) and has_loc(b)), p=p, key=key)


SCHOOL_RX = re.compile(r"^(ps|is|ms|jhs) (\d+)\b")


def decide(f, a, b) -> tuple[str, str, str]:
    """returns (decision, party, reason)."""
    named_alias = f["alias"] is not None
    strong_name = f["idf_j"] >= 0.75 or named_alias
    if f["key"] and f["noloc"]:
        return "match", "key", f"shared key {f['key'][:80]} (one side has no location)"
    if f["noloc"]:
        return "defer_noloc", "rule", "one side has no location; name-only attach step"
    diff_lic = a.lic_id and b.lic_id and a.lic_id != b.lic_id
    same_licensee = bool(a.legal_n and b.legal_n and a.legal_n == b.legal_n)
    if f["lic_overlap"] is True and diff_lic and f["same_bldg"] and f["idf_j"] < 0.5 and not named_alias \
            and not f["same_phone"] and not same_licensee:
        return "cannot", "rule", "two different licences active at the same time at one premises"
    if f["lic_overlap"] is False and f["same_bldg"] and f["idf_j"] < 0.5 and not named_alias:
        return "successor", "rule", "non-overlapping licences, different names, same premises"
    if f["dist"] is not None and f["dist"] > 300 and not f["same_bin"] and not f["same_addr"]:
        return "nonmatch", "rule", f"{f['dist']:.0f} m apart"
    if f["key"]:
        return "match", "key", f"shared key {f['key'][:80]}"
    close = f["same_bldg"] or (f["dist"] is not None and f["dist"] <= 30)
    # iteration 3 rules ----------------------------------------------------------------------
    if a.source == "nycha_facilities" and b.source == "nycha_facilities" and a.addr_key != b.addr_key:
        return "nonmatch", "rule", "different NYCHA facilities (same development name, different address)"
    if f["same_addr"] and (bool(SCHEDULE_RX.search(a.name or "")) and a.source_type == "directory"
                           or bool(SCHEDULE_RX.search(b.name or "")) and b.source_type == "directory"):
        return "match", "rule", "directory row whose name is schedule text, same address"
    sla = {"nysla_active", "nysla_inactive", "nysla_pending"}
    vessel = "vessel" in f"{a.category_raw} {b.category_raw}".lower()
    if a.source in sla and b.source in sla and close and a.legal_n and a.legal_n == b.legal_n and not vessel:
        return "match", "rule", "SLA licences with the same licensee at the same premises (rooms/additional bars)"
    if close and not vessel and ((a.source in sla and ADD_BAR_RX.search(f"{a.name} {a.category_raw}")) or
                  (b.source in sla and ADD_BAR_RX.search(f"{b.name} {b.category_raw}"))) and \
            (f["idf_j"] >= 0.2 or f["same_phone"] or (a.legal_n and b.legal_n and a.legal_n == b.legal_n)):
        return "match", "rule", "additional-bar licence attached to the venue at the same premises"
    is_lib = lambda r: r.source in LIBRARY_SRC or "library" in str(r.category_raw or "").lower()
    if is_lib(a) and is_lib(b) and (f["same_bldg"] or (f["dist"] is not None and f["dist"] <= 60)) and \
            f["rare"] >= 4.5:
        return "match", "rule", "library branch records at the same place sharing the branch name"

    # iteration 4: the same numbered public school at the same place
    ma, mb = SCHOOL_RX.match(a.name_n or ""), SCHOOL_RX.match(b.name_n or "")
    if ma and mb and ma.groups() == mb.groups() and close:
        return "match", "rule", "same numbered NYC school at the same place"
    # iteration 4: the same own website and the same phone at the same place
    if f["same_site"] and f["same_phone"] and close and not f["nonplace_lic"]:
        return "match", "rule", "same website and phone at the same place"
    # iteration 2: licence under the operating company's name + the business it operates
    if f["lic_biz"] and f["same_phone"] and close and not f["nonplace_lic"]:
        return "match", "rule", "same phone and building: licence entity vs business (DBA vs legal)"
    # iteration 2: a very rare name token shared by two records at the same place
    if close and f["rare"] >= 7.5 and f["idf_c1"] >= 0.6 and f["p"] >= 0.9 and not f["diff_sites"]:
        return "match", "rule", f"same place + shared rare name token (idf {f['rare']:.1f})"
    if f["same_bldg"] and f["ns"] < 0.5 and f["idf_j"] < 0.3 and not named_alias and not (f["same_phone"] or f["same_site"]):
        return "nonmatch", "rule", f"same building, different names ({f['ns']:.2f}), no alias evidence"
    if f["diff_sites"] and f["idf_j"] < 0.9 and not named_alias:
        return "borderline", "splink", f"different own websites; p={f['p']:.3f} name {f['ns']:.2f}"
    if f["p"] >= T_HI and strong_name and (f["same_bldg"] or (f["dist"] is not None and f["dist"] <= 100)
                                          or f["same_bbl"]):
        return "match", "splink", f"p={f['p']:.3f} name {f['ns']:.2f}{' ' + f['alias'] if named_alias else ''}"
    if f["p"] < T_LO and not (f["same_phone"] or f["same_site"]):
        return "nonmatch", "splink", f"p={f['p']:.3f}"
    if f["ns"] < 0.35 and f["idf_j"] < 0.2 and not named_alias and not (f["same_phone"] or f["same_site"]):
        return "nonmatch", "rule", f"names unrelated ({f['ns']:.2f})"
    return "borderline", "splink", f"p={f['p']:.3f} name {f['ns']:.2f} d={f['dist'] if f['dist'] is None else round(f['dist'])}"


class R:
    def __init__(self, d):
        self.__dict__.update(d)


def run(iteration: int = 1):
    p = load_places()
    build_idf(p["name_n"].tolist())
    STOP.clear()
    if (WORK / "stop_keys.csv").exists():
        STOP.update(pd.read_csv(WORK / "stop_keys.csv", header=None)[0])
    recs = {r["obs_id"]: R(r) for r in p.to_dict("records")}
    sp = pd.read_parquet(WORK / "splink_pairs.parquet")
    ke = pd.read_parquet(WORK / "key_edges.parquet")
    pairs = {}
    for l, r, pr in zip(sp["unique_id_l"], sp["unique_id_r"], sp["match_probability"]):
        pairs[(min(l, r), max(l, r))] = [float(pr), None]
    for l, r, k in zip(ke["l"], ke["r"], ke["keys"]):
        pairs.setdefault((min(l, r), max(l, r)), [None, None])[1] = k
    rows = []
    for (l, r), (pr, k) in pairs.items():
        a, b = recs.get(l), recs.get(r)
        if a is None or b is None:
            continue
        f = features(a, b, pr if pr is not None else 0.0, k)
        dec, party, why = decide(f, a, b)
        rows.append(dict(obs_l=l, obs_r=r, **f, decision=dec, party=party, reason=why[:200], iteration=iteration))
    out = pd.DataFrame(rows)
    out.to_parquet(WORK / "pairs.parquet", index=False)
    print(out.groupby(["decision", "party"]).size().to_string())
    return out


if __name__ == "__main__":
    run()
