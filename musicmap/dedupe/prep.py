"""Stage 0-1: assign a role to every observation and normalize the matching fields.

Output: data/dedupe/work/recs.parquet (one row per observation, all 559k).
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from . import norm as N

ROOT = Path(__file__).resolve().parents[2]
OBS_GLOB = str(ROOT / "data/collect/observations/*.parquet")
OUT = ROOT / "data/dedupe"
WORK = OUT / "work"

# role per source: place = describes a business/place; civic = park/library/public facility;
# event_loc = permitted-event location strings; org = organisation-only evidence (grants, corps, IRS);
# bldg = building-level evidence keyed by BIN with no name.
ROLE = {
    **{s: "place" for s in [
        "overture", "osm", "dohmh", "nysla_active", "nysla_inactive", "nysla_pending", "dcwp_historical",
        "dcwp_issued", "sidewalk_cafe_hist", "venue_sites", "donyc", "donyc_sitemap", "dice", "dice_browse",
        "songkick", "ohmyrockness", "timeout", "bigapplejazz", "nycjazzrecord", "nycom", "dodiy",
        "cityparks_foundation", "musicbrainz", "wikipedia"]},
    **{s: "civic" for s in ["parks_permit_areas", "parks_structures", "parks_events_archive",
                            "parks_events_upcoming", "library_computer_centers", "queens_library",
                            "nycha_facilities"]},
    "nyc_permitted_events": "event_loc", "nyc_permitted_events_hist": "event_loc",
    **{s: "org" for s in ["nys_dos_corps", "dcla_programs", "dcla_cig", "nysca_grants", "irs_eo_bmf",
                          "dcla_orgs"]},
    "dob_jobs_bis": "bldg", "march_inspections": "bldg",
}
LISTINGISH = {"listing", "directory"}
PLACEHOLDER_RX = re.compile(
    r"^\s*(location tba|tba|tbd|tbc|secret location|undisclosed location|various( locations| venues)?|"
    r"multiple (locations|venues)|online|online event|virtual|livestream|zoom|to be announced|address on ticket|"
    r"manhattan|brooklyn|queens|bronx|the bronx|staten island|new york|new york,? ny|nyc|new york city|"
    r"brooklyn,? ny|queens,? ny)\s*$|\blocation tba\b|- multiple venues|\bsecret location\b", re.I)
WIKI_PLACE_RX = re.compile(r"venue|club|hall|theat|ballroom|church|arena|stadium|auditorium|bar\b|"
                           r"lounge|cabaret|amphithe|bandshell|museum|park|studio|center|centre|library", re.I)


def geohash(lat, lon, precision=7):
    if lat is None or lon is None or not np.isfinite(lat) or not np.isfinite(lon):
        return None
    base32 = "0123456789bcdefghjkmnpqrstuvwxyz"
    la, lo = [-90.0, 90.0], [-180.0, 180.0]
    out, bit, ch, even = [], 0, 0, True
    while len(out) < precision:
        rng, v = (lo, lon) if even else (la, lat)
        mid = (rng[0] + rng[1]) / 2
        if v > mid:
            ch |= 1 << (4 - bit)
            rng[0] = mid
        else:
            rng[1] = mid
        even = not even
        if bit < 4:
            bit += 1
        else:
            out.append(base32[ch])
            bit, ch = 0, 0
    return "".join(out)


def _ids(r) -> list[str]:
    s, rid = r["source"], r["source_record_id"]
    ex = N.jload(r["extras"]) or {}
    ids = []
    if s == "dohmh":
        ids.append(f"camis:{rid}")
    elif s.startswith("nysla"):
        ids.append(f"sla:{rid}")
        for l in N.jload(r["licenses"]) or []:
            if isinstance(l, dict) and l.get("legacy_serial"):
                ids.append(f"slaserial:{l['legacy_serial']}")
    elif s == "dice":
        ids.append(f"dice:{rid}")
    elif s == "songkick":
        ids.append(f"songkick:{rid}")
    elif s == "musicbrainz":
        ids.append(f"mb:{rid}")
        for l in ex.get("other_links") or []:
            m = re.search(r"wikidata\.org/wiki/(Q\d+)", (l or {}).get("url") or "")
            if m:
                ids.append(f"wd:{m.group(1)}")
    elif s == "osm":
        ids.append(f"osm:{rid}")
        t = ex.get("osm_tags") or {}
        if t.get("wikidata"):
            ids.append(f"wd:{t['wikidata']}")
    elif s == "wikipedia":
        ids.append(f"wd:{rid}")
    elif s in ("donyc", "donyc_sitemap"):
        ids.append(f"donyc:{rid}")
    elif s == "ohmyrockness":
        ids.append(f"omr:{rid}")
    elif s == "overture":
        ids.append(f"ovt:{rid}")
        for o in ex.get("overture_sources") or []:
            if isinstance(o, dict) and o.get("dataset") == "meta" and o.get("record_id"):
                ids.append(f"fb:{o['record_id']}")
    elif s in ("dcwp_historical", "dcwp_issued", "sidewalk_cafe_hist"):
        ids.append(f"dcwp:{str(rid).split('-')[0]}")
    elif s == "irs_eo_bmf":
        ids.append(f"ein:{rid}")
    elif s == "nys_dos_corps":
        ids.append(f"dos:{rid}")
    ids += N.ticket_ids(r["ticketing"])
    for k in N.social_keys(r["socials"]):
        if re.fullmatch(r"fb:\d{8,}", k):
            ids.append(k)          # numeric FB page id == Overture meta record id
    return sorted(set(ids))


def _lic_dates(lic_json):
    st, en, lid = [], [], []
    for l in N.jload(lic_json) or []:
        if isinstance(l, dict):
            if l.get("start"):
                st.append(str(l["start"])[:10])
            if l.get("end"):
                en.append(str(l["end"])[:10])
            if l.get("id"):
                lid.append(str(l["id"]))
    return (min(st) if st else None, max(en) if en else None, lid[0] if lid else None)


def run():
    WORK.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    df = con.execute(f"select * from read_parquet('{OBS_GLOB}', union_by_name=true)").df()
    print("observations", len(df))
    df["role"] = df["source"].map(ROLE).fillna("place")

    # row-level role overrides --------------------------------------------------
    lt = df["extras"].where(df["source"].isin(["dcwp_issued", "dcwp_historical"])).fillna("") \
        .str.contains('"license_type": "Individual"')
    df.loc[lt, "role"] = "private"                      # individual licensees: never stored as names
    # travelling amusement / fair operators: the business is the operator, not a place (iteration 2)
    op = df["source"].eq("dcwp_historical") & df["category_raw"].fillna("").str.contains(
        r"AMUSEMENT DEVICE (FAIR|PORTABLE)|PORTABLE AMUSEMENT|AMUSEMENT DEVICE FAIR", regex=True) & df["role"].eq("place")
    df.loc[op, "role"] = "operator"
    raw_name = df["dba"].where(df["dba"].notna() & (df["dba"].fillna("") != ""), df["name"])
    # parks event locations: "X (in Y Park),Z (in Y Park)" -> "X"
    pk = df["source"].isin(["parks_events_upcoming", "parks_events_archive"])
    raw_name = raw_name.where(~pk, raw_name.fillna("").str.split(",").str[0].str.replace(r"\s*\(in [^)]*\)", "",
                                                                                      regex=True).str.strip())
    ph = raw_name.fillna("").str.strip().map(lambda x: bool(PLACEHOLDER_RX.search(x))) & df["role"].eq("place")
    df.loc[ph, "role"] = "placeholder"
    wiki_noloc = (df["source"] == "wikipedia") & df["address_raw"].isna() & df["lat"].isna()
    wiki_place = df["category_raw"].fillna("").str.contains(WIKI_PLACE_RX)
    df.loc[wiki_noloc & ~wiki_place, "role"] = "ref_nonplace"
    vs_dead = (df["source"] == "venue_sites") & df["name"].isna()
    df.loc[vs_dead, "role"] = "placeholder"

    # names --------------------------------------------------------------------
    rooms = raw_name.map(N.split_room)
    df["name_n"] = raw_name.map(N.norm_name)
    df["name_base"] = [r[0] for r in rooms]
    df["room"] = [r[1] for r in rooms]
    df["legal_n"] = df["legal_name"].map(N.norm_name)
    df["alt_n"] = df["alt_names"].map(lambda s: sorted({N.norm_name(x) for x in (N.jload(s) or [])
                                                         if isinstance(x, str)} - {""}))
    df["core"] = df["name_n"].map(N.core)
    df["first_tok"] = [(c.split() or n.split() or [None])[0] for c, n in zip(df["core"], df["name_n"])]

    # address ------------------------------------------------------------------
    street_src = df["street"].where(df["street"].notna(), df["address_raw"])
    p = street_src.map(N.parse_addr)
    df["hn_raw"] = [x[0] for x in p]
    df["street_raw_n"] = [x[1] for x in p]
    df["unit"] = [x[2] for x in p]
    g = df["geo_label"].map(lambda s: N.parse_addr(s.split(",")[0]) if isinstance(s, str) else ("", "", None))
    df["hn_geo"] = [x[0] for x in g]
    df["street_geo_n"] = [x[1] for x in g]
    bad_bin = df["bin"].fillna("").str.fullmatch(r"\d000000")
    hn_ok = (df["hn_raw"] == "") | (df["hn_geo"] == "") | (df["hn_raw"].str.replace("-", "") ==
                                                            df["hn_geo"].str.replace("-", ""))
    st_ok = [not a or not b or bool(N.street_tokens(a) & N.street_tokens(b)) or a == b
             for a, b in zip(df["street_raw_n"], df["street_geo_n"])]
    src_geo = df["geo_match_type"].eq("source")
    df["geo_ok"] = df["bin"].notna() & ~bad_bin & (src_geo | (hn_ok & pd.Series(st_ok, index=df.index)))
    df["bin_n"] = df["bin"].where(df["geo_ok"])
    df["bbl_n"] = df["bbl"].where(df["geo_ok"] & ~df["bbl"].fillna("").str.fullmatch(r"\d0{9}"))
    use_geo = df["geo_ok"] & df["street_geo_n"].ne("")
    df["hn"] = df["hn_geo"].where(use_geo, df["hn_raw"])
    df["street_n"] = df["street_geo_n"].where(use_geo, df["street_raw_n"])
    df["addr_key"] = np.where((df["hn"] != "") & (df["street_n"] != ""), df["hn"] + " " + df["street_n"], None)
    lat = df["geo_lat"].where(df["geo_ok"] & df["geo_lat"].notna(), df["lat"])
    lon = df["geo_lon"].where(df["geo_ok"] & df["geo_lon"].notna(), df["lon"])
    inbox = lat.between(40.45, 40.95) & lon.between(-74.3, -73.65)
    df["lat_n"], df["lon_n"] = lat.where(inbox), lon.where(inbox)
    df["out_of_nyc"] = lat.notna() & ~inbox
    df["gh7"] = [geohash(a, b, 7) if a == a and a is not None else None for a, b in zip(df["lat_n"], df["lon_n"])]
    df["gh6"] = df["gh7"].str[:6]
    df["zip_n"] = df["zip"].where(df["zip"].fillna("").str.fullmatch(r"1[01]\d{3}"))
    # withheld addresses stay withheld (DOS rows / DIY "DM for address")
    withheld = df["extras"].fillna("").str.contains('street withheld|"private_or_dm_address": true')
    df.loc[withheld, ["hn", "street_n", "addr_key"]] = [None, None, None]

    # contacts / keys -------------------------------------------------------------
    df["phone_n"] = df["phone"].map(N.norm_phone)
    df["site"] = df["website"].map(N.site_key)
    df["host"] = df["website"].map(N.host_of)
    df["email_n"] = df["email"].fillna("").str.lower().str.strip().replace("", None)
    df["email_dom"] = df["email_n"].str.split("@").str[-1]
    df["socials_k"] = df["socials"].map(N.social_keys)
    df["ids"] = df.apply(_ids, axis=1)
    ld = df["licenses"].map(_lic_dates)
    df["lic_start"] = [x[0] for x in ld]
    df["lic_end"] = [x[1] for x in ld]
    df["lic_id"] = [x[2] for x in ld]
    df["lic_status"] = df["status_raw"]

    # evidence flags -------------------------------------------------------------
    me = df["music_evidence"].fillna("[]")
    df["music"] = (me != "[]").astype(int)
    df["excl"] = df["exclusion_signals"].map(lambda s: N.jload(s) or [])
    df["listingish"] = df["source_type"].isin(LISTINGISH)

    keep = ["obs_id", "source", "source_type", "source_record_id", "fetched_at", "role", "name", "legal_name",
            "dba", "category_raw", "name_n", "name_base", "room", "legal_n", "alt_n", "core", "first_tok", "hn", "street_n",
            "unit", "addr_key", "bin_n", "bbl_n", "geo_ok", "lat_n", "lon_n", "out_of_nyc", "gh7", "gh6",
            "zip_n", "borough", "phone_n", "site", "host", "email_n", "email_dom", "socials_k", "ids",
            "lic_start", "lic_end", "lic_id", "lic_status", "music", "dj_evidence", "excl", "listingish"]
    out = df[keep].copy()
    out.to_parquet(WORK / "recs.parquet", index=False)
    rc = out.groupby(["role"]).size()
    print(rc.to_string())
    by = out.groupby(["source", "role"]).size().rename("n").reset_index()
    by.to_csv(WORK / "role_counts.csv", index=False)
    print("geo_ok", out["geo_ok"].mean().round(3), "addr_key", out["addr_key"].notna().mean().round(3))
    return out


if __name__ == "__main__":
    run()
