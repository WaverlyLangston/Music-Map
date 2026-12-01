"""Assemble one unified record table from leads + reference sources (pilot ZCTAs only)."""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from .. import config
from .normalize import domain, house_number, name_key, norm_name, norm_phone, norm_street

COLS = ["unique_id", "source", "source_id", "kind", "name", "alt_name", "name_norm", "name_key",
        "house", "street_norm", "address", "bin", "bbl", "zcta", "lat", "lon", "phone", "website",
        "domain", "socials", "category", "source_url"]


def _finish(df: pd.DataFrame, source: str, kind: str) -> pd.DataFrame:
    df = df.copy()
    df["source"] = source
    df["kind"] = kind
    df["unique_id"] = source + "|" + df["source_id"].astype(str)
    df["name_norm"] = df["name"].map(norm_name)
    df["name_key"] = df["name"].map(name_key)
    addr_src = df["g_label"] if "g_label" in df else df.get("address")
    df["address"] = df.get("g_label", pd.Series(index=df.index, dtype=object)).fillna(df.get("address"))
    df["house"] = addr_src.map(house_number) if addr_src is not None else ""
    df["street_norm"] = df.get("g_street", pd.Series(index=df.index, dtype=object)).fillna("").map(norm_street)
    df["lat"] = pd.to_numeric(df.get("g_lat", df.get("lat")), errors="coerce").fillna(pd.to_numeric(df.get("lat"), errors="coerce"))
    df["lon"] = pd.to_numeric(df.get("g_lon", df.get("lon")), errors="coerce").fillna(pd.to_numeric(df.get("lon"), errors="coerce"))
    df["phone"] = df.get("phone", pd.Series(index=df.index, dtype=object)).map(norm_phone)
    df["domain"] = df.get("website", pd.Series(index=df.index, dtype=object)).map(domain)
    for c in COLS:
        if c not in df:
            df[c] = None
    df["bin"] = df["bin"].astype("string").str.replace(r"\.0$", "", regex=True)
    df.loc[df["bin"].isin(["1000000", "2000000", "3000000", "4000000", "5000000", "0"]), "bin"] = None  # placeholder BINs
    df["bbl"] = df["bbl"].astype("string").str.replace(r"\.0$", "", regex=True)
    return df[COLS]


def load_records() -> pd.DataFrame:
    parts = []
    L = pd.read_parquet(config.LEADS / "leads_geocoded.parquet")
    L = L[L["zcta"].notna()].copy()
    L["source_id"] = L["source_venue_id"]
    L["source_url"] = L["source_venue_url"]
    L = L.drop_duplicates(["source", "source_id"])
    parts.append(_finish(L, "__lead__", "lead").assign(
        source=L["source"].values, unique_id=(L["source"] + "|" + L["source_id"].astype(str)).values))

    O = pd.read_parquet(config.REF / "osm_geocoded.parquet")
    O = O[O["zcta"].notna()].copy()
    O["source_id"], O["alt_name"] = O["osm_id"], O["alt_name"]
    O["category"] = O["amenity"].fillna(O["leisure"]).fillna(O["tourism"])
    O["source_url"] = "https://www.openstreetmap.org/" + O["osm_id"]
    parts.append(_finish(O, "osm", "ref"))

    V = pd.read_parquet(config.REF / "overture_geocoded.parquet")
    V = V[V["zcta"].notna()].copy()
    V["source_id"] = V["overture_id"]
    V["socials"] = V["socials"].map(lambda x: json.dumps(list(x)) if isinstance(x, (list, np.ndarray)) else None)
    parts.append(_finish(V, "overture", "ref"))

    S = pd.read_parquet(config.REF / "sla_geocoded.parquet")
    S = S[S["zcta"].notna()].copy()
    cols = S.columns
    serial = next((c for c in ("licensepermitid", "license_permit_id") if c in cols), None) or \
        next((c for c in cols if "serial" in c), None)
    dba = next((c for c in cols if "dba" in c or "doing_business" in c or "trade" in c), None)
    legal = next((c for c in cols if "legal" in c or ("premise" in c and "name" in c)), None)
    S["source_id"] = S[serial].astype(str)
    S["name"] = S[dba].where(S[dba].notna() & (S[dba].astype(str).str.strip() != ""), S[legal]) if dba else S[legal]
    S["alt_name"] = S[legal] if legal else None
    cls = next((c for c in cols if "class" in c and "desc" in c), None) or next((c for c in cols if "type" in c), None)
    S["category"] = S[cls] if cls else None
    parts.append(_finish(S, "nysla", "ref"))

    D = pd.read_parquet(config.REF / "dohmh_geocoded.parquet")
    D = D[D["zcta"].notna()].copy()
    D["source_id"], D["name"] = D["camis"], D["dba"]
    D["address"] = D["building"].fillna("") + " " + D["street"].fillna("")
    D["g_street"] = D["street"]
    D["category"] = D["cuisine_description"]
    parts.append(_finish(D, "dohmh", "ref"))

    R = pd.concat(parts, ignore_index=True)
    R = R[R["name_norm"].str.len() > 0].drop_duplicates("unique_id").reset_index(drop=True)
    return R
