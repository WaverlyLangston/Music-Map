# App data contract

What the build scripts produce and the app reads. The event data is one file that specifies everything the app shows. The scripts and the app are built separately, so keep this file
in sync with both. Paths are relative to the app's `data/` folder at runtime (`<base>/data/…`). How to rebuild,
sizes and decisions: [data-pipeline.md](data-pipeline.md).

## Where files live
- `scripts/export_app_data.py` writes **one file**, `app/public/data/app/app.json` (~0.8 MB, served gzipped). It is
  committed to `main` and rebuilt at the end of `scripts/run_linking.sh`. It is the end of the data pipeline: it says
  exactly what the app shows (rules A1–A9 in [docs/rules.md](../rules.md)).
- The heavy map assets (`tiles/`, `graph/`, `transit/`) are built by the `app-assets` workflow and force-pushed to the
  orphan branch **`app-assets`** (one commit, no history growth; also `MANIFEST.json` + `README.md` at its root). The
  `pages` workflow checks that branch out into `app/public/data/` before `vite build`. For local dev:
  `bash scripts/fetch_app_assets.sh` (copies `tiles/ graph/ transit/` + `assets-manifest.json`; all gitignored).

All JSON is compact (no whitespace), UTF-8, no NaN.

## `app/app.json`

`quiet` (2026-12-23): same shape as `venues`; known music venues without a listed event (rule A11), for map search only.
```json
{ "generated_at": "2026-12-07T05:00:00Z", "tz": "America/New_York",
  "range": { "from": "2026-12-01", "to": "2026-12-31" },
  "venues": [ { "id": "v_…", "name": "…", "address": "…", "borough": "…", "lat": 40.7, "lon": -73.9,
                "website": "url" | null, "aliases": [] } ],
  "performers": { "pf_…": { "name": "…", "links": { "website": "…", "bandcamp": "…", "spotify": "…" } } },
  "events": [ {
    "id": "e_…", "v": "v_…",
    "date": "2026-12-12",                      // the listing date = the night of the show
    "startAt": "2026-12-12T20:00" | null,      // local start on the real calendar day (for "tonight" and sorting)
    "performers": ["Headliner", "…"],          // listing order (performer filter, "performers seen")
    "pids": ["pf_…" | null, …],                // same length as performers; trusted performer id or null
    "soldOut": false,
    "show": {                                  // exactly what the app shows; null = show nothing
      "name": "Event name" | null,             // A1: null when the name only repeats the performers
      "performers": "A, B, C + 2 more" | null, // A2-A3; null for a genre-titled event (ES11)
      "card": "A, B" | null,                   // map card's acts line
      "cardTime": "8:00 PM" | "time not listed",
      "day": "Sat Dec 12",
      "time": "8:00 PM" | "7:00, 8:45 & 10:15 PM" | "time not listed",   // A4
      "when": "Sat Dec 12 · 8:00 PM",
      "price": "$15" | "$45–55" | "Free" | "price not listed",          // A6
      "link": { "href": "url", "label": "tickets" | "event page" } | null, // A7
      "label": "<name or performers> at <venue>", // accessible name for buttons
      "search": "folded venue + aliases + event name + performers"        // A9
    }
  } ] }
```
- **Planned (decided 2026-12-10, not built):** the map card becomes one card per venue per night (rule A10). Each
  event's `show` gains `cardLines`: `[{ "at": "2026-12-12T21:00", "time": "9:00 PM", "acts": "JD Walter, Jim Ridl" },
  { "at": "2026-12-12T22:30", "time": "10:30 PM", "acts": "2nd set", "later": true }]` — one entry per set, ready to
  show. The app groups a venue's events for the night, drops entries whose `at` has passed, shows the first three
  and "+ N more tonight". `card` / `cardTime` stay until the app has switched.
- **Which events.** By default every event from the **1st of the current month** (America/New_York) on, so `?now=`
  testing across the month works; `--from YYYY-MM-DD` sets another start, `--all` exports everything. The app filters
  to "tonight/upcoming" itself. Cancelled and postponed events are dropped; sold-out ones are kept (A8).
- **Times.** `startAt` is the start (else doors) on the real calendar day: a start before 06:00 is on `date + 1`.
- **Venues** are only those with at least one exported event; `aliases` are confirmed rows of
  `data/core/venue_aliases.parquet`. **Performers** are only those referenced by an exported event's `pids`.
- A saved (starred) event that has left the dataset is shown from its saved snapshot; only then does the app build
  the display strings itself (`app/src/logic/events.ts` `showOfSnapshot`).
- Replaced on 2026-12-07: `events.json`, `venues.json`, `performers.json`, `search.json`.

## Split files: `app/core.json`, `app/days/<date>.json`, `app/weeks/<Monday>.json` (2026-12-27)

The same data as `app.json`, split so the map can draw before far-off days arrive (written by `write_split` in
`scripts/export_app_data.py`; `app.json` stays the one full file for archives, checks and tools).

- `core.json`: every key of `app.json` except `events`, plus `days` (listing date → event count) and `weeks` (the
  Mondays of the week files).
- `days/<YYYY-MM-DD>.json`: that listing date's events (an array, same shape as `app.json` events).
- `weeks/<Monday>.json`: that Monday–Sunday's events.

The app (`src/data/load.ts`) fetches `core.json` and the day files from the night before today through
`NEAR_DAYS - 1` days ahead (3 days), hands those to the map, then loads the other dates — whole weeks where it can,
day files for the rest — once the map's first view is drawn, or at once when Search or Profile is open, or after
2.5 s at the latest. `?near=N` changes the near window; `?near=all` loads `app.json` in one go (and is the fallback
when `core.json` is missing). Measured 2026-12-27 on a 4G + 4× CPU phone profile, local production build, 3 runs
each: first map paint 3.50 s → 2.95 s; map has data 2.0 s → 1.06 s; a search for a show seven weeks out, typed as
soon as the map has data, shows it at ~3.0 s from opening (3.9 s before). Two near days measured the same as three
within noise; seven gained little.

## `tiles/nyc.pmtiles` (vector, MVT, PMTiles v3)
Zooms 10–15 (overzoom beyond 15), bounds = the five boroughs bbox (-74.27, 40.48, -73.68, 40.93). Layers:

| layer | geometry | attributes | from zoom |
|---|---|---|---|
| `water` | polygons | — | 10 (sea/harbour/tidal rivers from OSM coastline water polygons + inland water) |
| `park` | polygons | `kind` (park, garden, playground, cemetery, wood, grass, golf_course, …) | 10 (small kinds 12) |
| `street` | lines | `class`, `name`?, `sign`? | motorway/trunk/primary 10, secondary 11, tertiary 12, minor 13, service/path 14 |
| `subway` | lines (one per route pattern) | `ref`, `colour` (OSM `colour`, else official MTA, `#RRGGBB`) | 10 |
| `station` | points | `name` (MTA style, e.g. "Astor Pl"), `lines` (comma-separated refs, e.g. "4,5,6") | 11 |

