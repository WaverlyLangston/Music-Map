"""A. Government sources (NYC + NYS open data, IRS, permits, libraries, parks)."""
from __future__ import annotations

import json
import re

from .registry import source
from .util import Ctx, socrata_rows
from . import schema

NYC = "data.cityofnewyork.us"
NYS = "data.ny.gov"
NYC_COUNTIES = ("New York", "Kings", "Queens", "Bronx", "Richmond")
COUNTY_BORO = {"new york": "Manhattan", "kings": "Brooklyn", "queens": "Queens", "bronx": "Bronx", "richmond": "Staten Island"}


def _pt(geo):
    if isinstance(geo, dict):
        c = geo.get("coordinates")
        if isinstance(c, list) and len(c) == 2:
            return c[1], c[0]
        if geo.get("latitude"):
            return geo.get("latitude"), geo.get("longitude")
    return None, None


def _d(s):
    return s[:10] if isinstance(s, str) else None


def _sla_rows(ctx: Ctx, dataset: str, status_label: str):
    cols = set(columns(ctx, NYS, dataset))
    cty = next(c for c in ("premisescounty", "premises_county", "county") if c in cols)
    counties = ",".join(f"'{c}'" for c in NYC_COUNTIES)
    for batch in socrata_rows(ctx, NYS, dataset, where=f"{cty} in({counties})"):
        for r in batch:
            ctx.stats["records"] = ctx.stats.get("records", 0) + 1
            lat, lon = _pt(r.get("georeference"))
            desc = r.get("description")
            addr = pick(r, "actualaddressofpremises", "actual_address_of_premises")
            lid = pick(r, "licensepermitid", "license_permit_id", "application_id")
            ctx.add(source_record_id=lid,
                    source_url=f"https://data.ny.gov/d/{dataset}",
                    name=r.get("dba") or pick(r, "legalname", "legal_name"), legal_name=pick(r, "legalname", "legal_name"), dba=r.get("dba"),
                    category_raw=desc, status_raw=status_label + (f" ({r.get('status')})" if r.get("status") else ""),
                    address_raw=", ".join(x for x in (addr, pick(r, "additionaladdressinformation", "additional_address_information"),
                                                      r.get("city"), "NY", pick(r, "zipcode", "zip_code")) if x),
                    street=addr, city=r.get("city"), borough=COUNTY_BORO.get((r.get(cty) or "").lower()),
                    zip=pick(r, "zipcode", "zip_code"), lat=lat, lon=lon,
                    licenses=[{"type": f"SLA {r.get('class')} {desc}", "id": lid, "status": status_label,
                               "start": _d(pick(r, "originalissuedate", "original_issue_date", "received_date")),
                               "end": _d(pick(r, "expirationdate", "expiration_date", "inactive_date", "inactivedate")),
                               "legacy_serial": pick(r, "legacyserialnumber", "legacy_serial_number")}],
                    music_evidence=([{"kind": "license_class", "excerpt": desc, "url": None}]
                                    if re.search(r"cabaret|club|theat", desc or "", re.I) else None),
                    exclusion_signals=["theatre"] if re.search(r"theat", desc or "", re.I) else None,
                    extras={k: v for k, v in r.items() if k in ("akaaddress", "aka_address", "parentlicenseid", "parent_license_id",
                                                               "inactive_date", "status", "received_date") and v})
        ctx.flush()


@source("nysla_active", "gov", url="https://data.ny.gov/d/9s3h-dpkz", method="Socrata SODA, NYC counties", group="A")
def nysla_active(ctx: Ctx):
    _sla_rows(ctx, "9s3h-dpkz", "active")


# ------------------------------------------------------------------ generic helpers --
def pick(r: dict, *keys):
    """First non-empty value among keys (exact, then case-insensitive substring match)."""
    for k in keys:
        v = r.get(k)
        if v not in (None, "", "N/A", "NA"):
            return v
    low = {k.lower(): k for k in r}
    for k in keys:
        for lk, ok in low.items():
            if k.lower() in lk and r.get(ok) not in (None, "", "N/A"):
                return r[ok]
    return None


def extras_of(r: dict, used: set, cap: int = 40) -> dict:
    out = {}
    for k, v in r.items():
        if k in used or k.startswith(":") or isinstance(v, (dict, list)):
            continue
        s = str(v)
        if s and len(s) <= 200:
            out[k] = s
        if len(out) >= cap:
            break
    return out


def addr_join(*parts):
    return ", ".join(str(p).strip() for p in parts if p not in (None, "") and str(p).strip()) or None


def columns(ctx: Ctx, domain: str, dataset: str) -> list[str]:
    """Field names from the dataset metadata (a sample row omits null fields)."""
    cols = []
    m = ctx.get(f"https://{domain}/api/views/{dataset}.json", interval=2.0, persist=False, raise_blocked=False)
    if m.ok:
        try:
            cols = [c["fieldName"] for c in m.json().get("columns", []) if not c["fieldName"].startswith(":")]
        except (ValueError, KeyError):
            cols = []
    if not cols:
        p = ctx.get(f"https://{domain}/resource/{dataset}.json", interval=2.0, persist=False, params={"$limit": 5})
        if not p.ok or not p.json():
            raise RuntimeError(f"{dataset} sample -> {p.status}")
        cols = sorted({k for r in p.json() for k in r})
    ctx.stats.setdefault("columns", {})[dataset] = cols
    return cols


def soql_or_like(col: str, words: list[str]) -> str:
    return "(" + " OR ".join(f"upper({col}) like '%{w.upper()}%'" for w in words) + ")"


# ------------------------------------------------------------------ SLA inactive / pending --
@source("nysla_inactive", "gov", url="https://data.ny.gov/d/6dg3-2z7i", method="Socrata SODA, NYC counties", group="A")
def nysla_inactive(ctx: Ctx):
    _sla_rows(ctx, "6dg3-2z7i", "inactive")


