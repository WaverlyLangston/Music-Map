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

## Pilot status (2026-12-01)

**Live:** https://waverlylangston.github.io/Music-Map/ — verified on a 390×844 phone viewport after every deploy
(`check-live` workflow; screenshots in `docs/screens/`). From 85 Avenue A: 16 venues, 21 shows in the next 24 h.

| | |
|---|---|
| Venues (pilot ZCTAs) | **115** · BIN 114 · website 104 · phone 98 (verified rule) · multi-room 4 |
| Lead sources working | Songkick, Dice, DoNYC (listings + targeted venue pages), Oh My Rockness (targeted) |
| Blocked / need keys | Eventbrite 405, Resident Advisor 403, Bandsintown 403, Ticketmaster (robots → Discovery API key) |
| Matching | rules ∧ Splink agree on 544 pairs; Splink-only links now need name evidence (E2); 573 borderline → vetting / LLM queue |
| Events (next 21 days) | **345** at 29 venues · 83 confirmed by ≥2 sources · starts 98% · ticket link 60% · cover 28% · doors 9% · age 11% |
| Artists | 486 · MusicBrainz-linked 26% |
| Walking | r5py, 4.8 km/h, H3 res 9 (464 cells); 5/5 sanity routes in range; detour p50 1.24 |
| Labeled accuracy | pending — vetting round 1 (150 rows) in the shared sheet |

Full numbers: `docs/metrics.md` · rule-based quality checks: `docs/quality.md` (15 checks, previous-run column) ·
venue health: `docs/health.md` · decisions: `EXPERIMENTS.md` (E7 = data-quality pass) ·
sources by step: https://claude.ai/artifact/DKdV1W9EPgTrk65zThAhdK

### Known gaps
- **Event coverage:** 87 of 116 venues have no upcoming events in the data. Most are bars/lounges whose sites publish
  no machine-readable calendar (or block bots: Webster Hall, Joe's Pub); their nights are mostly on Instagram (out of scope).
- **Cover / doors / age** are sparse because listing sites rarely carry them; venue sites are the main source.
- Ticketmaster-ticketed rooms (Irving Plaza, Webster Hall, Bowery Ballroom detail) need the Discovery API key.
- No Place-of-Assembly dataset is published on NYC Open Data; DOHMH inspections are used instead.
- Hot House Jazz is JS-rendered; jazz comes via venue sites / Songkick / DoNYC only.
- Labeled precision/recall not yet measured (awaiting round-1 labels).

### Next steps for scaling
1. **Add the Ticketmaster Discovery key** (free) — biggest single gain for large rooms; hook is ready (`TICKETMASTER_API_KEY` secret).
2. **Label round 1**, then tune thresholds on `tune` rows; report on `holdout`.
3. **LLM key** once borderline volume justifies it: 573 queued pairs ≈ a few dollars per full pass (`ANTHROPIC_API_KEY` secret).
4. **Scale geography by ZCTA batches**, not citywide crawls: the targeted-directory pattern (reference places → DoNYC/OMR/Dice venue pages) generalizes; Overture+SLA give the candidate list for any ZCTA.
5. **Move to Postgres/PostGIS** when >1 borough: `schema.sql` ports as-is (+ geometry columns); keep parquet as the interchange format.
6. **Walking matrix** per borough with r5py; at citywide scale switch to H3 res 9 → venue isochrones (per-venue 30-min reach) to keep files small.