`class` ∈ motorway, trunk, primary, secondary, tertiary, minor (residential/unclassified/living street), service,
path (footway/path/pedestrian/steps/cycleway/track). Sidewalks and crossings are not in the tiles. `sign` is the NYC
street-sign abbreviation of `name` ('East 4th Street' → 'E 4 St', 'Fourth Avenue' → '4 Av', 'Lafayette Street' →
'Lafayette St'; rules in `scripts/app_assets/nycsign.py`).

## `graph/walk.bin` + `graph/walk.json`
Pedestrian graph (motorways, trunks without foot access, tunnels/indoor ways, sidewalks and crossings dropped — street centre lines stand in
for their sidewalks), degree-2 nodes contracted where the street name does not change. Undirected.

`walk.json`: `{ version: 1, nodes, edges, geomPoints, quant: 1e-5, origin: [lon0, lat0], bbox: [W,S,E,N],
littleEndian: true, bytes, layout: { <block>: { offset, bytes, type } }, names: [null, [name, sign], …],
speed_m_per_min: 80 }`.
`walk.bin` blocks (little-endian, each starting on a 4-byte boundary):

| block | type | content |
|---|---|---|
| `nodes` | uint16 × 2N | x, y: `lon = lon0 + x·quant`, `lat = lat0 + y·quant` (~1 m) |
| `u`, `v` | uint32 × E | edge end nodes |
| `len` | float32 × E | edge length (m) measured on the full OSM geometry |
| `name` | uint16 × E | index into `names` (0 = unnamed) |
| `ngeom` | uint16 × E | number of intermediate shape points of the edge |
| `geom` | uint16 × 2G | intermediate points, edge by edge, from u towards v (same units as nodes) |