@source("nysla_pending", "gov", url="https://data.ny.gov/d/f8i8-k2gm", method="Socrata SODA, NYC counties", group="A")
def nysla_pending(ctx: Ctx):
    try:
        _sla_rows(ctx, "f8i8-k2gm", "pending")
    except (RuntimeError, StopIteration) as e:  # pending dataset may use different column names
        ctx.notes.append(str(e)[:200])
        cols = columns(ctx, NYS, "f8i8-k2gm")
        cty = next((c for c in cols if "county" in c.lower()), None)
        where = f"upper({cty}) in({','.join(repr(c.upper()) for c in NYC_COUNTIES)})" if cty else None
        for batch in socrata_rows(ctx, NYS, "f8i8-k2gm", where=where):
            for r in batch:
                ctx.stats["records"] = ctx.stats.get("records", 0) + 1
                addr = pick(r, "actualaddressofpremises", "premises_address", "address")
                ctx.add(source_record_id=pick(r, "applicationid", "licensepermitid", "serial"),
                        source_url="https://data.ny.gov/d/f8i8-k2gm", name=pick(r, "dba", "legalname", "premise_name"),
                        legal_name=pick(r, "legalname"), dba=pick(r, "dba"), category_raw=pick(r, "description", "type"),
                        status_raw="pending", address_raw=addr_join(addr, pick(r, "city"), "NY", pick(r, "zip")),
                        street=addr, city=pick(r, "city"), zip=pick(r, "zip"),
                        borough=COUNTY_BORO.get(str(pick(r, "county") or "").lower()),
                        licenses=[{"type": f"SLA pending {pick(r, 'description', 'type')}", "id": pick(r, "applicationid", "serial"),
                                   "status": "pending", "start": _d(pick(r, "receiveddate", "filed")), "end": None}],
                        extras=extras_of(r, {"legalname"}))
            ctx.flush()


# ------------------------------------------------------------------ DOHMH --
@source("dohmh", "gov", url="https://data.cityofnewyork.us/d/43nn-pn8j",
        method="Socrata; one row per CAMIS (latest inspection), all boroughs", group="A")
def dohmh(ctx: Ctx):
    sel = ("camis,dba,boro,building,street,zipcode,phone,cuisine_description,latitude,longitude,bin,bbl,nta,"
           "max(inspection_date) as last_inspection,max(grade) as grade,count(*) as n_rows")
    grp = "camis,dba,boro,building,street,zipcode,phone,cuisine_description,latitude,longitude,bin,bbl,nta"
    base = f"https://{NYC}/resource/43nn-pn8j.json"
    off = int(ctx.ckpt.get("off", 0))
    while True:
        p = ctx.get(base, interval=2, persist=False, timeout=120,
                    params={"$select": sel, "$group": grp, "$order": "camis", "$limit": 20000, "$offset": off})
        if not p.ok:
            raise RuntimeError(f"dohmh -> {p.status}: {p.body[:200]}")
        rows = p.json()
        for r in rows:
            ctx.stats["records"] = ctx.stats.get("records", 0) + 1
            st = addr_join(r.get("building"), r.get("street"))
            cu = r.get("cuisine_description")
            ctx.add(source_record_id=r.get("camis"), source_url=f"https://a816-health.nyc.gov/ABCEatsRestaurants/#!/Search/{r.get('camis')}",
                    name=r.get("dba"), dba=r.get("dba"), category_raw=f"food service: {cu}",
                    status_raw=f"last inspection {str(r.get('last_inspection') or '')[:10]}" + (f", grade {r.get('grade')}" if r.get("grade") else ""),
                    address_raw=addr_join(st, r.get("boro"), "NY", r.get("zipcode")), street=st, borough=r.get("boro"),
                    zip=r.get("zipcode"), lat=r.get("latitude"), lon=r.get("longitude"), bin=r.get("bin"), bbl=r.get("bbl"),
                    phone=r.get("phone"), licenses=[{"type": "DOHMH food service (CAMIS)", "id": r.get("camis"), "status": None,
                                                     "start": None, "end": None}],
                    exclusion_signals=schema.exclusion_signals(cu), nta=r.get("nta"), inspection_rows=r.get("n_rows"))
        off += len(rows)
        ctx.ckpt.set("off", off)
        ctx.flush()
        if len(rows) < 20000:
            break


# ------------------------------------------------------------------ DCWP --
DCWP_KEEP = ("cabaret", "dance", "catering", "sidewalk", "cafe", "café", "amusement", "billiard", "pool", "ticket", "gaming",
             "arcade", "entertainment", "music", "night", "bingo", "sightseeing", "games of chance", "commercial lessor")


def _dcwp(ctx: Ctx, dataset: str, label: str):
    cols = columns(ctx, NYC, dataset)
    catc = next((c for c in cols if c.lower() in ("business_category", "industry", "license_category", "category",
                                                  "business_code_description")), None) or \
        next((c for c in cols if "categ" in c.lower() or "industry" in c.lower()), None)
    if not catc:
        raise RuntimeError(f"no category column in {dataset}: {cols}")
    g = ctx.get(f"https://{NYC}/resource/{dataset}.json", interval=2, persist=False,
                params={"$select": f"{catc}, count(*) as n", "$group": catc, "$limit": 5000})
    cats = {r.get(catc): int(r.get("n", 0)) for r in g.json()} if g.ok else {}
    ctx.stats.setdefault("categories", {})[dataset] = cats
    keep = [c for c in cats if c and any(k in c.lower() for k in DCWP_KEEP)]
    ctx.notes.append(f"{label}: kept categories {keep}")
    if not keep:
        return
    where = f"{catc} in(" + ",".join("'" + c.replace("'", "''") + "'" for c in keep) + ")"
    for batch in socrata_rows(ctx, NYC, dataset, where=where):
        for r in batch:
            ctx.stats["records"] = ctx.stats.get("records", 0) + 1
            st = addr_join(pick(r, "address_building", "building_number"), pick(r, "address_street_name", "street1", "street"))
            st2 = pick(r, "address_street_name_2", "street2")
            lid = pick(r, "license_nbr", "license_number", "dca_license_number", "record_id")
            if r.get(catc) is None and catc == "business_code_description":
                pass
            name = pick(r, "business_name_2", "dba_trade_name", "dba") or pick(r, "business_name")
            ctx.add(source_record_id=lid, source_url=f"https://data.cityofnewyork.us/d/{dataset}",
                    name=name, legal_name=pick(r, "business_name"), dba=pick(r, "business_name_2", "dba_trade_name"),
                    category_raw=r.get(catc), status_raw=pick(r, "license_status", "status"),
                    address_raw=addr_join(st, st2, pick(r, "address_unit", "unit_type"), pick(r, "address_city", "city"), "NY", pick(r, "address_zip", "zip")),
                    street=st, city=pick(r, "address_city", "city"), borough=pick(r, "address_borough", "borough"),
                    zip=pick(r, "address_zip", "zip"), lat=pick(r, "latitude"), lon=pick(r, "longitude"),
                    bin=pick(r, "bin"), bbl=pick(r, "bbl"), phone=pick(r, "contact_phone", "phone"),
                    licenses=[{"type": f"DCWP {r.get(catc)} ({pick(r, 'license_type') or ''})".strip(), "id": lid,
                               "status": pick(r, "license_status", "status"),
                               "start": _d(pick(r, "license_creation_date", "lic_issue_date", "license_start_date")),
                               "end": _d(pick(r, "lic_expir_dd", "license_expiration_date", "expiration_date"))}],
                    music_evidence=([{"kind": "license_category", "excerpt": r.get(catc), "url": None}]
                                    if re.search(r"cabaret|dance|music", str(r.get(catc)), re.I) else None),
                    extras=extras_of(r, {"business_name", "business_name_2", "contact_phone"}))
        ctx.flush()


