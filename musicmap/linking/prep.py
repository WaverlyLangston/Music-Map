"""Linking stage 1: event-side and venue-side keys.

Reads (never writes) the event and venue pipelines' outputs and writes data/linking/work/:
  events.parquet      one row per displayable performance (display values + family ids)
  ev_obs.parquet      one row per event-side venue observation of those events, with normalized keys
  venue_keys.parquet  one row per (venue_id, kind, key) for every venue (eligible or not), with provenance
  venues.parquet      one row per venue: display values, eligibility and the test that failed
  recs.parquet        the dedupe prep's per-observation normalisation, rebuilt here with the fixed address
                      normaliser (Step 0) so data/dedupe/ stays untouched
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from ..dedupe import norm as N
from ..display import addr as DA

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/linking"
WORK = OUT / "work"
EVD = ROOT / "data/eventdisplay"
EDD = ROOT / "data/eventdedupe"
EVO = ROOT / "data/events/observations/venues"
DD = ROOT / "data/dedupe"
DSP = ROOT / "data/display"

# loose name: tokens that venues drop or add freely ("Baby's All Right" vs "Babys All Right Brooklyn")
LOOSE_DROP = {"the", "nyc", "ny", "brooklyn", "bk", "bklyn", "manhattan", "queens", "bronx", "new", "york",
              "bar", "lounge", "club", "venue", "and", "lic", "harlem", "williamsburg", "bushwick", "inc", "llc"}
# names too generic to decide a match on their own (any venue could carry them)
GENERIC_NAMES = {"studio", "the studio", "loft", "the loft", "rooftop", "the rooftop", "main stage", "stage",
                 "the stage", "backroom", "the backroom", "garden", "the garden", "basement", "the basement",
                 "gallery", "the gallery", "the space", "space", "church", "the church", "the room", "room",
                 "lounge", "the lounge", "bar", "the bar", "club", "the club", "the venue", "venue", "home",
                 "private residence", "warehouse", "the warehouse", "secret location", "tba", "tbd", "cafe",
                 "the cafe", "park", "the park", "library", "theater", "the theater", "auditorium", "hall",
                 "the hall", "ballroom", "the ballroom", "terrace", "the terrace", "patio", "the yard", "yard",
                 "online", "virtual", "brooklyn", "manhattan", "queens", "new york", "nyc"}
BORO_NORM = {"manhattan": "Manhattan", "new york": "Manhattan", "brooklyn": "Brooklyn", "queens": "Queens",
             "bronx": "Bronx", "the bronx": "Bronx", "staten island": "Staten Island"}
# one website for several venues (umbrella operators): never identity
UMBRELLA_SITES = {"smallslive.com", "bowerypresents.com", "jazz.org", "lincolncenter.org"}
BIN_BORO = {"1": "Manhattan", "2": "Bronx", "3": "Brooklyn", "4": "Queens", "5": "Staten Island"}


def loose(n: str) -> str:
    toks = [t for t in (n or "").split() if t not in LOOSE_DROP]
    return "".join(toks)


def is_generic(n: str) -> bool:
    if not n:
        return True
    if n in GENERIC_NAMES:
        return True
    c = N.core(n)
    if len(n.split()) >= 3:          # "music hall of williamsburg", "brooklyn music kitchen": specific as a whole
        return False
    return not c or c.replace(" ", "").isdigit()


# Harlem avenue co-names: sources use either name for the same address
STREET_ALIAS = {"malcolm x blvd": "lenox ave", "adam clayton powell jr blvd": "7 ave",
                "adam clayton powell junior blvd": "7 ave", "frederick douglass blvd": "8 ave",
                "flatbush ave ext": "flatbush ave", "flatbush ave extension": "flatbush ave"}


def canon_key(k: str | None) -> str | None:
    if not k:
        return k
    hn, _, st = k.partition(" ")
    toks = st.split()
    while len(toks) > 2 and toks[-1] in N.LOCALITY:
        toks.pop()
    st = " ".join(toks).replace(" extension", " ext")
    st = STREET_ALIAS.get(st, st)
    return f"{hn} {st}"


def addr_key(raw) -> str | None:
    """house number (no hyphen) + street, fixed normaliser; None when either part is missing."""
    if isinstance(raw, str):
        raw = re.split(r"\b(?:bt|btwn|bet)\b\.?\s", raw, maxsplit=1, flags=re.I)[0]
    hn, st, _ = N.parse_addr(raw)
    if not hn or not st or st in DA.TYPE_ONLY:
        return None
    return canon_key(hn.replace("-", "") + " " + st)


def guessed_geocode(street, address_raw, geo_label) -> bool:
    """L8: the listing gives no usable street address and the geocoder answered with a street the listing never names
    ("The Lower-Level of 2A Bar" -> 2A Grove Street): a guess, which must not count as a second place."""
    if not isinstance(geo_label, str) or addr_key(street):
        return False
    k = addr_key(geo_label.split(",")[0])
    said = N.norm_name(f"{address_raw or ''} {street or ''}") or ""
    return bool(k) and not re.search(r"\b" + re.escape(k.split(" ")[1]), said)


def bin_ok(b) -> str | None:
    if not isinstance(b, str):
        b = None if b is None or (isinstance(b, float) and np.isnan(b)) else str(b)
    if not b:
        return None
    b = b.split(".")[0]
    if not re.fullmatch(r"[1-5]\d{6}", b) or re.fullmatch(r"\d000000", b):
        return None
    return b


def zip_of(s) -> str | None:
    if not isinstance(s, str):
        return None
    m = re.findall(r"\b(1[01]\d{3})\b", s)
    return m[-1] if m else None


def boro_norm(s) -> str | None:
    if not isinstance(s, str):
        return None
    return BORO_NORM.get(s.strip().lower())


def dice_slug(url) -> str | None:
    m = re.search(r"dice\.fm/venue/([a-z0-9-]+)", url or "")
    return m.group(1) if m else None


# ------------------------------------------------------------------------ events --
def build_events(con) -> tuple[pd.DataFrame, pd.DataFrame]:
    ev = con.execute(f"""select * from '{EVD}/event_display.parquet'
                         where displayable and event_kind = 'performance'""").df()
    links = con.execute(f"select event_obs_id, event_id, role from '{EDD}/links.parquet' where role in ('member', 'parent_listing')").df()
    # a "festival" shown as one show (L1b) has only parent listings: they carry its address. Elsewhere they don't count
    links = links[links.role.eq("member") | ~links.event_id.isin(set(links[links.role.eq("member")].event_id))].drop(columns="role")
    vo = con.execute(f"select * from read_parquet('{EVO}/*.parquet', union_by_name=true)").df()
    vo = vo.merge(links, on="event_obs_id", how="inner")
    vo = vo[vo.event_id.isin(ev.event_id)].copy()
    vo = vo.astype(object).where(vo.notna(), None)
    # umbrella venue labels (DoNYC files every SmallsLIVE room under "Smalls Jazz Club"): use the room the ticket page
    # names and drop the umbrella's ids, URL, BIN, address, phone, website and coordinates
    from ..events.corrections import PAGE_ADDRESS, ticket_venue_map
    room = ticket_venue_map(dict(zip(vo.event_obs_id, vo.name_raw)))
    for i in vo.index[vo.event_obs_id.isin(room)]:
        rm = room[vo.at[i, "event_obs_id"]]
        vo.loc[i, ["name_raw", "room_raw", "source_venue_id", "venue_url_on_source", "bin", "phone", "website",
                   "lat", "lon", "geo_lat", "geo_lon", "geo_label", "zip"]] = [rm] + [None] * 12
        vo.at[i, "address_raw"] = PAGE_ADDRESS.get(rm)
        vo.at[i, "street"] = PAGE_ADDRESS.get(rm)
    print("ticket-page room corrections", len(room))
    rows = []
    for r in vo.itertuples(index=False):
        base, room = N.split_room(r.name_raw)
        nn = N.norm_name(r.name_raw)
        street = r.street if isinstance(r.street, str) and r.street.strip() else r.address_raw
        ak = None if r.address_withheld is True else addr_key(street)
        if guessed_geocode(street, r.address_raw, r.geo_label):                       # L8
            r = r._replace(geo_label=None, geo_lat=None, geo_lon=None, bin=None)
        ak_geo = addr_key(r.geo_label.split(",")[0]) if isinstance(r.geo_label, str) else None
        pids = []
        sid = r.source_venue_id if isinstance(r.source_venue_id, str) and r.source_venue_id.strip() else None
        if r.source == "donyc" and sid:
            pids.append("donyc:" + sid)
        elif r.source == "ohmyrockness" and sid:
            pids.append("omr:" + sid)
        elif r.source == "resident_advisor" and sid:
            pids.append("ra:" + sid)
        elif r.source in ("eventbrite", "eventbrite_api") and sid:
            pids.append("ebv:" + sid)
        elif r.source == "venue_site" and sid:          # the venue's own calendar: carries our venue id (VS3)
            pids.append("vs:" + sid)
        elif r.source in ("brooklynpaper_events", "amny_events") and sid:
            pids.append(f"{r.source}:{sid}")
        ds = dice_slug(r.venue_url_on_source)
        if ds:
            pids.append("dice:" + ds)
        lat = r.geo_lat if r.geo_lat is not None else r.lat
        lon = r.geo_lon if r.geo_lon is not None else r.lon
        coord_basis = "geocode" if r.geo_lat is not None else ("source" if r.lat is not None else None)
        rows.append(dict(
            event_id=r.event_id, venue_obs_id=r.venue_obs_id, event_obs_id=r.event_obs_id, source=r.source,
            name_raw=r.name_raw, room_raw=r.room_raw, name_n=nn, name_base=base, room=room or N.norm_name(r.room_raw)
            or None, name_loose=loose(base or nn), generic=is_generic(base or nn),
            address_raw=r.address_raw, addr_key=ak, addr_key_geo=ak_geo, has_stated_addr=bool(ak),
            bin=bin_ok(r.bin), zip=zip_of(r.zip if isinstance(r.zip, str) else r.address_raw),
            borough=boro_norm(r.borough), lat=lat, lon=lon, coord_basis=coord_basis,
            site=N.site_key(r.website), website=r.website, phone=N.norm_phone(r.phone), pids=pids,
            venue_url=r.venue_url_on_source, source_venue_id=sid))
    eo = pd.DataFrame(rows)
    # events with no venue observation still get a row in ev_obs from the event-dedupe venue name
    vv = con.execute(f"""select event_id, value, value_norm, sources from '{EDD}/event_values_venue.parquet'
                         where field = 'venue_name'""").df()
    missing = set(ev.event_id) - set(eo.event_id)
    extra = []
    for r in vv[vv.event_id.isin(missing)].itertuples(index=False):
        base, room = N.split_room(r.value)
        nn = N.norm_name(r.value)
        for s in list(r.sources):
            extra.append(dict(event_id=r.event_id, venue_obs_id=None, event_obs_id=None, source=s, name_raw=r.value,
                              room_raw=None, name_n=nn, name_base=base, room=room, name_loose=loose(base or nn),
                              generic=is_generic(base or nn), address_raw=None, addr_key=None, addr_key_geo=None,
                              has_stated_addr=False, bin=None, zip=None, borough=None, lat=None, lon=None,
                              coord_basis=None, site=None, website=None, phone=None, pids=[], venue_url=None,
                              source_venue_id=None))
    if extra:
        eo = pd.concat([eo, pd.DataFrame(extra)], ignore_index=True)
    eo = add_directory_rows(con, eo)
    return ev, eo


def add_directory_rows(con, eo: pd.DataFrame) -> pd.DataFrame:
    """NYC Jazz Record calendar lines carry only a venue name, but the same publication's Club Directory (collected by
    the venue pipeline, data/collect/observations/nycjazzrecord.parquet) states each club's address, phone and site.
    The calendar parser split lines on those directory names, so the name maps to one directory row. Add that row's
    facts as a separate observation (source `nycjazzrecord_dir`, no name); match.py counts everything from it as one
    signal at most."""
    d = con.execute(f"select obs_id, name, address_raw, street, phone, website, bin, borough, zip "
                    f"from read_parquet('{ROOT}/data/collect/observations/nycjazzrecord.parquet')").df()
    d = d.astype(object).where(d.notna(), None)
    d["nn"] = d.name.map(lambda x: N.split_room(x)[0] or N.norm_name(x))
    uniq = d.groupby("nn").filter(lambda g: len(g) == 1).set_index("nn")
    rows = []
    for r in eo[eo.source == "nycjazzrecord"].drop_duplicates(["event_id", "name_base"]).itertuples(index=False):
        if r.name_base not in uniq.index:
            continue
        x = uniq.loc[r.name_base]
        street = x.street or x.address_raw
        rows.append(dict(event_id=r.event_id, venue_obs_id="dir:" + x.obs_id, event_obs_id=r.event_obs_id,
                         source="nycjazzrecord_dir", name_raw=None, room_raw=None, name_n="", name_base="", room=None,
                         name_loose="", generic=True, address_raw=x.address_raw, addr_key=addr_key(street),
                         addr_key_geo=None, has_stated_addr=bool(addr_key(street)), bin=bin_ok(x.bin),
                         zip=zip_of(x.zip if isinstance(x.zip, str) else None), borough=boro_norm(x.borough),
                         lat=None, lon=None, coord_basis=None, site=N.site_key(x.website), website=x.website,
                         phone=N.norm_phone(x.phone), pids=[], venue_url=None, source_venue_id=None))
    print("directory rows added", len(rows))
    return pd.concat([eo, pd.DataFrame(rows)], ignore_index=True) if rows else eo


# ------------------------------------------------------------------------ venues --
def build_recs() -> pd.DataFrame:
    """Re-run the dedupe prep with the fixed normaliser into data/linking/work (dedupe outputs untouched)."""
    from ..dedupe import prep as P
    P.WORK = WORK
    WORK.mkdir(parents=True, exist_ok=True)
    return P.run()


def build_venues(con, recs: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    v = con.execute(f"select * from '{DD}/venues.parquet'").df()
    d = con.execute(f"select * from '{DSP}/venue_display.parquet'").df()
    df = con.execute(f"""select venue_id, field, display_value, confidence, "show" from '{DSP}/display_fields.parquet'
                         where field in ('name','address','coords','website','phone')""").df()
    conf = df.pivot_table(index="venue_id", columns="field", values="confidence", aggfunc="first")
    show = df.pivot_table(index="venue_id", columns="field", values="show", aggfunc="first")
    V = v[["venue_id", "entity_kind", "name", "address", "borough", "zip", "lat", "lon", "bin", "website", "phone",
           "music_candidate", "status", "n_sources"]].rename(columns={
        "name": "v_name", "address": "v_address", "borough": "v_borough", "zip": "v_zip", "lat": "v_lat",
        "lon": "v_lon", "bin": "v_bin", "website": "v_website", "phone": "v_phone"})
    V = V.merge(d.drop(columns=["entity_kind", "status"]).rename(columns={
        "name": "d_name", "address": "d_address", "lat": "d_lat", "lon": "d_lon", "borough": "d_borough",
        "website": "d_website", "phone": "d_phone"}), on="venue_id", how="left")
    for f in ["name", "address", "coords"]:
        V[f"show_{f}"] = V.venue_id.map(show[f]).fillna(False).astype(bool) if f in show else False
        V[f"conf_{f}"] = V.venue_id.map(conf[f]) if f in conf else np.nan

    def why(r):
        if r.status == "merged":
            return "merged_into_other_record"
        if not r.music_candidate:
            return "not_music_candidate"
        if r.possibly_closed is True:
            return "possibly_closed"
        if r.status == "closed":                      # venue dataset says closed (licence end, RIP note, …)
            return "closed"
        if not isinstance(r.d_name, str):
            return "name_not_shown"
        if not isinstance(r.d_address, str) or r.address_withheld is True:
            return "address_not_shown"
        if not (r.d_lat == r.d_lat and r.d_lat is not None):
            return "pin_not_shown"
        return None
    V["ineligible_reason"] = [why(r) for r in V.itertuples(index=False)]
    V["eligible"] = V.ineligible_reason.isna()
    V["borough_best"] = V.d_borough.where(V.d_borough.notna(), V.v_borough)
    V["zip_best"] = [zip_of(a) or (z if isinstance(z, str) else None) for a, z in zip(V.d_address, V.v_zip)]

    # ------------------------------------------------------------ keys --
    L = con.execute(f"select obs_id, venue_id from '{DD}/links.parquet' where role = 'member'").df()
    R = recs.merge(L, on="obs_id", how="inner")
    keys = []

    def add(vid, kind, key, src, obs, extra=None):
        if key:
            keys.append((vid, kind, key, src, obs, extra))
    for r in R.itertuples(index=False):
        for nm in {r.name_n, r.name_base, r.legal_n, *list(r.alt_n if r.alt_n is not None else [])}:
            if nm:
                add(r.venue_id, "name", nm, r.source, r.obs_id)
        if isinstance(r.addr_key, str) and r.hn and r.street_n:
            add(r.venue_id, "addr", canon_key(r.hn.replace("-", "") + " " + r.street_n), r.source, r.obs_id)
        add(r.venue_id, "bin", bin_ok(r.bin_n), r.source, r.obs_id)
        add(r.venue_id, "phone", r.phone_n, r.source, r.obs_id)
        add(r.venue_id, "site", r.site, r.source, r.obs_id)
        for i in list(r.ids if r.ids is not None else []):
            p = i.split(":", 1)[0]
            if p in ("donyc", "omr", "ra", "songkick", "dice", "resy", "sevenrooms", "wd", "mb", "osm"):
                if p == "dice" and "/" in i:
                    continue
                add(r.venue_id, "pid", i, r.source, r.obs_id)
    # display values count as venue-side values too
    for r in V.itertuples(index=False):
        if isinstance(r.d_name, str):
            add(r.venue_id, "name", N.norm_name(r.d_name), "display", None)
            b, _ = N.split_room(r.d_name)
            add(r.venue_id, "name", b, "display", None)
        if isinstance(r.d_address, str):
            add(r.venue_id, "addr", addr_key(r.d_address), "display", None)
        add(r.venue_id, "bin", bin_ok(r.v_bin), "venue", None)
        add(r.venue_id, "site", N.site_key(r.d_website), "display", None)
        add(r.venue_id, "phone", N.norm_phone(r.d_phone), "display", None)
    # names recorded on the venue's values (every source name incl. aliases)
    vn = con.execute(f"""select venue_id, value, unnest(sources) src from '{DD}/venue_values.parquet'
                         where field in ('name','alt_name','dba','legal_name')""").df()
    for r in vn.itertuples(index=False):
        add(r.venue_id, "name", N.norm_name(r.value), r.src, None)
    # confirmed rooms/aliases (4+ events in earlier runs, never another confirmed venue's own name): extra names
    from .ledgers import confirmed_relations, load_ids
    own = {}
    for vid, kind, key, *_ in keys:
        if kind == "name" and key:
            own.setdefault(key, set()).add(vid)
    elig = set(V.venue_id[V.eligible])
    for r in confirmed_relations().itertuples(index=False):
        if not ((own.get(r.name_norm, set()) & elig) - {r.venue_id}):
            add(r.venue_id, "name", r.name_norm, "relation_ledger", None)
    # venue-site collectors stamp observations with our own venue id: key vs:<venue_id> on every venue (VS3)
    for vid in V.venue_id:
        add(vid, "pid", "vs:" + vid, "venue_site", None)
    # event-source venue ids the venue dataset doesn't carry, once highly certain in earlier runs
    ids = load_ids()
    have = {k for _, kind, k, *_ in keys if kind == "pid"}
    for r in ids[ids.status == "highly_certain"].itertuples(index=False):
        if r.pid not in have:
            add(r.venue_id, "pid", r.pid, "id_ledger", None)
    K = pd.DataFrame(keys, columns=["venue_id", "kind", "key", "source", "obs_id", "extra"]).drop(columns="extra")
    K = K.drop_duplicates(["venue_id", "kind", "key", "source", "obs_id"])
    names = K[K.kind == "name"].copy()
    names["key"] = names.key.astype(str)
    lo = names.assign(kind="name_loose", key=names.key.map(loose))
    K = pd.concat([K, lo[lo.key.str.len() >= 3]], ignore_index=True)
    # stop-lists: a phone or website shared by venues at ≥3 different locations is not identity
    loc = V.set_index("venue_id")[["d_lat", "v_lat"]]
    for kind in ("phone", "site"):
        g = K[K.kind == kind].groupby("key").venue_id.nunique()
        bad = set(g[g >= 3].index) | (UMBRELLA_SITES if kind == "site" else set())
        K.loc[(K.kind == kind) & K.key.isin(bad), "kind"] = kind + "_shared"
    return V, K


def run():
    WORK.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    ev, eo = build_events(con)
    ev.to_parquet(WORK / "events.parquet", index=False)
    eo.to_parquet(WORK / "ev_obs.parquet", index=False)
    recs_p = WORK / "recs.parquet"
    recs = pd.read_parquet(recs_p) if recs_p.exists() else build_recs()
    V, K = build_venues(con, recs)
    V.to_parquet(WORK / "venues.parquet", index=False)
    K.to_parquet(WORK / "venue_keys.parquet", index=False)
    print(f"events {len(ev)}  ev_obs {len(eo)}  venues {len(V)} eligible {int(V.eligible.sum())}  keys {len(K)}")
    print(K.groupby("kind").size().to_string())
    return ev, eo, V, K


if __name__ == "__main__":
    run()
