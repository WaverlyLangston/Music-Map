# Event collection — methods (stage 4, December 2026 test run)

**Goal:** the largest raw set of NYC (five boroughs) live-music events dated 2026-12-01..31, one observation per event
per source, every value traceable to one fetch of one source page. No dedupe, no venue pairing (later stages).
**Prompt:** [`docs/playbook/events/prompts/01-collection-prompt.md`](../playbook/events/prompts/01-collection-prompt.md). Playbook: [`docs/playbook/events/`](../playbook/events/README.md).
**Sources:** [`sources.md`](sources.md). **Log:** [`LOG.md`](LOG.md).

## Pipeline
1. **Probe** (`python -m musicmap.events probe:<file>`, Actions): one fetch per candidate URL → `data/events/probes/<name>.json`
   with status, block verdict, robots verdict, JSON-LD event count and first-event shape, `__NEXT_DATA__` shape, feeds,
   event-link patterns, and an optional tag/class *skeleton* of the first cards (`STRUCT <href-regex>`), so parsers can
   be written without committing third-party pages.
2. **Collect** (`python -m musicmap.events <source>[@i/n]`, Actions): one collector per source in
   `musicmap/events/collectors.py`. Listing → detail page where the listing lacks performers, times, venue or description.
3. **Normalise** (`schema.build`, applied to every sighting):
   - date window 2026-12-01..31 (America/New_York); out-of-window sightings are dropped and counted per source;
   - NYC test: ZIP → borough, else city/borough words, else coordinates in the NYC box, else NJ/CT/LI words → outside;
     multi-city sources (Songkick, JamBase, Dice, Eventbrite, allevents, Humanitix…) also drop sightings with no
     location (`loc_required`); NYC-only sources keep them with `extras.location_basis = source_scope_only`;
   - music scope (`scope`): `drop` only when clearly out — exclusion signals (comedy, karaoke, trivia, dueling pianos)
     with no live-music words, or a generic DJ night with no live-music words; `borderline` (kept, tagged with
     `extras.scope_reason`) for theatre/drag signals, vinyl/composer DJs, and general calendars without music evidence;
     `keep` otherwise. Evidence in `music_evidence` (JSON list of {kind, match, excerpt ≤200}), `dj_evidence`
     (vinyl / composer / generic / none), `exclusion_signals`;
   - performers: cleaned (no "TBA", "special guests", "and more" — those go to `extras.non_performer_names`), source
     order kept in `billing_order`; roles from stated labels (`stated`), a headline flag (`headline_field`), one act
     (`single_performer`), else first = headliner, last = opener, middle = support (`inferred_from_order`).
     Titles are split into performers only for lineup-style titles and only on `w/`, `with`, `feat.`, `+`, `/`, `,`
     (never on `&`/`and`); such rows have `name_basis = title_split`;
   - withheld addresses ("DM for address", "ask a punk", "location TBA") → `address_withheld` + note; nothing guessed;
   - public excerpts (description, bios, evidence) are ≤200 characters with emails and phone numbers replaced by
     `[email]` / `[phone]`.
4. **Write**: public parquet tables (append-only, `run_id`) and the private store (full description and bio text,
   contacts) keyed by the same ids; **geocode** venue addresses with NYC GeoSearch (BIN/BBL) reusing the venue
   collection's cache; **summary** → `data/events/sources.parquet`, `docs/events/sources.md`, `data/events/events.duckdb`.

## Thin observations: free text and image fallback
An observation is **thin** when it lists no performers, or has neither a clock time nor a venue name. Two free tiers
fill it, in order (no paid service or API key):
1. **Line-up text** (`schema.lineup_from_text`, inside `build`): an explicit "Line-up:" / "Featuring:" / "Artists:"
   block in the source's lineup field or description → performers with `name_basis = lineup_field` or
   `description_lineup` (roles by order as usual).
2. **Flyer OCR** (`musicmap/events/images.py`): if the observation is still thin and the source gave an image URL, the
   image is downloaded into memory at the end of the collector run (same job, ≥2 s per image host, max 600 per source
   per run, already-seen URLs and image hashes skipped) and read with **Tesseract** (installed in the workflow; normal
   and inverted image, words with confidence ≥70 kept). Conservative rules turn lines into performer candidates (no
   dates, times, prices, URLs, venue name, boilerplate). Output:
   - `data/events/observations/image_extract/<source>.parquet`: event_obs_id, image_url, image_sha256, status, OCR
     length and confidence, ≤200-char redacted excerpt, performer candidates, times, price, age (JSON);
   - performer rows in `performers/<source>__img.parquet`, only for candidates that pass the gate:
     `name_basis = image_ocr_title_confirmed` (the name also appears in the event title) or `image_ocr` (line read with
     word confidence ≥85, not made only of ordinary English words, not a garbled copy of the title); `role = unknown`,
     `role_basis = image_ocr` (reading order, not billing). `image_ocr` rows are low-trust hints;
   - full OCR text in the private repo (`events/image_text/`). Images are never stored.
   Backfill existing data: `scripts/run_events.sh "images:<source>"`; re-apply a changed gate without re-reading images: `python -c "from musicmap.events import images; images.regate('<source>')"`. Turn off with `EVENTS_OCR=0`.
   Image-derived values are lower-trust evidence: later steps should weight them below structured fields.

## Tables
| Table | Key | One row per |
|---|---|---|
| `data/events/observations/events/<source>[__shard].parquet` | `event_obs_id` = sha1(source, source_event_id, run_id) | event per source per run |
| `data/events/observations/performers/<source>…` | `perf_obs_id` | performer per event observation |
| `data/events/observations/venues/<source>…` | `venue_obs_id` | the venue as this source lists it for this event |
| private `events/descriptions/*`, `bios/*`, `contacts/*` | same ids | full text / contact values (never in this repo) |
| `data/events/sources.parquet`, `docs/events/sources.md` | `source` | source attempted |

Column list: `musicmap/events/schema.py` (`EVENT_COLS`, `PERF_COLS`, `VENUE_COLS`). Postgres-portable types
(strings, float64, Int64, boolean; JSON as text).

## Rules applied (Waverly's decisions for this run)
- robots.txt read and recorded per host, not enforced; blocks (401/403/405/429, captcha, Cloudflare challenge, queue page,
  login wall) are logged and the source left alone — no proxies, rotation, impersonation or captcha solving. One
  honest User-Agent (`musicmap/config.py`), ≥2 s between requests to a host, never one host in parallel jobs.
- Free sources only; free API keys allowed but created by Waverly (secrets `TICKETMASTER_KEY`, `SEATGEEK_CLIENT_ID`,
  `EVENTBRITE_TOKEN`, …); collectors return `needs_key` until the secret exists.
- Not in this stage: venues' own sites, arts presenters' own sites, social media (URLs stored only), performer pages.

## Running
```bash
scripts/run_events.sh "keys+probe"                         # secrets present? + probes in musicmap/events/probe_urls.txt
scripts/run_events.sh "donyc ohmyrockness songkick resident_advisor dice eventbrite ..." --wait
scripts/run_events.sh "geocode+summary" --wait
scripts/events_status.sh                                   # job status (public API)
python -m musicmap.events summary                          # local: sources table + DuckDB
```
Each collector checkpoints in `data/events/checkpoints/` and commits partial progress every 20 minutes.