@source("dcwp_issued", "gov", url="https://data.cityofnewyork.us/d/w7w3-xahh",
        method="Socrata; DCWP Issued Licenses, venue-relevant categories (cabaret, dance hall, catering, sidewalk café, amusement…)", group="A")
def dcwp_issued(ctx: Ctx):
    _dcwp(ctx, "w7w3-xahh", "issued")


@source("dcwp_historical", "gov", url="https://data.cityofnewyork.us/d/m4ph-grrm",
        method="Socrata; DCWP Historical Licenses incl. retired cabaret / public dance hall categories", group="A")
def dcwp_historical(ctx: Ctx):
    _dcwp(ctx, "m4ph-grrm", "historical")


@source("sidewalk_cafe_hist", "gov", url="https://data.cityofnewyork.us/d/qcdj-rwhu",
        method="Socrata; historical sidewalk café licences & applications", group="A")
def sidewalk_cafe_hist(ctx: Ctx):
    for batch in socrata_rows(ctx, NYC, "qcdj-rwhu"):
        for r in batch:
            ctx.stats["records"] = ctx.stats.get("records", 0) + 1
            st = addr_join(pick(r, "address_building", "building"), pick(r, "address_street_name", "street"))
            lid = pick(r, "license_nbr", "lic_nbr", "license_number", "record_id")
            ctx.add(source_record_id=lid, source_url="https://data.cityofnewyork.us/d/qcdj-rwhu",
                    name=pick(r, "business_name_2", "dba") or pick(r, "business_name"), legal_name=pick(r, "business_name"),
                    dba=pick(r, "business_name_2", "dba"), category_raw="sidewalk café " + str(pick(r, "sidewalk_cafe_type", "swc_type") or ""),
                    status_raw=pick(r, "license_status", "status"), street=st,
                    address_raw=addr_join(st, pick(r, "address_city", "city"), "NY", pick(r, "address_zip", "zip")),
                    city=pick(r, "address_city", "city"), borough=pick(r, "address_borough", "borough"), zip=pick(r, "address_zip", "zip"),
                    lat=pick(r, "latitude"), lon=pick(r, "longitude"), bin=pick(r, "bin"), bbl=pick(r, "bbl"),
                    licenses=[{"type": "DCWP sidewalk café", "id": lid, "status": pick(r, "license_status", "status"),
                               "start": _d(pick(r, "lic_start_dt", "license_start_date")), "end": _d(pick(r, "lic_expir_dd", "expiration"))}],
                    extras=extras_of(r, {"business_name"}))
        ctx.flush()


# ------------------------------------------------------------------ NYS DOS corporations --
DOS_WORDS = ["MUSIC", "JAZZ", "LOUNGE", " HALL", "CLUB", " BAR ", " BAR,", " BAR LLC", "TAVERN", "CABARET", "RECORDS", "SOUND",
             "STAGE", "LIVE ", "STUDIO", "CHURCH", "SALOON", "PUB ", "PUB,", "PUB LLC", "NIGHTCLUB", "CONCERT", "THEATER", "THEATRE",
             "BALLROOM", "ORCHESTRA", "CHOIR", "BAND ", "VINYL", "PIANO", "OPERA", "GOSPEL", "BLUES", "PUNK", "ROCK ", "SALSA",
             "VENUE", "SPEAKEASY", "BEER HALL", "BEER GARDEN", "BIERGARTEN", "BREWERY", "CANTINA", "DISCO", "DANCE", "PERFORMING ARTS",
             "ARTS CENTER", "CULTURAL CENTER", "COMMUNITY CENTER", "CAFE", "CAFÉ", "COFFEEHOUSE", "WINE BAR", "COCKTAIL"]


@source("nys_dos_corps", "gov", url="https://data.ny.gov/d/n9v6-gdp6",
        method="Socrata; Active Corporations, NYC counties, name keyword filter (music/venue words) — approach: keyword filter", group="A")