Read by `app/src/routing/graph.ts`; routing in a web worker (`app/src/routing/worker.ts`, client `client.ts`) at
80 m/min. Worker API (messages `{id, type, args}` → `{id, ok, result | error}`; `init {base}` first — the client does it):
- `route({from:[lon,lat], to:[lon,lat], train?=true}) → { meters, minutes, coords: [[lon,lat]…],
  streets: [{ name, sign, meters, coords }], train: TrainOption | null } | null` — `coords` start/end at the given
  points (the off-street legs are included in `meters`); consecutive pieces of one street are merged in `streets`
  and unnamed pieces under 25 m fold into a neighbour (`name`/`sign` null for longer unnamed paths).
- `routeMany(from, targets[], {maxMeters?=4000, geometry?=true}) → (Route | null)[]` for the nearest-events pass
  (one bounded Dijkstra; `train` is not computed; `coords`/`streets` empty when `geometry: false`).

## `transit/subway.json`
```json
{ "lines": { "6": { "colour": "#00933C", "muted": "#5FA67A" }, … },
  "stations": [ { "id": "s_…", "name": "Astor Pl", "lat": …, "lon": …, "lines": ["6"],
                  "entrances": [[lon,lat], …] } ],
  "routes": [ { "ref": "6", "stops": ["s_…", …], "coords": [[lon,lat]…], "stopIdx": [0, 14, …] } ] }
```
- `lines`: NYC Subway refs as OSM tags them (1–7, A–Z, `S` for all three shuttles, `SIR` for the Staten Island
  Railway); PATH is not included. `colour` = official MTA
  colour; `muted` = that colour mixed 50 % toward warm grey `#BEB9B8` (gives the design's 6-train sage `#5FA67A`).
- `stations`: stop names merged by name + proximity (≤ 400 m); `name` in MTA style; `entrances` =
  `railway=subway_entrance` nodes within 250 m (may be empty → use the station point).
- `routes`: one per line pattern/branch, one representative direction; part-time variants (rush hours, late nights,
  `<6>`/`<F>` diamond expresses) are dropped when a full-time one exists. `coords` is the track shape (5 decimals);
  `stopIdx[i]` is the index in `coords` of `stops[i]` (exact stop point inserted into the shape).

Train rule (`app/src/routing/train.ts`): walk to station (best entrance, else the station point) + 3 min wait +
1.8 min per stop + 4 min per change of line (at most two changes, inside one station complex) + walk out; stations
within 1.5 km (8 nearest) of each end are considered. The worker always returns the fastest trip (`always`), marked
`slower` when it is slower than the walk; the page shows it only when not slower (composition and tapped venues).
`TrainOption = { ref, colour, muted, from: {id, name, entrance}, to: {id, name, entrance}, stops, walkInMinutes,
rideMinutes, walkOutMinutes, minutes, tube, legs: [{ ref, colour, muted, from, to, stops, tube }…], slower }` where
each leg's `tube` is its stop-to-stop slice of the route shape in travel direction (top-level `ref`/`tube` = first
leg).
