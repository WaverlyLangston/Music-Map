"""Candidate values per in-scope venue and field, one row per observation × value, from the dedupe's
normalised records (data/dedupe/work/recs.parquet, rebuilt by `python -m musicmap.dedupe.prep` if missing).

Fields: name (name / dba / alt / legal), address, phone, website.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache

import duckdb
import pandas as pd

from ..dedupe import norm as N
from .common import DEDUPE, OBS_GLOB, TIER, WORK

EXTRA_PLATFORMS = re.compile(
    r"(^|\.)(lnk\.bio|linktr\.ee|linkin\.bio|beacons\.ai|kyd\.to|myshopify\.com|bio\.site|solo\.to|"
    r"tap\.bio|hoo\.be|withkoji\.com|allmylinks\.com|bit\.ly|ow\.ly|eventbrite\.[a-z.]+|dice\.fm|"
    r"ticketmaster\.com|seatgeek\.com|livenation\.com|ticketweb\.com|axs\.com|etix\.com|showclix\.com|"
    r"ticketfly\.com|universe\.com|tix\.com|tixr\.com|seetickets\.us|prekindle\.com|venuepilot\.co|"
    r"songkick\.com|bandsintown\.com|ra\.co|residentadvisor\.net|yelp\.com|facebook\.com|instagram\.com|"
    r"atgtickets\.com|telecharge\.com|broadway\.com|ovationtix\.com|smarttix\.com|ticketleap\.com|brownpapertickets\.com|"
    r"todaytix\.com|ticketsnow\.com|stubhub\.com|vividseats\.com|eventim\.us|"
    r"opentable\.com|resy\.com|sevenrooms\.com|tock\.com|exploretock\.com|toasttab\.com|square\.site|"
    r"squareup\.com|clover\.com|google\.com|goo\.gl|g\.co|maps\.app\.goo\.gl|wixsite\.com|"
    r"weebly\.com|godaddysites\.com|business\.site|sites\.google\.com|wordpress\.com|blogspot\.com|"
    r"tumblr\.com|carrd\.co|bandcamp\.com|soundcloud\.com|youtube\.com|tiktok\.com|twitter\.com|x\.com|"
    r"bsky\.app|threads\.net|patreon\.com|gofundme\.com|meetup\.com|partiful\.com|posh\.vip|"
    r"shotgun\.live|withfriends\.co|universe\.com|humanitix\.com|zeffy\.com|givebutter\.com|"
    r"donorbox\.org|wikipedia\.org|wikidata\.org|musicbrainz\.org|donyc\.com|ohmyrockness\.com|"
    r"timeout\.com|nycgo\.com|grubhub\.com|seamless\.com|doordash\.com|ubereats\.com|slicelife\.com|"
    r"menufy\.com|allmenus\.com|menupages\.com|chownow\.com|order\.online|beyondmenu\.com)$", re.I)
WIDGET_HOST = re.compile(r"^(order|shop|store|tickets?|events?|book|booking|reservations?|menu|app|portal|"
                         r"secure|checkout|my|members?)\.", re.I)


def is_platform(host: str | None) -> bool:
    return bool(host) and (bool(N.PLATFORM_HOSTS.search(host)) or bool(EXTRA_PLATFORMS.search(host)))


def _jl(s):
    if not isinstance(s, str) or not s:
        return []
    try:
        v = json.loads(s)
    except ValueError:
        return [s]
    return v if isinstance(v, list) else [v]


@lru_cache(maxsize=1)
def load() -> dict[str, pd.DataFrame]:
    recs_p = DEDUPE / "work/recs.parquet"
    if not recs_p.exists():
        from ..dedupe import prep
        prep.run()
    con = duckdb.connect()
    con.execute(f"create table v as select venue_id, entity_kind, status, borough v_borough, zip v_zip, lat v_lat, "
                f"lon v_lon, bin v_bin from '{DEDUPE}/venues.parquet' where music_candidate")
    con.execute(f"create table l as select l.obs_id, l.venue_id, l.role link_role, l.method link_method "
                f"from '{DEDUPE}/links.parquet' l join v using(venue_id)")
    con.execute(f"""create table o as select o.obs_id, o.alt_names, o.address_raw, o.street, o.city, o.geo_label,
                    o.geo_match_type, o.website, o.phone phone_raw, o.extras, o.status_raw, o.fetched_at, o.lat, o.lon,
                    o.geo_lat, o.geo_lon, o.zip zip_raw, o.bin bin_raw
                    from '{OBS_GLOB}' o semi join l using(obs_id)""")
    con.execute(f"create table r as select * exclude (fetched_at) from '{recs_p}' semi join l using(obs_id)")
    M = con.execute("select * from l join v using(venue_id) join r using(obs_id) join o using(obs_id)").df()
    for c in M.columns:
        if M[c].dtype == object or str(M[c].dtype) in ("str", "string"):
            M[c] = M[c].astype(object).where(M[c].notna(), None)
    M["tier"] = M["source"].map(TIER).fillna("other")
    def _oc(ex):
        m = re.search(r'"confidence":\s*([0-9.]+)', ex or "")
        return float(m.group(1)) if m else None
    M["ovt_conf"] = [(_oc(e) if s == "overture" else None) for s, e in zip(M["source"], M["extras"])]
    M["withheld"] = M["extras"].fillna("").str.contains('street withheld|"private_or_dm_address": true')
    M["dm_private"] = M["extras"].fillna("").str.contains('"private_or_dm_address": true')
    base = ["venue_id", "entity_kind", "obs_id", "source", "tier", "role", "link_role", "lic_start", "lic_end",
            "lic_status", "status_raw", "fetched_at", "category_raw", "ovt_conf"]

    # ---------------- names
    rows = []
    for t in M.itertuples(index=False):
        if t.role in ("bldg", "private", "placeholder"):
            continue
        site_ld = t.source == "venue_sites" and bool(re.search(r"\(", t.category_raw or ""))
        cands = []
        if t.source == "venue_sites":
            if site_ld and t.name:
                cands.append(("ld_name", t.name))
        else:
            if t.name:
                cands.append(("name", t.name))
            if t.dba and t.dba != t.name:
                cands.append(("dba", t.dba))
            for a in _jl(t.alt_names):
                if isinstance(a, str) and a.strip():
                    cands.append(("alt", a))
            if t.legal_name and t.legal_name not in (t.name, t.dba):
                cands.append(("legal", t.legal_name))
        for kind, val in cands:
            rows.append({**{k: getattr(t, k) for k in base}, "kind": kind, "value": str(val).strip()})
    names = pd.DataFrame(rows)

    # ---------------- addresses
    A = M[M["role"].isin(["place", "civic", "org", "bldg", "operator", "event_loc"])].copy()
    from . import addr as AD
    hs = []
    for t in A.itertuples(index=False):
        hn = st = ""
        if t.geo_ok and isinstance(t.geo_label, str):
            hn, st = AD.parse(t.geo_label)
        if not hn:
            for raw in (t.street, t.address_raw):
                if isinstance(raw, str):
                    hn, st = AD.parse(raw)
                    if hn:
                        break
        hs.append((hn, st))
    A["hn"] = [h for h, _ in hs]
    A["street_n"] = [s_ for _, s_ in hs]
    A["addr_key"] = [f"{AD.hn_key(h)} {s_}" if h and s_ else None for h, s_ in hs]
    A.loc[A["withheld"], "addr_key"] = None
    A["has_street"] = A["addr_key"].notna()
    addr = A[base + ["addr_key", "hn", "street_n", "unit", "geo_ok", "bin_n", "bbl_n", "lat_n", "lon_n", "zip_n",
                     "borough", "out_of_nyc", "address_raw", "street", "city", "geo_label", "geo_match_type",
                     "withheld", "dm_private", "has_street", "v_lat", "v_lon", "v_bin", "v_borough", "v_zip",
                     "geo_lat", "geo_lon", "lat", "lon"]].copy()

    # ---------------- phones
    P = M[M["phone_n"].notna() & ~M["role"].isin(["bldg", "private", "placeholder"])]
    phone = P[base + ["phone_n", "phone_raw"]].rename(columns={"phone_n": "value"}).copy()

    # ---------------- websites (raw URLs; platform hosts kept but flagged)
    W = M[M["website"].notna() & ~M["role"].isin(["bldg", "private", "placeholder"])].copy()
    W["host"] = W["website"].map(N.host_of)
    W["platform"] = W["host"].map(is_platform)
    W["site_key"] = [None if p else N.site_key(u) for u, p in zip(W["website"], W["platform"])]
    website = W[base + ["website", "host", "platform", "site_key"]].rename(columns={"website": "value"}).copy()

    V = con.execute("select * from v").df()
    return {"name": names, "address": addr, "phone": phone, "website": website, "venues": V, "members": M}


def key_spread() -> pd.DataFrame:
    """Citywide spread of phone and website keys across *all* venues (not only music candidates):
    venues per key, distinct locations, name groups, spread in metres. Mirrors dedupe keys.py stop rules."""
    con = duckdb.connect()
    recs_p = DEDUPE / "work/recs.parquet"
    df = con.execute(f"""
        with k as (
          select r.obs_id, 'phone:'||phone_n key, name_n, coalesce(bin_n, addr_key, gh6) loc, lat_n, lon_n
            from '{recs_p}' r where phone_n is not null and role in ('place','civic','operator')
          union all
          select r.obs_id, 'site:'||site, name_n, coalesce(bin_n, addr_key, gh6), lat_n, lon_n
            from '{recs_p}' r where site is not null and role in ('place','civic','operator'))
        select key, count(*) n_obs, count(distinct venue_id) n_venues, count(distinct loc) n_loc,
               list(distinct name_n) names,
               6371000*2*asin(sqrt(pow(sin(radians(max(lat_n)-min(lat_n))/2),2)
                 + cos(radians(min(lat_n)))*cos(radians(max(lat_n)))*pow(sin(radians(max(lon_n)-min(lon_n))/2),2))) spread_m,
               list(distinct venue_id) venue_ids
        from k join '{DEDUPE}/links.parquet' using(obs_id) group by key""").df()
    from ..dedupe.keys import name_groups
    df["n_names"] = df["names"].map(lambda ns: name_groups([x for x in list(ns)[:60] if x]))
    df["stop"] = (df["n_loc"] >= 3) | (df["n_names"] >= 4) | (df["spread_m"].fillna(0) > 300)
    return df.drop(columns=["names"])