def nys_dos_corps(ctx: Ctx):
    cols = columns(ctx, NYS, "n9v6-gdp6")
    namec = next((c for c in cols if c in ("current_entity_name", "entity_name", "corp_name")), None) or next(c for c in cols if "name" in c.lower())
    cty = next((c for c in cols if c in ("county", "dos_process_county", "location_county")), None) or next((c for c in cols if "county" in c.lower()), None)
    ctx.notes.append(f"approach=keyword filter on {namec} (county column {cty}); {len(DOS_WORDS)} keywords")
    counties = ",".join(f"'{c.upper()}'" for c in NYC_COUNTIES)
    where = (f"upper({cty}) in({counties}) AND " if cty else "") + soql_or_like(namec, DOS_WORDS)
    for batch in socrata_rows(ctx, NYS, "n9v6-gdp6", where=where, page=20000):
        for r in batch:
            ctx.stats["records"] = ctx.stats.get("records", 0) + 1
            nm = r.get(namec)
            # Address: keep only the entity location / process address; drop individuals' names (privacy)
            # privacy: DOS process/location addresses are often an owner's home or agent -> keep city/ZIP only
            st = None
            ctx.add(source_record_id=pick(r, "dos_id", "corp_id"), source_url="https://data.ny.gov/d/n9v6-gdp6",
                    name=nm, legal_name=nm, category_raw=pick(r, "entity_type"), status_raw="active",
                    address_raw=None,
                    street=st, city=pick(r, "location_city", "dos_process_city"), zip=pick(r, "location_zip", "dos_process_zip"),
                    borough=COUNTY_BORO.get(str(r.get(cty) or "").lower()),
                    licenses=[{"type": f"NYS DOS {pick(r, 'entity_type') or 'entity'}", "id": pick(r, "dos_id"), "status": "active",
                               "start": _d(pick(r, "initial_dos_filing_date", "date_of_initial_dos_filing")), "end": None}],
                    music_evidence=schema.music_evidence(nm, None, kind="entity_name", max_items=1),
                    exclusion_signals=schema.exclusion_signals(nm),
                    jurisdiction=pick(r, "jurisdiction"), county=r.get(cty),
                    address_note="street withheld (DOS addresses may be private residences); city/ZIP only")
        ctx.flush()


# ------------------------------------------------------------------ DOB certificates of occupancy (assembly) --
ASSEMBLY_RX = re.compile(r"(\bA-?[1-5]\b|assembly|PUB\.? ASSY|place of assembly|eating (and|&) drinking|night ?club|"
                         r"cabaret|theat|concert|dance hall|church|auditorium|ballroom)", re.I)


def _dob_co(ctx: Ctx, dataset: str, label: str):
    cols = columns(ctx, NYC, dataset)
    occ_cols = [c for c in cols if re.search(r"occup|use|group|class|description|proposed", c, re.I)]
    cap_cols = [c for c in cols if re.search(r"(occupancy_load|max.*occ|occ.*load|capacity|number_of_persons|persons)", c, re.I)]
    ctx.notes.append(f"{label}: occupancy-ish columns {occ_cols[:15]}; capacity-ish {cap_cols}")
    for batch in socrata_rows(ctx, NYC, dataset):
        for r in batch:
            ctx.stats["records"] = ctx.stats.get("records", 0) + 1
            occ_txt = " | ".join(f"{c}={r[c]}" for c in occ_cols if r.get(c))
            if not ASSEMBLY_RX.search(occ_txt):
                continue
            ctx.stats["assembly_rows"] = ctx.stats.get("assembly_rows", 0) + 1
            hn = pick(r, "house_no", "house__", "housenumber", "house_number")
            stn = pick(r, "street_name", "streetname", "street")
            st = addr_join(hn, stn) if hn else stn
            caps = [r.get(c) for c in cap_cols if r.get(c)]
            m = re.search(r"\b(A-?[1-5])\b", occ_txt)
            coid = pick(r, "job_filing_name", "co_number", "c_of_o_number", "job_number", "job__", "bin")
            ctx.add(source_record_id=f"{coid}", source_url=f"https://data.cityofnewyork.us/d/{dataset}",
                    name=None, category_raw=schema.clip(occ_txt, 300), status_raw=pick(r, "c_o_status", "co_status", "filing_status", "status"),
                    address_raw=addr_join(st, pick(r, "borough", "boro"), "NY", pick(r, "postcode", "zip_code", "zip")),
                    street=st, borough=pick(r, "borough", "boro"), zip=pick(r, "postcode", "zip_code", "zip"),
                    lat=pick(r, "latitude"), lon=pick(r, "longitude"), bin=pick(r, "bin", "bin__"), bbl=pick(r, "bbl"),
                    capacity=next((re.sub(r"[^\d]", "", str(c)) for c in caps if re.sub(r"[^\d]", "", str(c))), None),
                    occupancy_group=m.group(1).upper().replace("A", "A-").replace("--", "-") if m else None,
                    permits=[{"type": f"DOB certificate of occupancy ({label})", "id": coid,
                              "dates": [_d(pick(r, "c_o_issue_date", "co_issue_date", "issue_date", "issuance_date"))],
                              "event_type": None, "event_name": None}],
                    music_evidence=([{"kind": "occupancy", "excerpt": schema.clip(occ_txt), "url": None}]
                                    if re.search(r"cabaret|concert|dance|night ?club|A-?[1-5]\b", occ_txt, re.I) else None),
                    exclusion_signals=schema.exclusion_signals(occ_txt),
                    extras=extras_of(r, set(occ_cols) | {"owner_name", "owner_business_name", "applicant_first_name",
                                                         "applicant_last_name", "filing_representative_first_name",
                                                         "filing_representative_last_name"}, cap=25))
        ctx.flush()


@source("dob_co_bis", "gov", url="https://data.cityofnewyork.us/d/bs8b-p36w",
        method="Socrata; DOB (BIS) certificates of occupancy, rows mentioning assembly groups A-1..A-5 / assembly uses", group="A")
def dob_co_bis(ctx: Ctx):
    _dob_co(ctx, "bs8b-p36w", "BIS")


@source("dob_co_now", "gov", url="https://data.cityofnewyork.us/d/pkdm-hqz6",
        method="Socrata; DOB NOW certificates of occupancy, assembly rows", group="A")
def dob_co_now(ctx: Ctx):
    _dob_co(ctx, "pkdm-hqz6", "DOB NOW")


# ------------------------------------------------------------------ permitted events --
MUSIC_EVENT_RX = re.compile(r"(concert|music|jazz|band|orchestra|symphony|choir|gospel|salsa|summerstage|summer stage|"
                            r"bandshell|dj\b|festival|sound|songs?|singer|opera|recital|hip.?hop|reggae|latin|soca|carnival|"
                            r"performance|performing|live)", re.I)


