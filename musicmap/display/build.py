"""Assemble display_fields / venue_display / site_checks parquet and the DuckDB `venue_map` view."""
from __future__ import annotations

import json
import re
import time

import duckdb
import numpy as np
import pandas as pd

from ..dedupe import norm as N
from . import names as NM
from . import score as S
from .candidates import key_spread, load
from .common import OUT, REVIEW, WORK, clip
from .sitecheck import clean_url, combine

FIELDS = ["name", "address", "phone", "website"]
DEFAULT_T = {"name": 0.6, "address": 0.6, "phone": 0.6, "website": 0.6, "coords": 0.6}


def thresholds() -> dict:
    p = REVIEW / "thresholds.json"
    return {**DEFAULT_T, **(json.loads(p.read_text())["thresholds"] if p.exists() else {})}


def run(write: bool = True) -> tuple[pd.DataFrame, pd.DataFrame]:
    t0 = time.time()
    C = load()
    OUT.mkdir(parents=True, exist_ok=True); WORK.mkdir(parents=True, exist_ok=True)
    SC = combine()
    sidx = S.site_index(SC)
    ks = key_spread()
    stop = set(ks.loc[ks["stop"], "key"])
    site_venues = {k: int(n) for k, n in zip(ks["key"], ks["n_venues"]) if k.startswith("site:")}
    shared = {k[6:]: list(v) for k, v, n in zip(ks["key"], ks["venue_ids"], ks["n_venues"])
              if k.startswith("phone:") and n >= 2}
    T = thresholds()
    V = C["venues"].set_index("venue_id")
    by = {f: C[f].groupby("venue_id") for f in ("name", "address", "phone", "website")}
    groups = {f: {k: g for k, g in by[f]} for f in by}
    rows, vrows, extra = [], [], []
    empty = {f: C[f].iloc[0:0] for f in by}
    for vid, v in V.iterrows():
        kind = v["entity_kind"]
        vrow = v.to_dict()
        Wd = groups["website"].get(vid, empty["website"])
        hosts = {N.host_of(u) for u in Wd.loc[Wd["site_key"].notna(), "value"]} - {None}
        chks, seen = [], set()
        for u, k in zip(Wd["value"], Wd["site_key"]):
            if not isinstance(k, str):
                continue
            c = S.lookup_check(sidx, clean_url(u), k)
            if c is not None and id(c) not in seen:
                seen.add(id(c)); chks.append(c)
        site_txt = [t for c in chks for t in S.site_texts(c)]
        site_ld = [x for c in chks for x in (c.get("ld_name"), c.get("og_site_name")) if isinstance(x, str) and x.strip()]
        site_ld += [re.split(r"\s+[|–—\-:•·]\s+", c["title"])[0] for c in chks if isinstance(c.get("title"), str)]
        nm = S.score_names(groups["name"].get(vid, empty["name"]), kind, site_txt, site_ld)
        person = bool(nm.get("person"))
        res = {"name": nm}
        if kind == "event_location":
            ad = S.score_address(groups["address"].get(vid, empty["address"]), vrow)
            # permit-location strings: only a real, geocoded street address is "clearly supported"
            if ad and not ad.get("geo_ok"):
                ad["confidence"] = min(ad["confidence"], 0.3)
            res["address"] = ad
            res["phone"], res["website"] = {}, {}
        else:
            own_chks = [c for c in chks if site_venues.get("site:" + (c.get("host_k") or ""), 0) < 3]   # not a chain homepage
            agree = bool(nm) and any(S.name_in_texts(n, S.site_texts(c)) for c in own_chks
                                     for n in [nm["value"]] + [a for a, _ in nm.get("alts", [])[:2]])
            res["address"] = S.score_address(groups["address"].get(vid, empty["address"]), vrow, agree or not chks)
            res["phone"] = S.score_phone(groups["phone"].get(vid, empty["phone"]), stop, shared, own_chks, vid, person, agree)
            names_n = [nm["value"]] + [a for a, _ in nm.get("alts", [])] if nm else []
            P_ = groups["phone"].get(vid, empty["phone"])
            A_ = groups["address"].get(vid, empty["address"])
            res["website"] = S.score_website(Wd, site_venues, sidx, names_n, person, set(P_["value"]),
                                             set(A_["addr_key"].dropna()))
        ad0 = res.get("address") or {}
        if kind == "organization_only" and ad0 and not ad0.get("withheld") and \
                set(ad0.get("sources", [])) <= {"irs_eo_bmf", "dcla_orgs", "dcla_programs", "dcla_cig", "nysca_grants", "nys_dos_corps"}:
            ad0["confidence"] = min(ad0["confidence"], 0.4)
            ad0["reason"] = clip("registry mailing address only (may be a residence); " + ad0["reason"])
        if v["status"] == "closed":
            for f in ("phone", "website"):
                if res.get(f):
                    res[f]["confidence"] = min(res[f]["confidence"], 0.5)
                    res[f]["reason"] = clip("venue closed; " + res[f]["reason"])
        if person and res["address"] and kind != "event_location":
            # a person-named entity: its address is likely a home or office; keep borough only
            res["address"]["confidence"] = min(res["address"]["confidence"], 0.1)
            res["address"]["reason"] = clip("person-named entity (privacy); " + res["address"]["reason"])
        flags = set()
        for f in FIELDS:
            r = res.get(f) or {}
            if not r:
                rows.append({"venue_id": vid, "field": f, "value": None, "display_value": None, "confidence": 0.0,
                             "show": False, "sources": [], "obs_ids": [], "method": "rule", "reason": "no candidate",
                             "alternatives_n": 0})
                continue
            extra.append({"venue_id": vid, "field": f, "top": float(r.get("top", 0) or 0),
                          "second": float(r.get("second", 0) or 0), "alts": json.dumps(r.get("alts", []), default=str),
                          "rejected": r.get("rejected"), "site_status": r.get("site_status"),
                          "name_agrees": r.get("name_agrees"), "flags": json.dumps(r.get("flags", []))})
            thr = T[f]
            if f == "name" and kind in ("event_location", "organization_only"):
                thr = 0.3      # not map pins: a clean, non-person name is enough (brief: "give them a name")
            show = r["confidence"] >= thr and r.get("display_value") is not None
            if f == "name" and person:
                show = False
            method = "rule"
            if f == "website" and r.get("site_status") in ("live", "redirected") and r.get("name_agrees"):
                method = "fetch_confirmed"
            if f == "phone" and "site_check" in r.get("sources", []):
                method = "fetch_confirmed"
            rows.append({"venue_id": vid, "field": f, "value": r.get("value"), "display_value": r.get("display_value"),
                         "confidence": float(r["confidence"]), "show": bool(show), "sources": list(r["sources"]),
                         "obs_ids": [str(x) for x in r["obs_ids"]][:200], "method": method,
                         "reason": clip(r["reason"], 200), "alternatives_n": int(r.get("alternatives_n", 0))})
        ad = res["address"] or {}
        withheld = bool(ad.get("withheld"))
        lat, lon = ad.get("lat"), ad.get("lon")
        a_show = any(x["show"] for x in rows[-4:] if x["field"] == "address")
        rows.append({"venue_id": vid, "field": "coords",
                     "value": f"{lat:.6f},{lon:.6f}" if lat is not None else None,
                     "display_value": f"{lat:.5f},{lon:.5f}" if lat is not None else None,
                     "confidence": float(ad.get("confidence", 0.0)) if lat is not None else 0.0,
                     "show": bool(lat is not None and a_show and not withheld),
                     "sources": list(ad.get("sources", [])), "obs_ids": [str(x) for x in ad.get("obs_ids", [])][:200],
                     "method": "rule", "reason": clip("pin of the chosen address" if lat is not None else "no coordinates"),
                     "alternatives_n": 0})
        flags |= set(ad.get("flags", []))
        pc = bool(nm.get("closed_hint")) or bool((res.get("website") or {}).get("possibly_closed"))
        conflict_name = nm and nm.get("second", 0) > 0.6 * nm.get("top", 1)
        needs = bool(flags & {"multi_building", "far_from_venue_coords", "outside_nyc"}) or pc or person or \
            bool(conflict_name)
        vrows.append({"venue_id": vid, "entity_kind": kind, "status": v["status"], "possibly_closed": pc,
                      "address_withheld": withheld, "needs_review": needs, "person_named": person,
                      "flags": sorted(flags), "site_status": (res.get("website") or {}).get("site_status")})
    F = pd.DataFrame(rows)
    VD = pd.DataFrame(vrows)
    piv_v = F.pivot(index="venue_id", columns="field", values="display_value")
    piv_s = F.pivot(index="venue_id", columns="field", values="show")
    piv_c = F.pivot(index="venue_id", columns="field", values="confidence")
    for f in FIELDS:
        VD[f] = VD["venue_id"].map(piv_v[f].where(piv_s[f].astype(bool)))
        VD[f"{f}_confidence"] = VD["venue_id"].map(piv_c[f]).astype(float)
    co = F[F["field"] == "coords"].set_index("venue_id")
    VD["lat"] = VD["venue_id"].map(co["value"].where(co["show"]).map(lambda s: float(s.split(",")[0]) if isinstance(s, str) else None))
    VD["lon"] = VD["venue_id"].map(co["value"].where(co["show"]).map(lambda s: float(s.split(",")[1]) if isinstance(s, str) else None))
    VD["borough"] = VD["venue_id"].map(V["v_borough"])
    # withheld: the display address is the borough only
    if write:
        F.to_parquet(OUT / "display_fields.parquet", index=False)
        pd.DataFrame(extra).to_parquet(WORK / "field_extra.parquet", index=False)
        VD.to_parquet(OUT / "venue_display.parquet", index=False)
        SC.drop(columns=[c for c in ("host_k",) if c in SC.columns]).to_parquet(OUT / "site_checks.parquet", index=False)
        db()
    print(f"display build: {len(VD)} venues, {len(F)} field rows in {time.time() - t0:.0f}s")
    return F, VD


def db():
    p = OUT / "display.duckdb"
    p.unlink(missing_ok=True)
    con = duckdb.connect(str(p))
    for t in ("display_fields", "venue_display", "site_checks"):
        con.execute(f"create table {t} as select * from '{OUT / (t + '.parquet')}'")
    con.execute("""create view venue_map as
        select venue_id, entity_kind, status, name, address, phone, website, lat, lon, borough,
               possibly_closed, address_withheld
        from venue_display
        where entity_kind in ('business', 'outdoor_or_civic_place') and name is not null
          and (lat is not null or address_withheld)""")
    con.close()


if __name__ == "__main__":
    run()
