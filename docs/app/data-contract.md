# App data contract

What the build scripts produce and the app reads. The scripts and the app are built separately, so keep this file
in sync with both. Paths are relative to the app's `data/` folder at runtime (`<base>/data/…`). How to rebuild,
sizes and decisions: [data-pipeline.md](data-pipeline.md).

## Where files live
- `scripts/export_app_data.py` writes `app/public/data/app/` (events, venues, performers, search). It is small (<1 MB)
  and committed to `main`, and rebuilt at the end of `scripts/run_linking.sh`.
- The heavy map assets (`tiles/`, `graph/`, `transit/`) are built by the `app-assets` workflow and force-pushed to the
  orphan branch **`app-assets`** (one commit, no history growth; also `MANIFEST.json` + `README.md` at its root). The
  `pages` workflow checks that branch out into `app/public/data/` before `vite build`. For local dev:
  `bash scripts/fetch_app_assets.sh` (copies `tiles/ graph/ transit/` + `assets-manifest.json`; all gitignored).

All JSON is compact (no whitespace), UTF-8, no NaN.

## `app/events.json`
```json
{ "generated_at": "2026-12-07T05:00:00Z", "tz": "America/New_York",
  "range": { "from": "2026-12-01", "to": "2026-12-31" },
  "events": [ {
    "id": "e_…", "v": "v_…",
    "name": "Event title or null when it is just the performer names",
    "performers": ["Headliner", "Second", "…"],      // listing order (no headliner field in the data)
    "pids": ["pf_…" | null, …],                       // same length as performers; trusted performer id or null
    "date": "2026-12-12",                             // the listing date = the night of the show
    "start": "20:00" | null, "doors": "19:00" | null, // 24 h local time
    "startAt": "2026-12-12T20:00" | null,             // local wall-clock start (start, else doors) on the real calendar day
    "price": "Free" | "$15" | null, "ticket": "url" | null, "info": "url" | null,
    "soldOut": true | false
  } ] }
```
- **Which events.** By default every event from the **1st of the current month** (America/New_York) on, so `?now=`
  testing across the month works; `range.from` is that date and `range.to` the last exported date. `--from YYYY-MM-DD`
  sets another start, `--all` exports everything (`range.from` = earliest date). The app filters to "tonight/upcoming"
  itself. Cancelled and postponed events are dropped; sold-out ones are kept with `soldOut: true`. Sorted by date, id.
- **Times.** Source strings ('8 pm', '7:30 pm', '12 am', '12 pm') become `HH:MM`. `date` is the *night* of the show:
  the event pipeline files after-midnight starts (before 06:00) under the evening before, so a `start` (else `doors`)
  before `06:00` gets `startAt` on `date + 1` (e.g. date 2026-12-12, start "00:30" → startAt "2026-12-13T00:30").
  From 06:00 on, `startAt` is on `date` (the two 11 am GatherNYC Sunday concerts are on their listed day).
- **name** is null when, after folding (lower-case, accents, '&'/'+' → 'and', punctuation, a leading 'the'), the event
  name is made only of performer names and joiners ('with', 'and', 'featuring', 'feat', 'ft', 'w', 'x', 'plus', 'vs',
  'b2b', 'special guest(s)'): the names, a subset, or a concatenation of them.
- **pids**: a performer id is given only when the event's performer card names that performer and the id is in
  `data/core/performers.parquet` (confirmed / highly certain).
- URLs without a scheme get `https://`.

## `app/venues.json`
`[{ "id": "v_…", "name": "…", "address": "…", "borough": "…", "lat": 40.7, "lon": -73.9, "website": "url" | null,
"aliases": [] }]` — only venues with at least one exported event, sorted by id. `aliases` are confirmed rows of
`data/core/venue_aliases.parquet` (none yet).

## `app/performers.json`
`{ "pf_…": { "name": "…", "links": { "website": "…", "bandcamp": "…", "spotify": "…", "youtube": "…",
"apple_music": "…", "soundcloud": "…", "tidal": "…", "deezer": "…", "audiomack": "…" } } }` — only performers
referenced by an exported event's `pids`; only links that exist.

## `app/search.json`
`[{ "id": "e_…", "t": "normalised venue + event name + performers text" }]` (lower-case, accents folded, punctuation to
spaces, '&' → 'and'; venue aliases appended). The event name is included even when `name` is null in events.json.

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
1.8 min per stop + walk out; offered only when not slower than the walk; one line, no transfers; stations within
1.5 km (8 nearest) of each end are considered. `TrainOption = { ref, colour, muted, from: {id, name, entrance},
to: {id, name, entrance}, stops, walkInMinutes, rideMinutes, walkOutMinutes, minutes, tube: [[lon,lat]…] }` where
`tube` is the stop-to-stop slice of the route shape in travel direction.