def _agg_events(ctx: Ctx, rows_iter, key_fn, to_obs, cap_permits=15):
    agg = {}
    for r in rows_iter:
        k = key_fn(r)
        if not k:
            continue
        a = agg.setdefault(k, {"n": 0, "n_music": 0, "permits": [], "first": None, "last": None, "row": r, "types": {}})
        a["n"] += 1
        a["types"][to_obs["type"](r)] = a["types"].get(to_obs["type"](r), 0) + 1
        d = to_obs["date"](r)
        if d:
            a["first"] = min(a["first"] or d, d); a["last"] = max(a["last"] or d, d)
        txt = to_obs["text"](r)
        is_music = bool(MUSIC_EVENT_RX.search(txt or ""))
        a["n_music"] += is_music
        if is_music or len(a["permits"]) < 5:
            if len(a["permits"]) >= cap_permits:
                # keep most recent music permits
                a["permits"] = sorted(a["permits"], key=lambda x: x["dates"][0] or "")[-cap_permits + 1:]
            a["permits"].append(to_obs["permit"](r))
    return agg


def _permit_agg_rows(ctx: Ctx, agg: dict, dataset: str, label: str, loc_fields):
    for k, a in agg.items():
        r = a["row"]
        loc, boro = loc_fields(r)
        music = [p for p in a["permits"] if MUSIC_EVENT_RX.search(f"{p.get('event_name')} {p.get('event_type')}")]
        ctx.add(source_record_id=k, source_url=f"https://data.cityofnewyork.us/d/{dataset}",
                name=loc, category_raw=f"{label} location; types: " + ", ".join(f"{t}×{n}" for t, n in sorted(a["types"].items(), key=lambda x: -x[1])[:6]),
                address_raw=loc, street=loc if re.match(r"^\d", loc or "") else None, borough=boro,
                permits=a["permits"],
                music_evidence=[{"kind": "permitted_event", "excerpt": schema.clip(f"{p.get('event_name')} ({p.get('event_type')})"), "url": None} for p in music[:3]],
                exclusion_signals=sorted({s for p in a["permits"] for s in schema.exclusion_signals(str(p.get("event_name")))}),
                last_event_seen=a["last"], events_total=a["n"], events_music_like=a["n_music"], first_event_seen=a["first"])


def _permitted(ctx: Ctx, dataset: str, label: str, by_year: bool = False):
    """Aggregate permits per event location. Historical data is processed one year at a time
    (deep offsets fail on Socrata), one observation per (location, year)."""
    from datetime import date as _date
    years = list(range(2008, _date.today().year + 2)) if by_year else [None]
    for y in years:
        if ctx.ckpt.done(f"year:{y}"):
            continue
        if ctx.out_of_time():
            return
        where = (f"start_date_time >= '{y}-01-01T00:00:00' AND start_date_time < '{y + 1}-01-01T00:00:00'" if y else None)
        rows = []
        for batch in socrata_rows(ctx, NYC, dataset, where=where, page=50000):
            for r in batch:
                ctx.stats["records"] = ctx.stats.get("records", 0) + 1
                rows.append({k: r.get(k) for k in ("event_id", "event_name", "start_date_time", "event_agency", "event_type",
                                                   "event_borough", "event_location", "street_closure_type", "community_board")})
        agg = _agg_events(ctx, rows, lambda r: f"{r.get('event_borough')}|{(r.get('event_location') or '').strip()[:200]}",
                          {"type": lambda r: r.get("event_type"), "date": lambda r: _d(r.get("start_date_time")),
                           "text": lambda r: f"{r.get('event_name')} {r.get('event_type')}",
                           "permit": lambda r: {"type": f"{label}: {r.get('event_agency')}", "id": r.get("event_id"),
                                                "dates": [_d(r.get("start_date_time"))], "event_type": r.get("event_type"),
                                                "event_name": schema.clip(r.get("event_name"), 120)}})
        if y:
            agg = {f"{k}|{y}": v for k, v in agg.items()}
        _permit_agg_rows(ctx, agg, dataset, label + (f" {y}" if y else ""),
                         lambda r: ((r.get("event_location") or "").strip() or None, r.get("event_borough")))
        ctx.stats["locations"] = ctx.stats.get("locations", 0) + len(agg)
        ctx.ckpt.mark(f"year:{y}")
        ctx.flush()


@source("nyc_permitted_events", "gov", url="https://data.cityofnewyork.us/d/tvpp-9vvx",
        method="Socrata; CECM/SAPO permitted events (current), aggregated per event location", group="A")
def nyc_permitted_events(ctx: Ctx):
    _permitted(ctx, "tvpp-9vvx", "NYC permitted event")


@source("nyc_permitted_events_hist", "gov", url="https://data.cityofnewyork.us/d/bkfu-528j",
        method="Socrata; CECM/SAPO permitted events (historical), aggregated per event location", group="A")
def nyc_permitted_events_hist(ctx: Ctx):
    _permitted(ctx, "bkfu-528j", "NYC permitted event (historical)", by_year=True)


# ------------------------------------------------------------------ Parks --
def _generic_places(ctx: Ctx, dataset: str, label: str, name_keys, filt=None, domain=NYC, music_always=False, cat_keys=()):
    for batch in socrata_rows(ctx, domain, dataset):
        for r in batch:
            ctx.stats["records"] = ctx.stats.get("records", 0) + 1
            txt = " ".join(str(v) for v in r.values() if isinstance(v, str))
            if filt and not filt(r, txt):
                continue
            lat = pick(r, "latitude", "lat"); lon = pick(r, "longitude", "lon", "lng")
            for gk in ("the_geom", "location", "point", "georeference", "geom", "multipolygon", "shape"):
                g = r.get(gk)
                if isinstance(g, dict) and not lat:
                    if g.get("type") == "Point":
                        lon, lat = g["coordinates"]
                    elif g.get("latitude"):
                        lat, lon = g.get("latitude"), g.get("longitude")
            hn = pick(r, "house_number", "address_building", "building")
            stn = pick(r, "street_name", "address_street_name")
            addr = pick(r, "address", "address1", "street_address", "location_address") or (addr_join(hn, stn) if stn else None)
            nm = pick(r, *name_keys)
            cat = " / ".join(str(pick(r, k)) for k in cat_keys if pick(r, k)) or label
            ctx.add(source_record_id=pick(r, "id", "objectid", "gispropnum", "omppropid", "system", "organization_id", "ein") or f"{nm}|{addr}",
                    source_url=f"https://{domain}/d/{dataset}", name=nm, category_raw=cat,
                    status_raw=pick(r, "status"), address_raw=addr_join(addr, pick(r, "city"), pick(r, "postcode", "zipcode", "zip", "zip_code")),
                    street=addr, city=pick(r, "city"), borough=pick(r, "borough", "boro"), zip=pick(r, "postcode", "zipcode", "zip", "zip_code"),
                    lat=lat, lon=lon, bin=pick(r, "bin"), bbl=pick(r, "bbl"), phone=pick(r, "phone", "main_phone", "telephone"),
                    website=pick(r, "url", "website", "web_site", "homepage"), email=pick(r, "email"),
                    music_evidence=([{"kind": "dataset", "excerpt": schema.clip(f"{label}: {nm} ({cat})"), "url": None}] if music_always else
                                    schema.music_evidence(f"{nm} {cat}", None, kind="dataset_text", max_items=2)),
                    exclusion_signals=schema.exclusion_signals(f"{nm} {cat}"),
                    extras=extras_of(r, set(name_keys) | {"contact_name", "contact_person", "ico"}, cap=25))
        ctx.flush()


