"""Socrata catalog sweep: find dataset IDs + columns on NYC and NYS open data portals."""
from __future__ import annotations

import json

from .. import config
from ..fetch import Fetcher

CAT = "https://api.us.socrata.com/api/catalog/v1"
QUERIES = {
    "data.cityofnewyork.us": [
        "restaurant inspection", "legally operating businesses", "DCWP license", "issued licenses", "cabaret",
        "public dance hall", "sidewalk cafe", "catering", "certificate of occupancy", "place of assembly",
        "DOB NOW certificate of occupancy", "permitted event", "street activity permit", "block party",
        "parks special event", "parks events", "nyc parks events listing", "special events", "film permits",
        "bandshell", "parks facilities", "parks properties", "amphitheater", "cultural organizations",
        "cultural institutions group", "DCLA", "cultural affairs", "library branches", "NYPL locations",
        "Brooklyn Public Library", "Queens Library", "music", "concert", "live music", "nightlife",
        "Office of Nightlife", "SAPO", "CECM", "event permit", "DOB job application filings", "public assembly",
        "places of worship", "community centers", "senior centers", "NYCHA community centers", "food service establishment",
        "mobile food", "liquor", "theater", "performing arts", "SummerStage", "Mayor's office events",
        "NYC events calendar", "school auditorium", "business improvement district", "storefront",
        "PLUTO", "building footprints", "zip code", "Shape Up", "free events", "cultural",
    ],
    "data.ny.gov": [
        "liquor authority", "liquor license", "active corporations", "corporations", "SLA expired",
        "liquor authority historical", "pending licenses", "arts", "music", "council on the arts", "NYSCA",
        "certificate of incorporation", "not-for-profit", "state parks events",
    ],
}


def run() -> dict:
    f = Fetcher("socrata_catalog", min_interval=1.0, persist=False)
    out_dir = config.DATA / "collect" / "catalog"
    out_dir.mkdir(parents=True, exist_ok=True)
    stats = {}
    for dom, qs in QUERIES.items():
        found = {}
        for q in qs:
            p = f.get(CAT, params={"domains": dom, "q": q, "limit": 25, "only": "dataset,map,file,href"}, check_robots=False)
            if not p.ok:
                stats[f"{dom}:{q}"] = p.status
                continue
            for r in p.json().get("results", []):
                res = r.get("resource", {})
                rid = res.get("id")
                if not rid:
                    continue
                e = found.setdefault(rid, {
                    "id": rid, "name": res.get("name"), "type": res.get("type"),
                    "updated": res.get("data_updated_at") or res.get("updatedAt"),
                    "columns": res.get("columns_field_name", [])[:80],
                    "desc": (res.get("description") or "")[:300],
                    "permalink": r.get("permalink"), "queries": []})
                e["queries"].append(q)
        (out_dir / f"{dom}.json").write_text(json.dumps(sorted(found.values(), key=lambda x: x["name"] or ""), indent=1))
        stats[dom] = len(found)
    return stats
