# App data contract

What the build scripts produce and the app reads. The scripts and the app are built separately, so keep this file
in sync with both. Paths are relative to the app's `data/` folder at runtime (`<base>/data/…`).

## Where files live
- `scripts/export_app_data.py` writes `app/public/data/app/` (events, venues, performers, search). It is small (<1 MB)
  and committed to `main`, and rebuilt at the end of `scripts/run_linking.sh`.
- The heavy map assets (`tiles/`, `graph/`, `transit/`) are built by the `app-assets` workflow and force-pushed to the
  orphan branch **`app-assets`** (one commit, no history growth). The `pages` workflow checks that branch out into
  `app/public/data/` before `vite build`. For local dev: `bash scripts/fetch_app_assets.sh`.

## `app/events.json`
```json
{ "generated_at": "2026-12-07T05:00:00Z", "tz": "America/New_York",
  "range": { "from": "2026-12-01", "to": "2026-12-31" },
  "events": [ {
    "id": "e_…", "v": "v_…",
    "name": "Event title or null when it is just the performer names",
    "performers": ["Headliner", "Second", "…"],      // listing order (no headliner field in the data)
    "pids": ["pf_…" | null, …],                       // same length as performers; trusted performer id or null
    "date": "2026-12-12",                             // the listing date
    "start": "20:00" | null, "doors": "19:00" | null, // 24 h local time; "00:30" with date = next calendar day is allowed
    "startAt": "2026-12-12T20:00" | null,             // local wall-clock start (start, else doors) on the right calendar day
    "price": "Free" | "$15" | null, "ticket": "url" | null, "info": "url" | null,
    "soldOut": true | false
  } ] }
```
Future-only (`date >= export day − 1`), public fields only. Cancelled and postponed events are dropped.

## `app/venues.json`
`[{ "id": "v_…", "name": "…", "address": "…", "borough": "…", "lat": 40.7, "lon": -73.9, "website": "url" | null,
"aliases": [] }]` — only venues with at least one exported event.

## `app/performers.json`
`{ "pf_…": { "name": "…", "links": { "website": "…", "bandcamp": "…", "spotify": "…", "youtube": "…", … } } }`

## `app/search.json`
`[{ "id": "e_…", "t": "normalised venue + event name + performers text" }]` (lower-case, accents folded).

## `tiles/nyc.pmtiles` (vector, MVT)
Layers: `water` (polygons), `park` (polygons), `street` (`name`, `sign` = NYC-sign abbreviation, `class`),
`subway` (route lines: `ref`, `colour`), `station` (points: `name`, `lines`). Bounds: the five boroughs + margin.
Target ≤ 50 MB.

## `graph/walk.bin` + `graph/walk.json`
Pedestrian graph (trunk/motorway dropped), degree-2 nodes contracted. `walk.json` has the binary layout, offsets,
street-name table and bbox. Read by `app/src/routing/graph.ts`; A* in `app/src/routing/worker.ts` at 80 m/min.
Worker API: `route({from:[lon,lat], to:[lon,lat]}) → { meters, minutes, coords: [[lon,lat]…],
streets: [{ name, sign, meters, coords }] }`; `routeMany(from, targets[])` for the nearest-events pass.

## `transit/subway.json`
```json
{ "lines": { "6": { "colour": "#00933C", "muted": "#5FA67A" }, … },
  "stations": [ { "id": "s_…", "name": "Astor Pl", "lat": …, "lon": …, "lines": ["6"],
                  "entrances": [[lon,lat], …] } ],
  "routes": [ { "ref": "6", "stops": ["s_…", …], "coords": [[lon,lat]…], "stopIdx": [0, 14, …] } ] }
```
Train rule (`app/src/routing/train.ts`): walk to station (entrance if known) + 3 min wait + 1.8 min per stop + walk
out; offered only when not slower than the walk; one line, no transfers.
