# App data pipeline

How the web app's data is built. File formats: [data-contract.md](data-contract.md). Judgement calls:
[decisions.md](decisions.md).

```
data/linking/event_points.parquet ─┐
data/core/performers.parquet ──────┼─ scripts/export_app_data.py ─> app/public/data/app/{events,venues,performers,search}.json   (main)
data/core/venue_aliases.parquet ───┘

Geofabrik new-york-latest.osm.pbf ─┐                     ┌─ tiles/nyc.pmtiles
osmdata water-polygons-split-4326 ─┴─ app-assets workflow ┼─ graph/walk.bin + walk.json       (orphan branch app-assets)
                                    (scripts/build_app_assets.sh) └─ transit/subway.json
```

## 1. Event data (`app/public/data/app/`, committed to `main`)

- **Rebuild:** `python scripts/export_app_data.py` (the last line of `scripts/run_linking.sh`, so every linking run
  refreshes it). Options: `--all` (every event), `--from YYYY-MM-DD`, `--out DIR`. Default: events from the 1st of the
  current month in New York, so `?now=` testing across the month works; the app filters past nights itself.
- **Tests:** `pytest tests/test_export_app_data.py` (time parsing, calendar day of after-midnight starts, name rule).
- **December 2026 build:** 1,159 events (1,161 map points − 1 cancelled − 1 postponed; 17 sold out kept) on 148
  venues, 97 performers with links, 916 event names nulled as "just the performers". Sizes: `events.json` 418 KB,
  `search.json` 123 KB, `venues.json` 29 KB, `performers.json` 15 KB (GitHub Pages serves JSON gzipped).
- **Dates and times.** Source `date` is the night of the show (the event pipeline files after-midnight starts under
  the evening before — `musicmap/eventdisplay/linkinfo.py:night_of`), so a start before 06:00 gets `startAt` on the
  next day. No current event starts after midnight; the only 'am' starts are two GatherNYC Sunday-morning concerts at
  11 am (Smalls 2026-12-27, JazzCultural 2026-12-20), which are on their listed day.

## 2. Map assets (`app-assets` branch, built in GitHub Actions)

- **Rebuild:** change the first line of `triggers/app-assets.txt` and push, or Actions → app-assets → Run workflow
  (`gh workflow run app-assets.yml`). ~6 min. The job downloads the Geofabrik New York extract (~450 MB) and the
  OSM coastline water polygons (~900 MB), runs `bash scripts/build_app_assets.sh <pbf> <water.zip> <out>`, and
  force-pushes `<out>` as a single commit to the orphan branch `app-assets` (no history growth). The `pages`
  workflow checks that branch out into `app/public/data/` before `vite build`.
- **Local copy for dev/tests:** `bash scripts/fetch_app_assets.sh` → `app/public/data/{tiles,graph,transit}/` +
  `assets-manifest.json` (gitignored). The Vitest test that routes on the real graph runs only when it is there.
- **Run anywhere else:** needs `osmium-tool`, `tippecanoe` (≥ 2.17 for PMTiles; Ubuntu 24.04 has 2.49), `gdal-bin`,
  `python3` + `pip install osmium`. Pass `-` instead of the water zip to skip the sea polygons.

### Steps (`scripts/build_app_assets.sh`)
1. `osmium extract -b -74.27,40.48,-73.68,40.93 -s smart` — the five boroughs (env `BBOX` overrides).
2. **Subway** — `osmium tags-filter` (route=subway relations + members, stations, entrances) →
   `scripts/build_subway.py` → `transit/subway.json` and the tiles' `subway` + `station` layers.
3. **Walk graph** — `osmium tags-filter w/highway` → `scripts/build_walk_graph.py` → `graph/walk.bin` + `walk.json`.
4. **Tiles** — `scripts/build_basemap.sh`: `scripts/build_basemap_layers.py` (pyosmium: water/park polygons, streets
  with `sign`), coastline water clipped with `ogr2ogr`, then `tippecanoe` z10–15 → `tiles/nyc.pmtiles`.
