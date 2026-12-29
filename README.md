# Music Map — NYC live-music venues, events and performers

**New session? Read [docs/START-HERE.md](docs/START-HERE.md) and [docs/QUEUE.md](docs/QUEUE.md) first.**

Data pipelines behind a map of live music happening near you in New York City. Three pipelines gather and clean
their own data; a linking stage brings the high-confidence results together into the dataset the map will show. The
map design is drafted separately and will become a visualization stage after linking.

```
1 VENUES      collect ─> dedupe (+ curated corrections) ─> display ─────────────┐
2 EVENTS      collect ─> dedupe (+ event-site venue id ledger) ─> display ──────┼─> 4 LINKING ─> map points
3 PERFORMERS  identify ─> consolidate (name–link ledger) ─> display ────────────┘    + core datasets
                                                                                    + master source list
5 VISUALIZATION   map design drafts (docs/design/) — becomes a stage after linking once a design is final
6 APP             phone-first web app on GitHub Pages (app/, docs/app/) — reads the linking outputs
```

Every stage keeps one row per sighting first, then one row per real thing (venue, event, performer) with every value
and its provenance, then the best value per field, shown only when confident. Accuracy comes before coverage: a
blank is better than a wrong value. Quality figures so far are Claude's self-estimates unless a person checked them.

## Datasets

| Dataset | File | December 2026 |
|---|---|---|
| **Core venues** — open music venues with confident name, address and pin; their rooms/aliases and proven event-site ids | `data/core/venues.parquet` | 5,310 |
| **Core events** — displayable performances, with their venue when the link is confident | `data/core/events.parquet` | 1,334 (1,161 mapped) |
| **Core performers** — confirmed and highly-certain performers shown on cards, with ledger confidence | `data/core/performers.parquet` | 100 |
| **Rooms and aliases** — confirmed alternative names of core venues | `data/core/venue_aliases.parquet` (ledger: `data/linking/ledger/`) | 0 confirmed yet (7 candidates) |
| **Map points** — the final dataset: event × venue × performers, high confidence only | `data/linking/event_points.parquet` (+ `.geojson`) | 1,161 on 148 venues |
| **Master source list** — every source, fields pulled, processes used in, performance per process | `docs/sources.md`, `data/sources/master_sources.parquet` | 59 in use, 80 tried |
| **Your curated facts** — what you have checked; outranks every automatic value | `data/curated/*.csv` ([how](data/curated/README.md)) | 17 venue corrections |

Each stage's full outputs (every venue, event and performer with all values and provenance) are in
`data/<stage>/`; the core datasets are the high-confidence subset with stable ids (`v_…`, `event_id`, `pf_…`).
Full event descriptions, bios and contacts live only in the private repo `WaverlyLangston/Music-Map-private`.

## How to run

