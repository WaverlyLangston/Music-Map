"""Profile the dedupe output for the display stage: candidate counts per field and disagreement, scope mix."""
from __future__ import annotations

from musicmap.eventdisplay.common import OUT, con

FIELDS = {
    "title": "v_core", "date": "v_core", "start_local": "v_core", "doors_local": "v_core", "end_local": "v_core",
    "price_min": "v_core", "price_max": "v_core", "free": "v_core", "age_policy": "v_core", "status": "v_core",
    "description_hash": "v_core", "venue_name": "v_venue", "room": "v_venue", "performer": "v_performers",
    "ticket_url": "v_links", "event_link": "v_links", "source_url": "v_links",
}


def main():
    c = con()
    rows = []
    for f, t in FIELDS.items():
        r = c.execute(f"""
          with n as (select e.event_id, count(distinct v.value_norm) k
                     from ev e left join {t} v on v.event_id=e.event_id and v.field='{f}' group by 1)
          select '{f}', sum((k=0)::int), sum((k=1)::int), sum((k>=2)::int) from n""").fetchone()
        rows.append(r)
    print(f"{'field':16} {'0':>6} {'1':>6} {'2+':>6}")
    for r in rows:
        print(f"{r[0]:16} {r[1]:6} {r[2]:6} {r[3]:6}")
    print(c.execute("select event_kind, count(*), sum((n_sources>1)::int) multi from ev group by 1").df())
    print(c.execute("select scope, dj_evidence, count(*) from ev group by all order by 3 desc").df())
    print(c.execute("select exclusion_signals, count(*) n from ev group by 1 order by n desc limit 12").df())
    print(c.execute("select date_conflict, time_conflict, count(*) from ev group by all").df())
    print(c.execute("select review_flag, count(*) from ev group by 1").df())
    return rows


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    main()