STRUCT_RX = re.compile(r"(band ?shell|amphithe|stage|concert|music|pavilion|performance|theat|plaza|lawn|bowl)", re.I)


@source("parks_structures", "gov", url="https://data.cityofnewyork.us/d/n8q6-i44s",
        method="Socrata; NYC Parks structures filtered to bandshells / amphitheaters / stages / pavilions", group="A")
def parks_structures(ctx: Ctx):
    _generic_places(ctx, "n8q6-i44s", "NYC Parks structure", ("name", "structure_name", "description", "propname"),
                    filt=lambda r, t: bool(STRUCT_RX.search(t)), cat_keys=("type", "category", "structure_type", "description"))


@source("parks_permit_areas", "gov", url="https://data.cityofnewyork.us/d/c5vm-g2dk",
        method="Socrata; NYC Parks permit areas (event spaces), all", group="A")
def parks_permit_areas(ctx: Ctx):
    _generic_places(ctx, "c5vm-g2dk", "NYC Parks permit area", ("name", "permitarea", "propertyname", "propname"),
                    cat_keys=("type", "category", "eventtype", "propname"))


def _parks_events(ctx: Ctx, dataset: str, label: str):
    cols = columns(ctx, NYC, dataset)
    rows = []
    for batch in socrata_rows(ctx, NYC, dataset):
        rows += batch
        ctx.stats["records"] = ctx.stats.get("records", 0) + len(batch)
    ctx.ckpt.set(f"offset:{dataset}:None", 0)
    namek = next((c for c in cols if c in ("location", "location_name", "park_name", "name", "locationname", "parknames")), None)
    agg = {}
    for r in rows:
        loc = pick(r, "location_name", "locationname", "location", "park_name", "parknames", "address")
        if isinstance(loc, dict):
            loc = None
        k = f"{loc}|{pick(r, 'borough')}"
        a = agg.setdefault(k, {"n": 0, "music": [], "last": None, "r": r, "loc": loc})
        a["n"] += 1
        title = pick(r, "title", "event_name", "name")
        cats = pick(r, "categories", "category", "event_category")
        d = _d(pick(r, "startdate", "start_date", "date", "start_date_time"))
        if d:
            a["last"] = max(a["last"] or d, d)
        if MUSIC_EVENT_RX.search(f"{title} {cats}") and len(a["music"]) < 3:
            a["music"].append({"kind": "parks_event", "excerpt": schema.clip(f"{title} [{cats}]"), "url": pick(r, "url", "link")})
    for k, a in agg.items():
        r = a["r"]
        lat = pick(r, "lat", "latitude"); lon = pick(r, "lon", "lng", "longitude")
        ctx.add(source_record_id=k, source_url=f"https://data.cityofnewyork.us/d/{dataset}", name=a["loc"],
                category_raw=f"{label} location", address_raw=pick(r, "address", "street_address"),
                street=pick(r, "address", "street_address"), borough=pick(r, "borough"), zip=pick(r, "zip", "zipcode"),
                lat=lat, lon=lon, music_evidence=a["music"] or None, last_event_seen=a["last"],
                events_total=a["n"], park_id=pick(r, "park_id", "parkid", "gispropnum"))
    ctx.stats["locations"] = len(agg)
    ctx.ckpt.set(f"offset:{dataset}:None", "complete")


@source("parks_events_upcoming", "gov", url="https://data.cityofnewyork.us/d/w3wp-dpdi",
        method="Socrata; NYC Parks public events (next 14 days), aggregated per location", group="A")
def parks_events_upcoming(ctx: Ctx):
    _parks_events(ctx, "w3wp-dpdi", "NYC Parks event")


@source("parks_events_archive", "gov", url="https://data.cityofnewyork.us/d/cpcm-i88g",
        method="Socrata; NYC Parks events listing archive: event locations joined to event listing + categories", group="A")
def parks_events_archive(ctx: Ctx):
    locs, evs, cats = {}, {}, {}
    for ds, store in (("cpcm-i88g", "locs"), ("fudw-fgrp", "evs"), ("xtsw-fqvh", "cats")):
        for batch in socrata_rows(ctx, NYC, ds):
            for r in batch:
                eid = r.get("event_id")
                if store == "locs":
                    locs.setdefault(eid, []).append(r)
                elif store == "evs":
                    evs[eid] = r
                else:
                    cats.setdefault(eid, []).append(r.get("name") or r.get("category"))
        ctx.ckpt.set(f"offset:{ds}:None", 0)
    ctx.stats["records"] = len(evs)
    agg = {}
    for eid, ls in locs.items():
        e = evs.get(eid, {})
        title = e.get("title") or e.get("name")
        cc = ", ".join(c for c in cats.get(eid, []) if c)
        for l in ls:
            k = f"{l.get('name')}|{l.get('park_id')}|{l.get('borough')}"
            a = agg.setdefault(k, {"n": 0, "music": [], "l": l, "last": None})
            a["n"] += 1
            d = _d(e.get("date") or e.get("start_date"))
            if d:
                a["last"] = max(a["last"] or d, d)
            if MUSIC_EVENT_RX.search(f"{title} {cc}") and len(a["music"]) < 3:
                a["music"].append({"kind": "parks_event", "excerpt": schema.clip(f"{title} [{cc}]"), "url": e.get("url")})
    for k, a in agg.items():
        l = a["l"]
        ctx.add(source_record_id=k, source_url="https://data.cityofnewyork.us/d/cpcm-i88g", name=l.get("name"),
                category_raw="NYC Parks events archive location", address_raw=l.get("address"), street=l.get("address"),
                borough=l.get("borough"), zip=l.get("zip"), lat=l.get("lat"), lon=l.get("lng") or l.get("lon"),
                music_evidence=a["music"] or None, last_event_seen=a["last"], events_total=a["n"], park_id=l.get("park_id"))
    ctx.stats["locations"] = len(agg)


