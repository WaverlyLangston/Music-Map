# Map design (drafts)

Design exploration for the map, kept apart from the data pipelines. When a design is final it becomes a
visualization stage that reads the linking stage's final dataset (`data/linking/event_points.parquet`, DuckDB view
`map_points`, plus `data/core/`), and this folder is replaced by that stage's docs.

- **Direction so far:** the "Tuned In" concept refined into the calmer **Dusk** variant — tilted view, walking routes on
  real streets to the nearest shows, glossy subway tubes in muted line colours, soft TV-static over everything else;
  north up; one label per venue per night: venue, then a line per show still to start (time + up to two musicians),
  then walk minutes and/or train line once (decided 2026-12-10; see docs/app/spec.md "Map cards").
- **Brief:** the Project doc `claude/tuned-in-dusk-map-prompt.md` (the only copy; start a design chat from it).
- **Test data:** `data/design/astor_*.json` — OpenStreetMap streets, subway routes, stations and entrances around
  Astor Place, fetched by the `design` workflow (first line of `triggers/design.txt` = `<name> <south>,<west>,<north>,<east>`).
- **Not design work:** the linking stage's plain check map (`data/linking/checkmap/`) is a QA tool for map points.