**Where things run.** Fetching runs in GitHub Actions (the Claude workspace can't reach most websites). A workflow
starts only on instruction (a `trigger <workflow>@<branch>: …` commit; [docs/processes.md](docs/processes.md)); `scripts/run_<workflow>.sh "<jobs>" --wait`
does that and waits, and the job commits its results to `main` (`git pull` after). Everything else runs locally
(`pip install -r requirements.txt geopandas`; `pytest tests/` checks the install). Reviews and audits that need
judgement are done by Claude in a chat, then saved as label files that rebuilds reuse.

**Order.** Venues rarely (they change slowly) → events for the month → performers → linking. Each stage only reads
earlier stages, so a later stage can be rerun alone (e.g. linking after you add curated facts).

| Process | When | Run yourself | Or tell Claude (new chat in this Project) |
|---|---|---|---|
| **1 Venues** | Rarely (one-time build done) | Actions: `scripts/run_collect.sh "<jobs>"` (job lines in [docs/venues/1-collect/playbook.md](docs/venues/1-collect/playbook.md)); local: `bash scripts/dedupe_all.sh 4`, then site check (`triggers/display.txt`) and `python -m musicmap.display build` | "Read docs/venues/README.md and lessons-learned.md in WaverlyLangston/Music-Map and rerun the venue pipeline (stages 1–3) applying the lessons." |
| **2 Events** | Each month (weekly/daily runs planned) | Actions: `scripts/run_events.sh "<collectors>" --wait`, then `"geocode+summary"`; local: `bash scripts/eventdedupe_all.sh 4`; Actions link check `scripts/run_eventdisplay.sh "linkcheck@0/12 … descscore" --wait`; local: `bash scripts/eventdisplay_all.sh` | "Read docs/events/README.md and lessons-learned.md, then run the event pipeline for <month>: collect, dedupe (review borderline pairs, audit), display (link check, review, audit)." The dates come from `config/window.json`. |
| **3 Performers** | After each event run | Actions: `scripts/run_performers.sh "fetch+bioscore mb" --wait`; local: `python -m musicmap.performers.gate`, review, `…performers.build`, `…performers.ledger`, `…performerdisplay.build` | "Read docs/performers/README.md and run the performer pipeline on <month>'s displayable events; review every proposal; update the ledger and display values." |
| **2b Venue sites** | Each month, before event dedupe | Actions: `scripts/run_venuesites.sh "collect,all" --wait`; local: `python -m musicmap.venuesite emit`, then event dedupe/display and linking ([docs/venuesites/](docs/venuesites/README.md)) | "Read docs/venuesites/README.md and lessons-learned.md, then run the venue-site collectors for <month>, recheck acceptance for changed sites, emit, and rebuild events and linking." |
| **4 Linking** | After events + performers, and after you add curated facts | `bash scripts/run_linking.sh` (~4 min; also rebuilds `data/core/` and the master source list) | "Read docs/linking/README.md and link <month>'s events to venues; audit a fresh sample; list closed-venue and unmatched reviews." |
| **5 Map design** | Until a design is final | — | "Read the Project doc claude/tuned-in-dusk-map-prompt.md and continue the Dusk map design." ([docs/design/](docs/design/README.md)) |
| **6 App (website)** | After each linking run (data refresh is automatic) and when changing the app | `cd app && npm ci && npm run dev`; deploy = push to `main` (`pages` workflow); map assets: `triggers/app-assets.txt` ([docs/app/](docs/app/README.md)) | "Read claude/music-map-playbook.md and docs/app/README.md, then continue the app build from docs/app/open-decisions.md." |

**Adding what you know.** Edit a file in `data/curated/` ([format and examples](data/curated/README.md)), then:
`python -m musicmap.curated check` (validates ids), and rerun from the stage it affects — venues:
`python -m musicmap.venuefix apply`; events: `bash scripts/eventdisplay_all.sh`; performers, rooms/aliases and
event-site venue ids: no rebuild needed before linking. Then `bash scripts/run_linking.sh`. Labels from the vetting
sheets go in the same way (or ask Claude to read a sheet and write the rows).

**New sources** are added as a collector in the stage's code (`musicmap/collect/` for venues, `musicmap/events/collectors.py`
for events); the master source list picks them up after the next collection summary or `python -m musicmap.sources`.

## Layout

| Path | What |
|---|---|
| `musicmap/` | Code, one package per stage: venues `collect`, `dedupe`, `display`, `venuefix` · events `events`, `eventdedupe`, `eventdisplay`, `eventscope.py` (music rules M1–M10) · performers `performers`, `performerdisplay` · `linking` · `curated.py`, `core.py`, `sources.py` · shared `fetch.py`, `config.py`, `parsers.py` |
| `data/` | One folder per stage (same names), plus `curated/` (your input), `core/` (high-confidence output), `sources/`, `design/` (map design data). DuckDB files are rebuilt and gitignored |
| `docs/` | `rules.md` (the rules register) · one folder per pipeline — `venues/`, `events/`, `performers/`, `linking/`, `design/` — each with a README (run order, rules, results), `lessons-learned.md`, `open-decisions.md`, `prompts/` (build prompts, verbatim) and one folder per stage (`1-collect/` … with `playbook.md`, `methods.md`, `audit.md`, `log.md`). `docs/sources.md` is the master source list |
| `.github/workflows/`, `triggers/`, `scripts/` | Fetching jobs (`collect`, `display`, `events`, `eventdisplay`, `performers`, `design`), their trigger lines, and run helpers |
| `tests/` | Smoke tests for all pipelines |

## Rules in brief
Every definition, filter, priority order and threshold, with its id and code location: **[docs/rules.md](docs/rules.md)**.

Free sources only; honest User-Agent; ≥2 s between requests to a host; blocks are logged, never evaded; no
social-media scraping; facts plus ≤200-character excerpts only; no private individuals' names or contacts. The venue
stages also obey robots.txt and use no API keys; the event stages record robots.txt and may use free API keys (repo
secrets). Details in each pipeline's README.