# ------------------------------------------------------------------ culture / libraries / community --
@source("dcla_orgs", "gov", url="https://data.cityofnewyork.us/d/u35m-9t32", method="Socrata; DCLA cultural organizations", group="A")
def dcla_orgs(ctx: Ctx):
    _generic_places(ctx, "u35m-9t32", "DCLA cultural organization", ("organization_name", "organization", "name"),
                    cat_keys=("discipline", "disciplines", "type"))


@source("dcla_cig", "gov", url="https://data.cityofnewyork.us/d/ka27-qx5k", method="Socrata; DCLA Cultural Institutions Group funding (CIG members)", group="A")
def dcla_cig(ctx: Ctx):
    _generic_places(ctx, "ka27-qx5k", "DCLA Cultural Institutions Group member", ("institution", "organization_name", "organization", "name", "cig_member"),
                    cat_keys=("discipline", "agency_name"), music_always=False)


@source("dcla_programs", "gov", url="https://data.cityofnewyork.us/d/y6fv-k6p7", method="Socrata; DCLA program funding grantees", group="A")
def dcla_programs(ctx: Ctx):
    _generic_places(ctx, "y6fv-k6p7", "DCLA program grantee", ("organization_name", "organization", "grantee", "name", "recipient"),
                    cat_keys=("discipline", "program", "program_name", "fiscal_year"))


@source("queens_library", "gov", url="https://data.cityofnewyork.us/d/kh3d-xhq7", method="Socrata; Queens Library branches", group="A")
def queens_library(ctx: Ctx):
    _generic_places(ctx, "kh3d-xhq7", "Queens Public Library branch", ("name", "branch", "branch_name", "location"),
                    cat_keys=("type",))


@source("library_computer_centers", "gov", url="https://data.cityofnewyork.us/d/sejx-2gn3",
        method="Socrata; citywide public computer centers — NYPL/BPL/QPL branches (address source for all three systems)", group="A")
def library_computer_centers(ctx: Ctx):
    _generic_places(ctx, "sejx-2gn3", "public library branch (public computer centers dataset)",
                    ("name", "center_name", "location_name", "site_name"), cat_keys=("provider", "type", "borough"),
                    filt=lambda r, t: bool(re.search(r"librar", t, re.I)))


@source("nycha_facilities", "gov", url="https://data.cityofnewyork.us/d/crns-fw6u", method="Socrata; NYCHA community facilities", group="A")
def nycha_facilities(ctx: Ctx):
    _generic_places(ctx, "crns-fw6u", "NYCHA community facility", ("development", "facility_name", "name", "program_name"),
                    cat_keys=("facility_type", "program_type", "type"))


@source("march_inspections", "gov", url="https://data.cityofnewyork.us/d/b84a-xy2t",
        method="Socrata; MARCH (nightlife hotspot) inspections — establishment names/addresses", group="A")
def march_inspections(ctx: Ctx):
    _generic_places(ctx, "b84a-xy2t", "MARCH nightlife inspection", ("dba", "establishment_name", "business_name", "name"),
                    cat_keys=("establishment_type", "type", "category"))


@source("nysca_grants", "gov", url="https://data.ny.gov/d/5q72-7g66",
        method="Socrata; NYS Council on the Arts grant awards, NYC counties", group="A", )
def nysca_grants(ctx: Ctx):
    cols = columns(ctx, NYS, "5q72-7g66")
    cty = next((c for c in cols if "county" in c.lower()), None)
    counties = ",".join(f"'{c.upper()}'" for c in NYC_COUNTIES)
    agg = {}
    for batch in socrata_rows(ctx, NYS, "5q72-7g66", where=f"upper({cty}) in({counties})" if cty else None):
        for r in batch:
            ctx.stats["records"] = ctx.stats.get("records", 0) + 1
            org = pick(r, "organization_name", "organization", "grantee", "applicant")
            a = agg.setdefault(org, {"r": r, "grants": []})
            if len(a["grants"]) < 12:
                a["grants"].append({"type": "NYSCA grant", "id": pick(r, "grant_id", "contract"), "dates": [pick(r, "fiscal_year", "year")],
                                    "event_type": pick(r, "program", "discipline", "program_area"), "event_name": schema.clip(pick(r, "project_title", "description"), 100)})
    for org, a in agg.items():
        r = a["r"]
        txt = " ".join(str(g.get("event_type")) for g in a["grants"])
        ctx.add(source_record_id=org, source_url="https://data.ny.gov/d/5q72-7g66", name=org, category_raw=schema.clip("NYSCA grantee: " + txt, 200),
                city=pick(r, "city"), borough=COUNTY_BORO.get(str(r.get(cty) or "").lower()), zip=pick(r, "zip", "zip_code"),
                permits=a["grants"], music_evidence=schema.music_evidence(txt, None, kind="grant_program", max_items=2),
                exclusion_signals=schema.exclusion_signals(txt))


# ------------------------------------------------------------------ IRS EO BMF --
NYC_ZIP_RX = re.compile(r"^(1(0[0-2]\d\d|03\d\d|04[5-7]\d|1[0-6]\d\d|12[0-5]\d|13[5-9]\d|14\d\d|16\d\d))")


