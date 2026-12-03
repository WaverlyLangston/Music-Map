"""Stage 9b: data/eventdedupe/eventdedupe.duckdb (gitignored) with views event_best, event_conflicts, event_family.

Types are TEXT, BIGINT, DOUBLE PRECISION, BOOLEAN and TEXT[] so the tables copy to Postgres as they are.
"""
from __future__ import annotations

import duckdb

from .prep import OUT


def build():
    p = OUT / "eventdedupe.duckdb"
    if p.exists():
        p.unlink()
    con = duckdb.connect(str(p))
    con.execute(f"create table events as select * from read_parquet('{OUT}/events.parquet')")
    con.execute(f"create table event_values as select * from read_parquet('{OUT}/event_values_*.parquet', union_by_name=true)")
    for t in ("links", "relations", "date_conflicts", "pair_decisions", "performer_keys", "registry"):
        con.execute(f"create table {t} as select * from read_parquet('{OUT}/{t}.parquet')")
    con.execute("""
        create view event_best as
        select e.*, coalesce(c.n_conflicting_fields, 0) as n_conflicting_fields
        from events e left join (
            select event_id, count(distinct field) as n_conflicting_fields from (
                select event_id, field from event_values
                where field in ('title','date','start_local','doors_local','venue_name','price_min','price_max','age_policy','status')
                group by 1, 2 having count(*) > 1) group by 1) c using (event_id)""")
    con.execute("""
        create view event_conflicts as
        select event_id, field, list(value order by is_best desc, n_sources desc) as values_best_first,
               list(array_to_string(sources, ',') order by is_best desc, n_sources desc) as sources
        from event_values group by 1, 2 having count(*) > 1""")
    con.execute("""
        create view event_family as
        select e.event_id, e.event_kind, e.title, e.date, e.parent_id, p.title as parent_title, e.same_night_group,
               e.series_id, s.title as series_title,
               (select count(*) from events c where c.parent_id = e.event_id) as n_children,
               (select count(*) from events c where c.series_id = e.event_id) as n_series_members
        from events e left join events p on p.event_id = e.parent_id left join events s on s.event_id = e.series_id""")
    n = con.execute("select count(*) from event_best").fetchall()[0][0]
    print("eventdedupe.duckdb:", n, "events")
    con.close()


if __name__ == "__main__":
    build()
