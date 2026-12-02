"""Sources table (data/collect/sources.parquet + docs/collect/sources.md) and DuckDB rebuild."""
from __future__ import annotations

import json
from datetime import datetime, timezone

import pandas as pd

from .. import config
from . import schema

DOCS = config.ROOT / "docs" / "collect"
DUCKDB = schema.COLLECT / "collect.duckdb"
STATUS_RANK = {"done": 0, "empty": 1, "skipped": 2, "partial": 3, "blocked": 4, "error": 5}

# Sources that are probed/decided without a collector run (blocked re-probes, skipped by rule).
MANUAL = schema.COLLECT / "sources_manual.json"


def _agg_stats() -> pd.DataFrame:
    rows = []
    for p in sorted(schema.STATS_DIR.glob("*.json")):
        d = json.loads(p.read_text())
        rows.append(d)
    if MANUAL.exists():
        for d in json.loads(MANUAL.read_text()):
            rows.append(d)
    if not rows:
        return pd.DataFrame()
    S = pd.DataFrame(rows)
    out = []
    for src, g in S.groupby("source"):
        st = sorted(g["status"], key=lambda s: STATUS_RANK.get(s, 9))
        # all shards done -> done; any partial/error -> partial; blocked if all blocked
        if all(s == "blocked" for s in st):
            status = "blocked"
        elif all(s in ("done", "empty") for s in st):
            status = "done" if "done" in st else "empty"
        elif all(s == "skipped" for s in st):
            status = "skipped"
        else:
            status = "partial"
        out.append({"source": src, "source_type": g["source_type"].iloc[0], "group": g.get("group", pd.Series([""])).iloc[0],
                    "url": g["url"].iloc[0], "method": g["method"].iloc[0], "robots": g.get("robots", pd.Series(["n/a"])).iloc[0],
                    "status": status, "shards": len(g), "records_fetched": int(g["records_fetched"].fillna(0).sum()),
                    "runtime_s": int(g["runtime_s"].fillna(0).sum()),
                    "notes": " | ".join(sorted({n for n in g["notes"].fillna("") if n}))[:600],
                    "last_run": g["finished_at"].max() if "finished_at" in g else None})
    return pd.DataFrame(out)


def run() -> dict:
    O = schema.read_all()
    S = _agg_stats()
    if len(O):
        O["src_base"] = O["source"]
        comp = O.groupby("src_base").agg(
            observations=("obs_id", "size"),
            with_geocode=("geo_lat", lambda s: int(s.notna().sum())),
            with_bin=("bin", lambda s: int(s.notna().sum())),
            with_phone=("phone", lambda s: int(s.notna().sum())),
            with_website=("website", lambda s: int(s.notna().sum())),
            with_music_evidence=("music_evidence", lambda s: int(s.notna().sum())),
        ).reset_index().rename(columns={"src_base": "source"})
        S = S.merge(comp, on="source", how="outer") if len(S) else comp
    for c in ("observations", "with_geocode", "with_bin", "with_phone", "with_website", "with_music_evidence",
              "records_fetched", "runtime_s"):
        if c in S:
            S[c] = S[c].fillna(0).astype(int)
    for c in ("group", "source_type", "status", "url", "method", "robots", "notes"):
        if c not in S:
            S[c] = None
    S["status"] = S["status"].fillna("done")
    S = S.sort_values(["group", "source"], na_position="last")
    S.to_parquet(schema.COLLECT / "sources.parquet", index=False)
    DOCS.mkdir(parents=True, exist_ok=True)
    cols = ["group", "source", "source_type", "status", "observations", "records_fetched", "with_geocode", "with_phone",
            "with_website", "with_music_evidence", "runtime_s", "robots", "method", "url", "notes"]
    cols = [c for c in cols if c in S]
    md = [f"# Citywide collection — sources\n", f"_Generated {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC by `python -m musicmap.collect summary`._\n",
          f"Total observations: **{len(O):,}** across **{S['source'].nunique()}** sources.\n",
          "| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in S[cols].itertuples(index=False):
        md.append("| " + " | ".join(str(x if pd.notna(x) else "").replace("|", "/").replace("\n", " ")[:220] for x in r) + " |")
    if len(O):
        md += ["", "## Observations by borough", "", "| borough | observations |", "|---|---|"]
        for b, n in O["borough"].fillna("(none)").value_counts().items():
            md.append(f"| {b} | {n:,} |")
    (DOCS / "sources.md").write_text("\n".join(md) + "\n")
    rebuild_duckdb()
    return {"sources": len(S), "observations": len(O)}


def rebuild_duckdb():
    import duckdb
    if DUCKDB.exists():
        DUCKDB.unlink()
    con = duckdb.connect(str(DUCKDB))
    glob = str(schema.OBS_DIR / "*.parquet")
    con.execute(f"CREATE TABLE observations AS SELECT * FROM read_parquet('{glob}', union_by_name=true)")
    sp = schema.COLLECT / "sources.parquet"
    if sp.exists():
        con.execute(f"CREATE TABLE sources AS SELECT * FROM read_parquet('{sp}')")
    gc = list((schema.COLLECT / "geocache").glob("*.parquet"))
    if gc:
        con.execute(f"CREATE TABLE geocache AS SELECT * FROM read_parquet('{schema.COLLECT / 'geocache' / '*.parquet'}', union_by_name=true)")
    con.close()
