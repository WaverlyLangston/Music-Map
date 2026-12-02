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

## Citywide venue collection (Dec 2026)

A one-time, collection-only build of every place in NYC observed hosting live music (all five boroughs).
**Nothing is deduplicated, validated or filtered yet** — each row is one sighting of a place in one source,
tagged with `music_evidence`, `dj_evidence` and `exclusion_signals` so the later filter step can decide.

| Path | What |
|---|---|
| `musicmap/collect/` | Collectors (`gov.py` A, `opendata.py` B, `listings.py` C, `sites.py` D), schema/normalizers (`schema.py`), GeoSearch cache (`geo.py`), sources table + DuckDB (`summary.py`) |
| `data/collect/observations/<source>[__shard].parquet` | Append-only observations (one row per sighting; `run_id` per run) |
| `data/collect/sources.parquet`, `docs/collect/sources.md` | One row per source: method, robots, status, counts, field completeness, notes |
| `data/collect/geocache/` | GeoSearch results keyed by normalized address (BIN/BBL/lat/lon) |
| `data/collect/checkpoints/`, `stats/`, `logs/` | Resume state, per-run stats, log tails |
| `docs/collect/LOG.md` | Potential issues / went well / could be improved |

Run it: Actions → **collect** → *Run workflow* with space-separated jobs (steps in a job joined by `+`, shards as `name@i/n`),
or put that line first in `triggers/collect.txt` and push. Examples: `donyc ohmyrockness`, `venue_sites@0/16 … venue_sites@15/16`,
`geocode+geoapply+summary`. `python -m musicmap.collect list` shows all sources. Query locally:
`python -m musicmap.collect summary` rebuilds `data/collect/collect.duckdb` (tables `observations`, `sources`, `geocache`; Postgres-portable types).

Rules followed: robots.txt everywhere (APIs whose robots disallow bots were replaced by dumps/extracts or marked blocked),
≥2 s per host (3 s for venue websites), no Ticketmaster/SeatGeek data, no keys or paid sources, blocked sources logged not evaded,
no social-media scraping, facts + ≤200-char evidence only, no private individuals' names/contacts, raw pages only in the Actions cache.

## Venue deduplication (Dec 2026)

This step turns the 559k collection observations into **215,735 venues**, one per business or place. It keeps every observed value with its provenance and does no filtering: music and exclusion flags are carried through.

| Kind | Venues |
|---|---|
| Business | 138,539 |
| Event location | 62,124 |
| Outdoor / civic place | 7,900 |
| Organization only | 7,172 |

30,400 venues are music candidates.

| Path | What |
|---|---|
| `musicmap/dedupe/` | Stages: `prep` (roles, normalisation) → `keys` (profiled deterministic keys) → `splinkstage` (Splink 5 / DuckDB) → `pairs` (rules) → `calibrate` (classifier from Claude's 520 pair judgements) → `cluster` (constrained clustering, evidence attach) → `merge` → `db` |
| `data/dedupe/venues.parquet` | One row per venue: preferred values, kind, status, predecessor/successor, `music_candidate`, sources |
| `data/dedupe/venue_values.parquet` | Every distinct value per venue and field, with sources, observation ids and first/last seen |
| `data/dedupe/links.parquet` | Every observation → venue (member / evidence / unlinked_evidence), with method and reason |
| `data/dedupe/pair_decisions.parquet` | Every scored pair: features, decision, who decided (key/rule/splink/claude), reason, iteration |
| `data/dedupe/audit/` | Audit samples and judgements, calibration labels |
| `docs/dedupe/` | `METHODS.md` (method + one entry per iteration), `audit.md`, `LOG.md` |

Rebuild: `bash scripts/dedupe_all.sh 4`. Then `python -m musicmap.dedupe.db` builds `data/dedupe/dedupe.duckdb` (gitignored), which has the four tables plus the views `venue_best` and `venue_conflicts`. Its types are Postgres-portable.

The rules are: one business is one venue; rooms are attributes of it; different businesses in one building stay separate; and a successor business at the same premises gets its own venue, linked to its predecessor.

**Quality, self-estimated:** Claude built the pipeline and also judged the audit samples, so these numbers have not been checked by a person. At iteration 4, residual duplicates were about 5.6% [3.6–8.7] and false merges about 2.3% [1.0–5.2]. The targets were ≤5% and ≤2% on the upper bound, and neither was met within 4 iterations. See `docs/dedupe/audit.md`.

## Venue display info (Dec 2026)

Chooses the name, address, phone and website the map shows for each of the 30,400 music-candidate venues, with a
confidence, sources and a reason for every value; a value is shown only above a calibrated threshold (blank is better
than wrong). Code: `musicmap/display/`. Docs: `docs/display/METHODS.md`, `audit.md`, `LOG.md`.

- **Rebuild:** `python -m musicmap.display build` (~4.5 min; needs `data/dedupe/work/recs.parquet`, rebuilt by
  `python -m musicmap.dedupe.prep`). `python -m musicmap.display vetting` writes the vetting rows.
- **Website check:** workflow `display` (Actions tab, or the first line of `triggers/display.txt`, e.g.
  `sitecheck@0/8 … sitecheck@7/8`). Homepage only, robots on every hop, ≥2 s per host; results in
  `data/display/site_checks/`.
- **Outputs:** `data/display/display_fields.parquet` (venue × field), `venue_display.parquet` (one row per venue,
  blanks where hidden, flags `possibly_closed` / `address_withheld` / `needs_review`), `site_checks.parquet`;
  `data/display/display.duckdb` (gitignored) with the view `venue_map`.
- **Shown (all in-scope / business):** name 55.9% / 52.6%, address+pin 20.6% / 28.0%, phone 14.6% / 20.1%,
  website 16.4% / 22.6%.
- **Self-estimated precision (final audit, unclear = wrong):** name 93.2%, address 92.9%, phone 94.4%, website 91.2%;
  target 97% (Wilson LB 93%) not met. Decided errors: 4 of 385 shown values.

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
