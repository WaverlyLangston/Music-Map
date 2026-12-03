"""Sources table (data/events/sources.parquet + docs/events/sources.md), coverage stats and the DuckDB rebuild."""
from __future__ import annotations

import json
from datetime import datetime, timezone

import pandas as pd

from . import schema

DOCS = schema.config.ROOT / "docs" / "events"


def _stats() -> dict:
    out = {}
    for f in sorted(schema.STATS_DIR.glob("*.json")):
        if f.name.startswith("_"):
            continue
        d = json.loads(f.read_text())
        name = d["source"]
        o = out.setdefault(name, {**{k: d.get(k) for k in ("source", "source_type", "tier", "url", "found_how", "method",
                                                              "key", "terms", "status")},
                                  "robots": {}, "notes": [], "runtime_s": 0, "stats": {}})
        o["robots"].update(d.get("robots") or {})
        if d.get("notes"):
            o["notes"].append(d["notes"])
        o["runtime_s"] += d.get("runtime_s") or 0
        for k, v in (d.get("stats") or {}).items():
            if isinstance(v, (int, float)):
                o["stats"][k] = o["stats"].get(k, 0) + v
        rank = {"error": 0, "blocked": 1, "needs_key": 2, "partial": 3, "empty": 4, "skipped": 4, "done": 5}
        if rank.get(d.get("status"), 0) < rank.get(o["status"], 0):
            o["status"] = d.get("status")
    return out


