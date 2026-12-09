"""Stage 4 report: what venue-site data changed downstream (run before and after emit + rebuild).

  python -m musicmap.venuesite.report snapshot <name>     -> data/venuesites/baseline/<name>.json (per-venue metrics)
  python -m musicmap.venuesite.report compare <before> <after>  -> docs/venuesites/integration-report.md

Per accepted venue: performances on the map, displayable events, and the share of map performances that show each
field (priority order: date/time, price, performers, ticket, name, description), plus totals, the venue-site
conflicts recorded by the display (start time overridden, price differs) with examples.
"""
from __future__ import annotations

import json
import sys

import pandas as pd
import yaml

from .settings import CONFIG, DATA, ROOT

FIELDS = [("start", "date/time"), ("price", "price"), ("performers", "performers"), ("ticket_url", "ticket link"),
          ("name", "event name"), ("description", "event description")]


def venues() -> dict[str, str]:
    out = {}
    for f in sorted(CONFIG.glob("v_*.yaml")):
        c = yaml.safe_load(f.read_text())
        rooms = c.get("rooms") or {}
        for vid in set([c["venue_id"]] + list(rooms.values())):
            out[vid] = c.get("name") if vid == c["venue_id"] else next(k for k, v in rooms.items() if v == vid)
    return out


def snapshot(name: str) -> dict:
    P = pd.read_parquet(ROOT / "data/linking/event_points.parquet", columns=["event_id", "venue_id"])
    F = pd.read_parquet(ROOT / "data/eventdisplay/display_fields.parquet",
                        columns=["event_id", "field", "show", "sources", "reason"])
    desc = set(pd.read_parquet(ROOT / "data/eventdisplay/description_choice.parquet").event_id)
    shown = F[F.show].groupby("event_id").field.agg(set).to_dict()
    vs_ev = set(F.event_id[F.sources.astype(str).str.contains("venue_site", na=False)])
    out = {"total_points": int(len(P)), "total_point_venues": int(P.venue_id.nunique()), "venues": {}}
    for vid, nm in venues().items():
        ev = P.event_id[P.venue_id == vid].tolist()
        m = {"name": nm, "points": len(ev), "with_venue_site": sum(e in vs_ev for e in ev)}
        for f, label in FIELDS:
            if f == "description":
                k = sum(e in desc for e in ev)
            else:
                k = sum(f in shown.get(e, set()) for e in ev)
            m[label] = round(k / len(ev), 3) if ev else None
        out["venues"][vid] = m
    conf = F[F.reason.astype(str).str.contains("venue site overrides|venue site differs", na=False)]
    out["conflicts"] = {"n": int(len(conf)), "by_field": conf.field.value_counts().to_dict(),
                        "examples": conf.head(12)[["event_id", "field", "reason"]].to_dict("records")}
    (DATA / "baseline").mkdir(parents=True, exist_ok=True)
    (DATA / "baseline" / f"{name}.json").write_text(json.dumps(out, indent=1, default=str))
    print(f"snapshot {name}: {out['total_points']} points, {len(out['venues'])} venues, {out['conflicts']['n']} conflicts")
    return out


def compare(a: str, b: str) -> str:
    A = json.loads((DATA / "baseline" / f"{a}.json").read_text())
    B = json.loads((DATA / "baseline" / f"{b}.json").read_text())
    acc = set()
    if (DATA / "acceptance.csv").exists():
        X = pd.read_csv(DATA / "acceptance.csv", dtype=str)
        acc = set(X.venue_id[X.verdict == "accepted"])
    lines = [f"# Venue sites — integration report ({b} vs {a})", "",
             f"Map performances: {A['total_points']} → {B['total_points']} "
             f"({B['total_points'] - A['total_points']:+d}); venues with points {A['total_point_venues']} → "
             f"{B['total_point_venues']}.", "",
             "| Venue | accepted | points | with venue site | " + " | ".join(l for _, l in FIELDS) + " |",
             "|---|---|---|---|" + "---|" * len(FIELDS)]
    for vid, mb in sorted(B["venues"].items(), key=lambda kv: -kv[1]["points"]):
        ma = A["venues"].get(vid, {})
        def cell(k):
            x, y = ma.get(k), mb.get(k)
            if x is None and y is None:
                return "–"
            return f"{(x or 0):.0%} → {(y or 0):.0%}"
        lines.append(f"| {mb['name']} | {'yes' if vid in acc else 'no'} | {ma.get('points', 0)} → {mb['points']} | "
                     f"{mb['with_venue_site']} | " + " | ".join(cell(l) for _, l in FIELDS) + " |")
    c = B["conflicts"]
    lines += ["", f"## Conflicts recorded by the display ({c['n']})", "",
              "Venue-site value shown; the other sources' values are in the reason.", ""]
    lines += [f"- `{e['event_id']}` {e['field']}: {e['reason']}" for e in c["examples"]]
    md = "\n".join(lines) + "\n"
    (ROOT / "docs/venuesites/integration-report.md").write_text(md)
    print(md[:3000])
    return md


if __name__ == "__main__":
    if sys.argv[1] == "snapshot":
        snapshot(sys.argv[2])
    else:
        compare(sys.argv[2], sys.argv[3])
