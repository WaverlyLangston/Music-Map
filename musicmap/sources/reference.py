"""Reference datasets used to resolve leads to physical places.

All run inside GitHub Actions (the dev workspace can't reach these hosts).
Outputs land in data/reference/*.parquet / *.geojson and are committed.
"""
from __future__ import annotations

import json
import subprocess
import sys

import pandas as pd

from .. import config
from ..fetch import Fetcher

ZIPS = config.PILOT_ZCTAS


def _socrata_all(f: Fetcher, base: str, where: str | None = None, limit: int = 50000) -> list[dict]:
    rows, offset = [], 0
    while True:
        params = {"$limit": limit, "$offset": offset}
        if where:
            params["$where"] = where
        p = f.get(base, params=params, max_age_h=20, check_robots=False)  # open-data API
        if not p.ok:
            raise RuntimeError(f"{base} -> {p.status}: {p.body[:300]}")
        batch = p.json()
        rows += batch
        if len(batch) < limit:
            return rows
        offset += limit


def modzcta() -> dict:
    """Pilot ZCTA polygons (NYC DOHMH MODZCTA, which equals ZCTA for these 3 codes)."""
    f = Fetcher("nycod", min_interval=1)
    zlist = ",".join(f"'{z}'" for z in ZIPS)
    p = f.get("https://data.cityofnewyork.us/resource/pri4-ifjk.geojson",
              params={"$where": f"modzcta in({zlist})"}, check_robots=False)
    gj = p.json()
    assert len(gj["features"]) == len(ZIPS), f"expected {len(ZIPS)} ZCTAs, got {len(gj['features'])}"
    (config.REF / "pilot_zctas.geojson").write_text(json.dumps(gj))
    return {"zctas": len(gj["features"])}


def sla() -> dict:
    """NYS Liquor Authority active licenses in the pilot ZIPs (data.ny.gov 9s3h-dpkz)."""
    f = Fetcher("nysla", min_interval=1)
    base = "https://data.ny.gov/resource/9s3h-dpkz.json"
    sample = f.get(base, params={"$limit": 1}, check_robots=False).json()
    zipcol = next(k for k in sample[0] if "zip" in k.lower())
    zlist = ",".join(f"'{z}'" for z in ZIPS)
    rows = _socrata_all(f, base, where=f"starts_with({zipcol}, '100')")
    df = pd.DataFrame(rows)
    df["zip5"] = df[zipcol].astype(str).str[:5]
    df = df[df["zip5"].isin(ZIPS)].copy()
    df.to_parquet(config.REF / "sla_licenses.parquet", index=False)
    (config.REF / "sla_columns.json").write_text(json.dumps(list(sample[0].keys())))
    return {"sla_rows": len(df), "zip_column": zipcol, "where_used": zlist}


def dohmh() -> dict:
    """DOHMH restaurant inspections: DBA, phone, BIN, BBL, lat/lon (43nn-pn8j). One row per CAMIS."""
    f = Fetcher("nycod", min_interval=1)
    zlist = ",".join(f"'{z}'" for z in ZIPS)
    rows = _socrata_all(
        f, "https://data.cityofnewyork.us/resource/43nn-pn8j.json",
        where=f"zipcode in({zlist})")
    df = pd.DataFrame(rows)
    keep = [c for c in ["camis", "dba", "building", "street", "zipcode", "phone", "cuisine_description",
                        "latitude", "longitude", "bin", "bbl", "inspection_date"] if c in df]
    df = (df[keep].sort_values("inspection_date", ascending=False)
          .drop_duplicates("camis"))
    df.to_parquet(config.REF / "dohmh_places.parquet", index=False)
    return {"dohmh_places": len(df)}


OVERPASS_Q = """
[out:json][timeout:120];
(
  nwr["name"]["amenity"]({s},{w},{n},{e});
  nwr["name"]["leisure"]({s},{w},{n},{e});
  nwr["name"]["tourism"]({s},{w},{n},{e});
  nwr["name"]["club"]({s},{w},{n},{e});
  nwr["name"]["shop"="music"]({s},{w},{n},{e});
);
out center tags;
"""


def osm_pois() -> dict:
    """Named POIs in the pilot bbox from Overpass (for venue enrichment)."""
    f = Fetcher("osm", min_interval=5)
    w, s, e, n = config.PILOT_BBOX
    q = OVERPASS_Q.format(s=s - .003, w=w - .003, n=n + .003, e=e + .003)
    p = None
    for url in ("https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"):
        p = f.get(url, params={"data": q}, check_robots=False)
        if p.ok:
            break
    els = p.json()["elements"]
    recs = []
    for el in els:
        t = el.get("tags", {})
        lat = el.get("lat") or el.get("center", {}).get("lat")
        lon = el.get("lon") or el.get("center", {}).get("lon")
        recs.append({
            "osm_id": f"{el['type']}/{el['id']}", "name": t.get("name"), "alt_name": t.get("alt_name"),
            "amenity": t.get("amenity"), "leisure": t.get("leisure"), "tourism": t.get("tourism"),
            "housenumber": t.get("addr:housenumber"), "street": t.get("addr:street"),
            "postcode": t.get("addr:postcode"), "phone": t.get("phone") or t.get("contact:phone"),
            "website": t.get("website") or t.get("contact:website") or t.get("url"),
            "live_music": t.get("live_music"), "lat": lat, "lon": lon,
        })
    df = pd.DataFrame(recs)
    df.to_parquet(config.REF / "osm_pois.parquet", index=False)
    return {"osm_pois": len(df)}


def overture_places() -> dict:
    """Overture Places in the pilot bbox via the `overturemaps` CLI (latest release)."""
    w, s, e, n = config.PILOT_BBOX
    out = config.REF / "overture_places.parquet"
    cmd = [sys.executable, "-m", "overturemaps", "download",
           f"--bbox={w-.003},{s-.003},{e+.003},{n+.003}", "-f", "geoparquet", "--type=place", "-o", str(out)]
    subprocess.run(cmd, check=True)
    import duckdb
    con = duckdb.connect()
    con.execute("INSTALL spatial; LOAD spatial;")
    cols = {r[0] for r in con.execute(f"DESCRIBE SELECT * FROM read_parquet('{out}')").fetchall()}
    cat = "basic_category" if "basic_category" in cols else ("categories.primary" if "categories" in cols else "NULL")
    status = "operating_status" if "operating_status" in cols else "NULL"
    emails = "emails[1]" if "emails" in cols else "NULL"
    df = con.execute(f"""
      SELECT id AS overture_id, names."primary" AS name, {cat} AS category, {status} AS operating_status,
             addresses[1].freeform AS street, addresses[1].postcode AS postcode,
             websites[1] AS website, phones[1] AS phone, {emails} AS email, socials AS socials,
             confidence, ST_Y(geometry) AS lat, ST_X(geometry) AS lon
      FROM read_parquet('{out}')
      WHERE coalesce({status}, 'open') NOT IN ('permanently_closed', 'closed')""").df()
    df.to_parquet(out, index=False)
    return {"overture_places": len(df)}


ALL = {"modzcta": modzcta, "sla": sla, "dohmh": dohmh, "osm": osm_pois, "overture": overture_places}
