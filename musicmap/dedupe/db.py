"""Build data/dedupe/dedupe.duckdb (gitignored) from the committed parquet outputs.

Tables: venues, venue_values, links, pair_decisions.
Views:  venue_best      one row per venue with the preferred value of every field
        venue_conflicts one row per (venue, field) that holds more than one distinct value

Types are kept to ones Postgres also has (TEXT, BIGINT, DOUBLE PRECISION, BOOLEAN, TIMESTAMP, TEXT[]),
so the tables can be copied to Postgres/PostGIS as they are.
"""
from __future__ import annotations

from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "dedupe"
DB = OUT / "dedupe.duckdb"

PG = {"VARCHAR": "TEXT", "DOUBLE": "DOUBLE PRECISION", "BIGINT": "BIGINT", "BOOLEAN": "BOOLEAN",
      "VARCHAR[]": "TEXT[]", "INTEGER": "BIGINT"}
TS = {"first_seen", "last_seen"}


def _create(con, name: str) -> None:
    src = (OUT / f"{name}.parquet").as_posix()
    cols = con.execute(f"DESCRIBE SELECT * FROM read_parquet('{src}')").fetchall()
    sel = []
    for col, typ, *_ in cols:
        t = "TIMESTAMP" if col in TS else PG.get(typ, "TEXT")
        expr = f"TRY_CAST(\"{col}\" AS TIMESTAMP)" if t == "TIMESTAMP" else f"CAST(\"{col}\" AS {t})"
        sel.append(f"{expr} AS \"{col}\"")
    con.execute(f"CREATE OR REPLACE TABLE {name} AS SELECT {', '.join(sel)} FROM read_parquet('{src}')")


def build() -> None:
    if DB.exists():
        DB.unlink()
    con = duckdb.connect(DB.as_posix())
    for t in ("venues", "venue_values", "links", "pair_decisions"):
        _create(con, t)
    con.execute("""
        CREATE OR REPLACE VIEW venue_best AS
        SELECT v.*,
               COALESCE(c.n_conflict_fields, 0) AS n_conflict_fields
        FROM venues v
        LEFT JOIN (SELECT venue_id, COUNT(*) AS n_conflict_fields
                   FROM (SELECT venue_id, field FROM venue_values
                         GROUP BY venue_id, field HAVING COUNT(DISTINCT value_norm) > 1) x
                   GROUP BY venue_id) c USING (venue_id)
    """)
    con.execute("""
        CREATE OR REPLACE VIEW venue_conflicts AS
        SELECT venue_id, field,
               COUNT(DISTINCT value_norm)                                   AS n_values,
               MAX(CASE WHEN is_best THEN value END)                        AS best_value,
               LIST(value ORDER BY is_best DESC, n_sources DESC, n_obs DESC) AS "values",
               LIST(array_to_string(sources, ',') ORDER BY is_best DESC, n_sources DESC, n_obs DESC)
                                                                            AS value_sources
        FROM venue_values
        GROUP BY venue_id, field
        HAVING COUNT(DISTINCT value_norm) > 1
    """)
    for t in ("venues", "venue_values", "links", "pair_decisions", "venue_best", "venue_conflicts"):
        print(t, con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0])
    con.close()


if __name__ == "__main__":
    build()