def completeness(ev: pd.DataFrame, pf: pd.DataFrame, vn: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for s, e in ev.groupby("source"):
        ids = set(e["event_obs_id"])
        p = pf[pf["event_obs_id"].isin(ids)]
        v = vn[vn["event_obs_id"].isin(ids)]
        n = len(e)
        has_p = set(p["event_obs_id"])
        rows.append({
            "source": s, "events": n, "performers": len(p), "venues": len(v),
            "pct_start_time": round(100 * e["start_local"].notna().mean(), 1),
            "pct_doors": round(100 * e["doors_local"].notna().mean(), 1),
            "pct_performers": round(100 * e["event_obs_id"].isin(has_p).mean(), 1),
            "pct_role_stated": round(100 * (p["role_basis"] == "stated").mean(), 1) if len(p) else None,
            "pct_performer_ids": round(100 * (p["source_performer_id"].notna() | p["performer_url_on_source"].notna()).mean(), 1) if len(p) else None,
            "pct_venue_id": round(100 * (v["source_venue_id"].notna() | v["venue_url_on_source"].notna()).mean(), 1),
            "pct_address": round(100 * (v["street"].notna() | v["address_raw"].notna()).mean(), 1),
            "pct_geocode_bin": round(100 * v["bin"].notna().mean(), 1),
            "pct_ticket_url": round(100 * e["ticket_url"].notna().mean(), 1),
            "pct_price": round(100 * (e["price_min"].notna() | e["price_text"].notna() | e["free"].fillna(False)).mean(), 1),
            "pct_genre": round(100 * e["genre_raw"].notna().mean(), 1),
            "pct_description": round(100 * e["description_len"].notna().mean(), 1),
            "scope_keep": int((e["scope"] == "keep").sum()), "scope_borderline": int((e["scope"] == "borderline").sum()),
        })
    return pd.DataFrame(rows)


def run() -> dict:
    ev, pf, vn = schema.read_table("events"), schema.read_table("performers"), schema.read_table("venues")
    comp = completeness(ev, pf, vn).set_index("source") if len(ev) else pd.DataFrame()
    st = _stats()
    rows = []
    for name, d in st.items():
        s = d["stats"]
        found_dec = s.get("seen", 0) - sum(s.get(k, 0) for k in ("dropped_date_outside_window", "dropped_no_date",
                                                                    "dropped_outside_nyc", "dropped_location_unknown"))
        r = {"source": name, "source_type": d["source_type"], "tier": d["tier"], "url": d["url"], "found_how": d["found_how"],
             "method": d["method"], "robots": ", ".join(f"{h}: {v}" for h, v in sorted(d["robots"].items())) or "n/a",
             "key_needed": d.get("key") or "", "terms": d.get("terms") or "free, no key", "status": d["status"],
             "sightings": s.get("seen", 0), "december_nyc_found": max(found_dec, 0), "kept_after_scope": s.get("kept", 0),
             "dropped_scope": sum(v for k, v in s.items() if k.startswith("dropped_scope_")),
             "dropped_date": s.get("dropped_date_outside_window", 0) + s.get("dropped_no_date", 0),
             "dropped_location": s.get("dropped_outside_nyc", 0) + s.get("dropped_location_unknown", 0),
             "requests": s.get("requests", 0), "runtime_s": d["runtime_s"], "notes": "; ".join(d["notes"])[:600]}
        if name in comp.index:
            r.update(comp.loc[name].to_dict())
        rows.append(r)
    man = json.loads((schema.EV / "sources_manual.json").read_text())["sources"]
    for m in man:
        if m["source"] in st:
            continue
        pr = schema.PROBE_DIR / f"{m.get('probe')}.json"
        rob = json.loads(pr.read_text()).get("robots") if pr.exists() else None
        rows.append({"source": m["source"], "source_type": m["source_type"], "tier": m["tier"], "url": m["url"],
                     "found_how": m["found_how"], "method": m["method"], "robots": rob or "n/a",
                     "key_needed": "", "terms": "", "status": m["status"], "notes": m["notes"]})
    df = pd.DataFrame(rows).sort_values(["tier", "status", "source"])
    df.to_parquet(schema.EV / "sources.parquet", index=False)
    write_md(df, ev, pf, vn)
    build_db()
    return {"sources": len(df), "by_status": df["status"].value_counts().to_dict(), "events": len(ev),
            "performers": len(pf), "venues": len(vn)}


def write_md(df, ev, pf, vn):
    DOCS.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    L = [f"# Event collection — sources\n", f"_Generated {now} by `python -m musicmap.events summary`._\n",
         f"Totals: **{len(ev):,} event observations**, {len(pf):,} performer rows, {len(vn):,} venue rows "
         f"from {ev['source'].nunique() if len(ev) else 0} sources. Status of {len(df)} sources: "
         + ", ".join(f"{k} {v}" for k, v in df["status"].value_counts().items()) + ".\n",
         "Tier: 1 = DIY / small listings, 2 = ticketing platforms, 3 = large ticketing and keyed APIs. "
         "`december_nyc_found` = sightings dated 2026-12-01..31 inside the five boroughs; `kept_after_scope` = after the "
         "music-scope filter (borderline kept and tagged). Percentages are of kept events (venue/performer columns: of those rows).\n"]
    cols = ["tier", "source", "source_type", "status", "method", "robots", "key_needed", "december_nyc_found", "kept_after_scope",
            "dropped_scope", "pct_start_time", "pct_doors", "pct_performers", "pct_performer_ids", "pct_venue_id", "pct_address",
            "pct_geocode_bin", "pct_ticket_url", "pct_price", "pct_genre", "pct_description", "runtime_s", "url", "found_how", "terms", "notes"]
    cols = [c for c in cols if c in df.columns]
    L.append("| " + " | ".join(cols) + " |")
    L.append("|" + "---|" * len(cols))
    for r in df[cols].itertuples(index=False):
        L.append("| " + " | ".join("" if (v is None or (isinstance(v, float) and pd.isna(v))) else str(v).replace("|", "/").replace("\n", " ")
                                   for v in r) + " |")
    (DOCS / "sources.md").write_text("\n".join(L) + "\n")


def build_db():
    import duckdb
    p = schema.EV / "events.duckdb"
    if p.exists():
        p.unlink()
    con = duckdb.connect(str(p))
    for t in ("events", "performers", "venues"):
        g = str(schema.OBS / t / "*.parquet")
        if list((schema.OBS / t).glob("*.parquet")):
            con.execute(f"CREATE TABLE {t}_obs AS SELECT * FROM read_parquet('{g}', union_by_name=true)")
    if (schema.EV / "sources.parquet").exists():
        con.execute(f"CREATE TABLE sources AS SELECT * FROM read_parquet('{schema.EV / 'sources.parquet'}')")
    con.close()
