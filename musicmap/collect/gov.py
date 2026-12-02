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
    counties = ",".join(f"'{c}'" for c in NYC_COUNTIES)
    for batch in socrata_rows(ctx, NYS, dataset, where=f"premisescounty in({counties})"):
        for r in batch:
            ctx.stats["records"] = ctx.stats.get("records", 0) + 1
            lat, lon = _pt(r.get("georeference"))
            desc = r.get("description")
            addr = r.get("actualaddressofpremises")
            ctx.add(source_record_id=r.get("licensepermitid"),
                    source_url=f"https://data.ny.gov/d/{dataset}",
                    name=r.get("dba") or r.get("legalname"), legal_name=r.get("legalname"), dba=r.get("dba"),
                    category_raw=desc, status_raw=status_label,
                    address_raw=", ".join(x for x in (addr, r.get("additionaladdressinformation"), r.get("city"), "NY", r.get("zipcode")) if x),
                    street=addr, city=r.get("city"), borough=COUNTY_BORO.get((r.get("premisescounty") or "").lower()),
                    zip=r.get("zipcode"), lat=lat, lon=lon,
                    licenses=[{"type": f"SLA {r.get('class')} {desc}", "id": r.get("licensepermitid"), "status": status_label,
                               "start": _d(r.get("originalissuedate")), "end": _d(r.get("expirationdate")),
                               "legacy_serial": r.get("legacyserialnumber")}],
                    music_evidence=([{"kind": "license_class", "excerpt": desc, "url": None}]
                                    if re.search(r"cabaret|club|theat", desc or "", re.I) else None),
                    exclusion_signals=["theatre"] if re.search(r"theat", desc or "", re.I) else None,
                    aka_address=r.get("akaaddress"), parent_license=r.get("parentlicenseid"))
        ctx.flush()


@source("nysla_active", "gov", url="https://data.ny.gov/d/9s3h-dpkz", method="Socrata SODA, NYC counties", group="A")
def nysla_active(ctx: Ctx):
    _sla_rows(ctx, "9s3h-dpkz", "active")
