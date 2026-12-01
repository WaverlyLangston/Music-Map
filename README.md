# Music Map — NYC live-music pilot

Enter an address, see dots for venues within a **30-minute walk** that have a show in the **next 24 hours**.
Pilot area: Lower East Side / East Village (ZCTAs 10002, 10003, 10009). Mobile-first PWA, static data, no backend.

**Live app:** https://waverlylangston.github.io/Music-Map/ (after Pages is enabled — see Setup)

## How it works

```
event sources ──► venue leads ──► geocode (NYC GeoSearch → BIN/BBL) ──► match (rules + Splink) ──► venues
(Songkick, Dice,    │                                                    ▲
 Eventbrite, RA,    │          OSM · Overture · NYS SLA · DOHMH ─────────┘  (enrichment)
 DoNYC, OMR, jazz)  ▼
              listing events ─┐
venue websites (JSON-LD,      ├─► link to venue ─► dedupe ─► field-by-field resolve ─► events, artists
 Dice/EB/Squarespace/...) ────┤       (cancellation from any source wins; every raw record kept)
band websites (MusicBrainz) ──┘
H3 res-9 grid (pilot + 2.5 km) ──► r5py walking matrix ≤ 30 min ──► web/data/*.json ──► PWA on GitHub Pages
```

| Path | What |
|---|---|
| `musicmap/` | Python pipeline (`python -m musicmap <steps>`; see `musicmap/__main__.py`) |
| `musicmap/schema.sql` | Schema (DuckDB now; ports to Postgres/PostGIS) |
| `data/*.parquet` | Source of truth: `venues`, `rooms`, `venue_source_ids`, `events`, `event_source_records`, `artists`, `walk_times`… |
| `data/recurring_events.csv` | Hand-maintained weekly events (jams, residencies) |
| `web/` | The PWA (MapLibre GL JS, OpenFreeMap tiles, h3-js) |
| `docs/` | Metrics, health report, vetting notes |
| `EXPERIMENTS.md` | Every approach tried, metrics, decisions |

## Running

Network access lives in **GitHub Actions** (`.github/workflows/pipeline.yml`):
- Actions tab → *pipeline* → *Run workflow* → steps, e.g. `reference leads geocode match websites events health walk export`
- or edit the first line of `triggers/run.txt` and push.
- A daily schedule refreshes `events health export`.

Raw fetched pages are cached gzipped with fetch timestamps on the `raw-cache` branch, so parsers re-run without refetching.
Locally: `pip install -r requirements.txt && pytest tests/` (offline tests).

## Scraping rules
Identifies as `MusicMapPilotBot/0.1`, obeys robots.txt and crawl-delay, ≥2 s between requests per host, caches everything.
Stores facts only (names, dates, times, prices, URLs) plus ≤200-char excerpts that link back to the source. No images. No social-media scraping.

## Optional keys (repo Settings → Secrets → Actions)
- `TICKETMASTER_API_KEY` — Ticketmaster Discovery API (their public pages block bots).
- `ANTHROPIC_API_KEY` — LLM adjudication of borderline venue matches.

## Setup (one time)
Settings → Pages → Source: **GitHub Actions**.
