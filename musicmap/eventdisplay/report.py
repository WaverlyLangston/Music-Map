"""DuckDB views and the missing-data / fit report (docs/events/3-display/missing.md).

  python -m musicmap.eventdisplay.report
"""
from __future__ import annotations

import json

import duckdb
import pandas as pd

from musicmap.eventdisplay.build import FIELDS
from musicmap.eventdisplay.common import DOCS, OUT


def db():
    p = OUT / "eventdisplay.duckdb"
    if p.exists():
        p.unlink()
    c = duckdb.connect(str(p))
    for t in ("event_display", "display_fields", "map_fit", "description_choice", "link_checks"):
        c.execute(f"create table {t} as select * from '{OUT}/{t}.parquet'")
    c.execute("""create view event_map as
                 select event_id, name, performers, date, start, doors, venue_name, room, ticket_url, info_url, price,
                        age_policy, status, status_seen, fit_class, fit_confidence, parent_id, same_night_group,
                        series_id, event_kind
                 from event_display where displayable""")
    c.execute("""create view event_missing as
                 select event_id, event_kind, fit_class, fit_category, not_displayable_reasons, missing_fields,
                        date_unconfirmed, name, date, venue_name, performers
                 from event_display where not displayable""")
    c.execute("""create view event_fit_review as
                 select e.event_id, e.name, e.venue_name, e.date, m.fit_class, m.fit_confidence, m.fit_category,
                        m.fit_reasons, m.fit_signals
                 from event_display e join map_fit m using (event_id)
                 where m.fit_class in ('borderline', 'unlikely_fit')""")
    n = c.execute("select count(*) from event_map").fetchone()[0]
    c.close()
    print("event_map rows:", n)


def md_table(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    out = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for r in df.itertuples(index=False):
        out.append("| " + " | ".join("" if (isinstance(v, float) and pd.isna(v)) else str(v) for v in r) + " |")
    return "\n".join(out)


def missing():
    e = pd.read_parquet(OUT / "event_display.parquet")
    fd = pd.read_parquet(OUT / "display_fields.parquet")
    e["multi"] = (e.n_sources > 1).map({True: "multi-source", False: "single-source"})
    e["week"] = pd.to_datetime(e["date"], errors="coerce").dt.strftime("W%V")
    # dates of hidden-date events still give a week from the stored value
    dstore = fd[fd.field == "date"].set_index("event_id")["value"]
    e["week"] = e["week"].fillna(pd.to_datetime(e.event_id.map(dstore), errors="coerce").dt.strftime("W%V"))
    e["week"] = e["week"].fillna("no date")
    e["borough"] = e["borough"].fillna("unknown")
    lines = ["# Event display — missing data and map fit", "",
             f"Generated from `data/eventdisplay/event_display.parquet` ({len(e):,} events). "
             "Shown = displayed at or above the field threshold; hidden = a value is stored but below threshold; "
             "missing = no candidate value from any source.", ""]
    rows = []
    for f in FIELDS:
        x = fd[fd.field == f]
        shown = int(x["show"].sum())
        hidden = int(len(x) - shown)
        rows.append({"field": f, "shown": shown, "hidden (stored)": hidden, "missing": len(e) - len(x),
                     "shown %": f"{shown / len(e):.1%}"})
    lines += ["## Field coverage", "", md_table(pd.DataFrame(rows)), ""]
    req = ["date", "venue_name", "name", "performers"]
    e["req_missing"] = e["missing_fields"].map(lambda s: " + ".join(f for f in json.loads(s) if f in req) or "none")
    combo = e.groupby("req_missing").size().sort_values(ascending=False).rename("events").reset_index()
    lines += ["## Events by combination of missing display-rule fields (date, venue, name, performers)", "",
              md_table(combo.head(20)), ""]
    e["all_missing"] = e["missing_fields"].map(lambda s: " + ".join(json.loads(s)) or "none")
    combo2 = e.groupby("all_missing").size().sort_values(ascending=False).rename("events").reset_index().head(15)
    lines += ["## Most common combinations of all missing fields", "", md_table(combo2), ""]
    fit = e.groupby("fit_class").size().rename("events").reindex(
        ["fit", "likely_fit", "borderline", "unlikely_fit", "out"]).reset_index()
    cat = e[e.fit_class.isin(["out", "unlikely_fit"])].groupby("fit_category").size().sort_values(
        ascending=False).rename("events").reset_index()
    lines += ["## Map fit", "", md_table(fit), "", "Out / unlikely_fit by category:", "", md_table(cat), ""]

    def why(r):
        rs = json.loads(r)
        m = any(x.startswith("missing") for x in rs)
        f = any(x.startswith("fit") for x in rs)
        return "displayable" if not rs else ("missing fields + fit" if m and f else ("missing fields" if m else "fit"))
    e["why"] = e["not_displayable_reasons"].map(why)
    lines += ["## Displayable and why not", "", md_table(e.groupby("why").size().rename("events").reset_index()), ""]
    for dim, title in (("event_kind", "event kind"), ("multi", "source mix"), ("first_source", "first source"),
                       ("borough", "borough (dedupe stage; known to be unreliable outside NYC)"), ("week", "week")):
        t = pd.crosstab(e[dim], e["why"]).reset_index()
        t.insert(1, "events", t.iloc[:, 1:].sum(axis=1))
        lines += [f"### By {title}", "", md_table(t.sort_values("events", ascending=False)), ""]
        if dim in ("event_kind", "multi", "first_source"):
            t2 = pd.crosstab(e[dim], e["fit_class"]).reset_index()
            lines += [f"Fit class by {title}:", "", md_table(t2), ""]
    DOCS.mkdir(parents=True, exist_ok=True)
    (DOCS / "missing.md").write_text("\n".join(lines))
    print("missing.md written")


if __name__ == "__main__":
    db()
    missing()