5. `scripts/app_assets/manifest.py` → `MANIFEST.json` (build time, OSM extract timestamp, sizes, counts);
   `scripts/app_assets/README.md` → branch README.

Street-sign abbreviations (`sign`) come from `scripts/app_assets/nycsign.py` (tests: `tests/test_nycsign.py`) and are
shared by the tiles and the walk graph's street-name table.

### Build of 2026-12-07 (OSM extract 2026-12-06T21:21Z)
| File | Size | Contents |
|---|---|---|
| `tiles/nyc.pmtiles` | 14.8 MB | z10–15; water, park, street (165k ways), subway, station; largest tile 320 KB (z11) |
| `graph/walk.bin` | 6.1 MB | 209,467 nodes, 302,406 edges, 115,758 shape points, 12,012 street names; 41,419 dead-end links; 3 components (Manhattan/Bronx/Brooklyn/Queens 180,909 nodes, Staten Island 26,267, Governors Island 2,291) |
| `graph/walk.json` | 388 KB | layout + street-name table (gzips well) |
| `transit/subway.json` | 173 KB | 24 lines (1–7, A–Z, S, SIR), 27 routes, 440 stations, 1,974 entrances (18 stations without) |

## Decisions and why
- **tippecanoe over tilemaker/planetiler:** an apt package on the runner, reads the GeoJSON our own Python writes (so
  the NYC sign abbreviations are plain Python, unit-tested), and writes PMTiles directly. Minimum zooms per class are
  set with `-j` feature filters: per-feature `"tippecanoe": {"minzoom"}` members made 2.49 drop almost all features.
- **Sea and tidal rivers** come from osmdata.openstreetmap.de's water polygons (the harbour, East River and Hudson
  are coastline in OSM, not water polygons).
- **Walk graph without sidewalks:** `footway=sidewalk|crossing` are dropped and street centre lines stand in for
  them, so routes read as street names and the graph stays ~5 MB. Path-like dead ends (park paths, bridge walkways —
  they end on the dropped sidewalks) are joined to the nearest edge within 30 m by an unnamed link, splitting that
  edge; road dead ends only join a bigger component. Components under 300 nodes are dropped; Staten Island is its
  own component (no walkable bridge), and the router keeps both ends of a route in one component. Tunnels, indoor
  and negative-level ways (station passages, Grand Central's concourses) are dropped: they are not street walking
  and they attracted snapping.
- **Router checks (real graph, Node):** decode ~200 ms; A* 15–60 ms per route; `routeMany` to all 148 venues ~30 ms.
  Astor Pl → Webster Hall 397 m / 5.0 min (4 Av, E 11 St; the brief guessed 6–9 min, the test accepts 4–9);
  Astor Pl → Brooklyn Steel 6.8 km over the Williamsburg Bridge (train offered: L 3 Av → Graham Av, 31 min).
  Unnamed pieces under 25 m fold into the neighbouring street in `streets`.
- **Quantisation:** node and shape coordinates are uint16 offsets of 1e-5° from the bbox corner (~1 m), lengths are
  measured on the full OSM geometry before Douglas–Peucker (1.5 m) shape simplification.
- **Subway routes:** one representative direction per line pattern; part-time variants dropped when a full-time one
  exists (so `<6>`/`<F>` count as 6/F, the rush-hour-only Z stays). Express and local patterns of one ref both stay
  when their station sets differ by more than 15 %.
- **Muted colours:** official MTA colour mixed 50 % toward `#BEB9B8`; this reproduces the design's sage `#5FA67A` for
  the 6 from `#00933C` exactly, and gives every line the same treatment (e.g. 1/2/3 `#D67773`, A/C/E `#5F79AF`,
  N/Q/R/W `#DDC361`, L `#B3B1B2`). The tiles' `subway.colour` keeps OSM's own `colour` tag (official as fallback).