@source("irs_eo_bmf", "gov", url="https://www.irs.gov/pub/irs-soi/eo_ny.csv",
        method="IRS Exempt Organizations BMF (NY file), NYC ZIPs, NTEE A2x/A5x/A6x", group="A")
def irs_eo_bmf(ctx: Ctx):
    import csv, io
    p = ctx.get("https://www.irs.gov/pub/irs-soi/eo_ny.csv", interval=2, persist=False, timeout=300)
    if not p.ok:
        raise RuntimeError(f"IRS BMF -> {p.status}")
    rd = csv.DictReader(io.StringIO(p.body))
    for r in rd:
        ctx.stats["records"] = ctx.stats.get("records", 0) + 1
        ntee = (r.get("NTEE_CD") or "").strip()
        z = (r.get("ZIP") or "")[:5]
        if not (ntee[:2] in ("A2", "A5", "A6") and schema.borough_from_zip(z)):
            continue
        ctx.add(source_record_id=r.get("EIN"), source_url=f"https://apps.irs.gov/app/eos/details/?ein={r.get('EIN')}",
                name=r.get("NAME"), legal_name=r.get("NAME"), category_raw=f"NTEE {ntee}",
                status_raw=f"IRS status {r.get('STATUS')}", address_raw=addr_join(r.get("STREET"), r.get("CITY"), r.get("STATE"), z),
                street=r.get("STREET"), city=r.get("CITY"), zip=z,
                licenses=[{"type": f"IRS exempt org (subsection {r.get('SUBSECTION')})", "id": r.get("EIN"), "status": r.get("STATUS"),
                           "start": r.get("RULING"), "end": None}],
                music_evidence=([{"kind": "ntee", "excerpt": f"NTEE {ntee} (A6x = performing arts/music)", "url": None}] if ntee.startswith("A6") else None),
                exclusion_signals=["theatre"] if ntee.startswith("A65") else None,
                ntee=ntee, foundation=r.get("FOUNDATION"), activity=r.get("ACTIVITY"), revenue=r.get("REVENUE_AMT"),
                address_note="IRS address may be a mailing address")


# ------------------------------------------------------------------ DOB job filings: assembly occupancy / place of assembly --
def _dob_jobs(ctx: Ctx, dataset: str, label: str):
    cols = columns(ctx, NYC, dataset)
    occ = [c for c in cols if "occupanc" in c.lower() and "load" not in c.lower()]
    jt = next((c for c in cols if c.lower() in ("job_type", "jobtype", "job_type_code")), None)
    conds = [f"starts_with(upper({c}), 'A-')" for c in occ] + [f"upper({c}) like '%ASSEMBLY%'" for c in occ]
    if jt:
        conds.append(f"{jt}='PA'")
    if not conds:
        ctx.status = "empty"; ctx.notes.append(f"{label}: no occupancy / job type columns ({cols[:30]})"); return
    ctx.notes.append(f"{label}: where on {occ} + job_type PA")
    where = " OR ".join(conds)
    for batch in socrata_rows(ctx, NYC, dataset, where=where):
        for r in batch:
            ctx.stats["records"] = ctx.stats.get("records", 0) + 1
            occ_txt = "; ".join(f"{c}={r[c]}" for c in occ if r.get(c))
            hn = pick(r, "house__", "house_no", "house_number", "housenumber")
            stn = pick(r, "street_name", "streetname")
            st = addr_join(hn, stn)
            m = re.search(r"\b(A-?[1-5])\b", occ_txt)
            jid = pick(r, "job__", "job_number", "job_filing_number", "job_filing_name")
            ctx.add(source_record_id=jid, source_url=f"https://data.cityofnewyork.us/d/{dataset}", name=None,
                    category_raw=schema.clip(f"{label} job type {r.get(jt) if jt else ''}; {occ_txt}", 250),
                    status_raw=pick(r, "job_status_descrp", "job_status", "filing_status"),
                    address_raw=addr_join(st, pick(r, "borough"), "NY", pick(r, "zip", "zip_code", "postcode")),
                    street=st, borough=pick(r, "borough"), zip=pick(r, "zip", "zip_code", "postcode"),
                    lat=pick(r, "gis_latitude", "latitude"), lon=pick(r, "gis_longitude", "longitude"),
                    bin=pick(r, "bin__", "bin"), bbl=pick(r, "bbl"),
                    occupancy_group=m.group(1).upper().replace("A", "A-").replace("--", "-") if m else None,
                    permits=[{"type": f"DOB job filing ({label}) {r.get(jt) if jt else ''}".strip(), "id": jid,
                              "dates": [_d(pick(r, "pre__filing_date", "filing_date", "latest_action_date", "approved_date"))],
                              "event_type": "place of assembly" if (jt and r.get(jt) == "PA") else "assembly occupancy", "event_name": None}],
                    music_evidence=([{"kind": "occupancy", "excerpt": schema.clip(occ_txt), "url": None}] if m else None),
                    extras=extras_of(r, set(occ) | {"owner_s_first_name", "owner_s_last_name", "applicant_s_first_name",
                                                    "applicant_s_last_name", "owner_s_business_name", "owner_sphone__",
                                                    "applicant_license__", "applicant_professional_title", "owner_s_house_number",
                                                    "owner_shouse_street_name", "owner_s_phone__", "filing_representative_first_name",
                                                    "filing_representative_last_name", "owner_first_name", "owner_last_name",
                                                    "applicant_first_name", "applicant_last_name", "owner_name"}, cap=20))
        ctx.flush()


@source("dob_jobs_bis", "gov", url="https://data.cityofnewyork.us/d/ic3t-wcy2",
        method="Socrata; DOB (BIS) job filings with assembly occupancy (A-*) or job type PA (place of assembly)", group="A")
def dob_jobs_bis(ctx: Ctx):
    _dob_jobs(ctx, "ic3t-wcy2", "BIS")


@source("dob_jobs_now", "gov", url="https://data.cityofnewyork.us/d/w9ak-ipjd",
        method="Socrata; DOB NOW Build job filings with assembly occupancy", group="A")
def dob_jobs_now(ctx: Ctx):
    _dob_jobs(ctx, "w9ak-ipjd", "DOB NOW")
