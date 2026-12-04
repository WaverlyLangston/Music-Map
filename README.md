# Music Map — NYC live-music venue, event and performer datasets

Three pipelines, each built in three stages:

```
VENUES      collect (Actions)  ->  dedupe (local)  ->  display (local + Actions site check)
            559k observations      215,735 venues      best name / address / phone / website per music candidate
EVENTS      collect (Actions)  ->  dedupe (local)  ->  display (local + Actions link check)
            9,830 observations     6,956 events        best value per field + map fit; 1,332 displayable (Dec 2026)
PERFORMERS  identify (local + Actions fetch)  ->  consolidate (local)  ->  display (local)
            88 confirmed performers               805 ledger entities      own name styling, one link per site; 100 cards
```

**To rerun or improve a pipeline, start at its playbook** — index [`docs/playbook/`](docs/playbook/README.md):
venues [`docs/playbook/venues/`](docs/playbook/venues/README.md), events
[`docs/playbook/events/`](docs/playbook/events/README.md), performers
[`docs/playbook/performers/`](docs/playbook/performers/README.md). Each has the run order, commands, sources,
decisions and reasoning, results, the original prompts, lessons learned and open decisions. What counts as a music
event is one numbered list: [`docs/playbook/events/music-scope.md`](docs/playbook/events/music-scope.md).

| Path | What |
|---|---|
| `musicmap/collect/`, `musicmap/dedupe/`, `musicmap/display/` | Venue stages |
| `musicmap/events/`, `musicmap/eventdedupe/`, `musicmap/eventdisplay/` | Event stages |
| `musicmap/performers/` (identify + ledger), `musicmap/performerdisplay/` | Performer stages |
| `musicmap/eventscope.py` | The music-event rules (M1–M10) used by event collection and map fit |
| `musicmap/fetch.py`, `config.py`, `parsers.py` | Shared: polite fetcher (≥2 s/host), settings, page parsers |
| `.github/workflows/` | Fetching jobs: `collect.yml`, `display.yml`, `events.yml`, `eventdisplay.yml`, `performers.yml` (`design.yml` = map design work) |
| `triggers/` | First line of `<workflow>.txt` = jobs to run on push; `explore.txt` = URLs for the venue explore step |
| `scripts/` | Venues: `run_collect.sh`, `collect_status.sh`, `dedupe_all.sh`. Events: `run_events.sh`, `events_status.sh`, `eventdedupe_all.sh`, `run_eventdisplay.sh`, `eventdisplay_all.sh`. Performers: `run_performers.sh` |
| `data/<stage>/` | Outputs of each stage (parquet; DuckDB files are rebuilt and gitignored): `collect`, `dedupe`, `display`, `events`, `eventdedupe`, `eventdisplay`, `performers` (+ `ledger/`), `performerdisplay` |
| `docs/<stage>/` | Per-stage methods, audits and running logs |
| `docs/playbook/{venues,events,performers}/` | How to do it all again (index: `docs/playbook/README.md`) |
| `tests/` | Smoke tests for all three pipelines |
| `archive/les-pilot/` | Pointer to the first (LES) pilot, removed from `main` |

Local setup: `pip install -r requirements.txt && pytest tests/`.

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

## Event collection (Dec 2026 test run)
Raw December 2026 music events in the five boroughs from aggregators, listings and ticketing platforms — one
observation per event per source, no dedupe or venue pairing yet. Code `musicmap/events/`, workflow `events.yml`
(trigger: first line of `triggers/events.txt`, `scripts/run_events.sh`), data `data/events/`, docs `docs/events/`
([METHODS](docs/events/METHODS.md), [sources](docs/events/sources.md), [LOG](docs/events/LOG.md)).
- **Tables:** `data/events/observations/{events,performers,venues}/<source>.parquet` (append-only, `run_id`);
  `data/events/sources.parquet`; `data/events/events.duckdb` (gitignored). Full descriptions, bios and contacts are
  only in the private repo `WaverlyLangston/Music-Map-private` (`events/`), keyed by the same ids.
- **Run 1 (2026-12-03):** 9,230 event observations, 12,446 performer rows, 9,230 venue rows from 19 sources
  (72 sources tried: 21 done, 19 blocked, 18 skipped, 8 empty, 6 need a key). Largest: DoNYC 2,292, allevents 1,427,
  Songkick 1,287, NYC Jazz Record 982, Dice 820, Eventbrite 634 (+ API), Oh My Rockness 535, Resident Advisor 509.
- **Coverage:** Manhattan 5,558, Brooklyn 2,996, Queens 571, Bronx 54, Staten Island 31; venue geocoded 78%
  (BIN 76%); 65% of events list performers; scope keep 8,011 / borderline 1,219 (462 dropped as clearly out).
- **Rules for this stage** differ from the venue stages: robots.txt recorded, not enforced; Ticketmaster/SeatGeek and
  free API keys allowed (keys are repo secrets). Blocks are still never evaded.

## Event deduplication (Dec 2026)
One row per unique December event (one performance at one place at one time), every source value kept with
provenance. Code `musicmap/eventdedupe/`, data `data/eventdedupe/`, docs `docs/eventdedupe/`
([METHODS](docs/eventdedupe/METHODS.md), [audit](docs/eventdedupe/audit.md), [LOG](docs/eventdedupe/LOG.md),
[date reliability](docs/eventdedupe/date_reliability.md)). Rebuild: `bash scripts/eventdedupe_all.sh 4`.
- **Tables:** `events.parquet` (provisional best values, `parent_id`, `same_night_group`, `series_id`, flags,
  `review_flag`), `event_values_{core,venue,performers,links}.parquet`, `links.parquet` (every observation once),
  `relations.parquet`, `performer_keys.parquet`, `date_conflicts.parquet`, `pair_decisions.parquet`,
  `registry.parquet`; `eventdedupe.duckdb` (gitignored) with views `event_best`, `event_conflicts`, `event_family`.
- **Result:** 9,830 observations → 6,956 events (6,417 performances, 316 series, 80 festivals, 143 listing-only);
  27% of events seen by 2+ sources; 450 sibling (early/late set) edges; 50 events flagged as same-source double listings.
- **Quality (self-estimates):** residual duplicates 3.1% [1.8–5.3], false merges 0.45% [0.08–2.5].

## Event display info (Dec 2026)
The value the map shows for every display field of every event, a map-fit class, and the displayable flag. Code
`musicmap/eventdisplay/`, data `data/eventdisplay/`, docs `docs/eventdisplay/` ([METHODS](docs/eventdisplay/METHODS.md),
[audit](docs/eventdisplay/audit.md), [LOG](docs/eventdisplay/LOG.md), [missing](docs/eventdisplay/missing.md)).
Rebuild: `bash scripts/eventdisplay_all.sh` (link check first, in the `eventdisplay` Actions workflow via
`scripts/run_eventdisplay.sh`).
- **Tables:** `display_fields.parquet` (event × field: value, display value, confidence, shown, sources, method,
  reason, alternatives), `event_display.parquet` (one row per event: shown values, confidences, fit, flags
  `displayable`, `date_unconfirmed`, `needs_review`), `map_fit.parquet`, `description_choice.parquet` (pointers only),
  `link_checks.parquet`; `eventdisplay.duckdb` (gitignored) with views `event_map` (what the app reads),
  `event_missing`, `event_fit_review`.
- **Result:** 1,332 of 6,956 events displayable; map fit: fit 1,426, likely_fit 770, borderline 1,444, unlikely 2,334,
  out 982 (after the scope rules M2/M5/M7/M8 were made hard rules on 2026-12-03; the audit below ran just before
  and the displayable count did not change).
- **Quality (self-estimates, final audit):** date 100% [98.4–100], start 100% [97.7–100], name 99.5% [97.3–99.9],
  venue 100% [98.3–100], links 100%, performers 92.8% [88.3–95.7]; displayable events in scope 98.3% [95.2–99.4].

## Performer dataset (Dec 2026)
Strict, reviewed performer identities for the map, plus a name–link ledger that later runs build on.
- **88 confirmed performers** (`data/performers/performers.parquet`): each with a stable `pf_…` id, the performer's
  own name styling, 190 identity links (own website, YouTube channel, Bandcamp, Spotify), 111 links to displayable
  events, bio pointers (text only in `Music-Map-private`). Every one reviewed by Claude; audit of all 88: identity and
  event links 100% (self-estimated).
- **Admission:** an identity link from a source, tied back by a fetched page that links back to it, the name on the
  page, and a backed billing at a displayable event; no conflicts or MusicBrainz name collisions.
- **Name–link ledger** (`data/performers/ledger/`): every observed name ↔ website / streaming / platform link pair, by
  source, event and run, so repeated independent sightings can raise confidence over time.
- Code `musicmap/performers/`, Actions workflow `performers` (fetch, MusicBrainz, bio features), docs
  `docs/performers/` and playbook `docs/playbook/performers/` (01-identify, 02-consolidate). Vetting sheet (unlabelled):
  https://claude.ai/artifact/VAAA3C6sKtrmwFgSbXWj4P

## Performer display values (Dec 2026)
What the app shows for each trusted performer (confirmed or highly certain), rerunnable after every performer update.
- **115 performers** (88 confirmed, 27 highly certain); **100 on the card**. 15 highly-certain performers are held
  because no link of theirs shows their name (`identity_unverified`).
- **Name as the performer styles it** on their own website / Bandcamp / Spotify / YouTube, listings only as a
  tie-break or fallback; `name_confidence` high 84, medium 16. 3 names changed from the performer dataset.
- **One link per site**, canonical form (website root after redirects, `open.spotify.com/artist/<id>`,
  `<name>.bandcamp.com`, YouTube `channel/<id>` or the performer's `@handle`): 197 links; a site with two different
  links is left blank and flagged (1). Instagram and ticketing pages out for now.
- Best / second bio pointers (text private), every identifier per performer (`performer_ids.parquet`), and an
  incremental merge that replaces values when better candidates arrive (old value → `display_history`, vanished
  values kept as `stale`).
- `python -m musicmap.performerdisplay.build` (~3 s). Outputs `data/performerdisplay/`, DuckDB view
  `performer_card`. Docs `docs/performerdisplay/`, playbook `docs/playbook/performers/03-display.md`. Review:
  names 100/100, links 196/197 (self-estimated). Vetting sheet: https://claude.ai/artifact/MmHbs18JfzRWSvDnunV9gv

## Event–venue linking (Dec 2026)
Each displayable performance gets one confirmed venue and that venue's display pin, or a place on a review list.
- **1,168 of 1,332 performances mapped (87.7%)** on 151 venues; 164 on the review list (one signal only 90, venue
  ineligible 32, no candidate 16, constraint conflict 14, ambiguous 12). Second pass after fixing DoNYC's SmallsLIVE
  umbrella label (ticket pages name Smalls / Mezzrow / Jazzcultural) and 17 curated venue corrections
  (`data/venuefix/`, Saint Vitus move, Bowery Palace rename, duplicates).
- **Current (with end-of-stage add-ons):** 1,161 mapped; 150 unmatched review; 21 at venues marked closed go to a
  separate closed-venue review (`docs/linking/closed_venue_review.md`). Accumulating ledgers in `data/linking/ledger/`:
  event-source venue ids (accuracy in `docs/linking/id_accuracy.md`) and rooms/aliases (confirmed at 4+ events, 2+
  sources). The map dataset (`map_points`) carries trusted performers' cards and shows the venue only, no room.
- Rule: ≥2 independent signals (name, stated address/BIN, platform venue id, website, phone; NYC Jazz Record's Club
  Directory as one signal), eligible venue (music candidate, name + address + pin shown, not possibly closed), a
  2.0-point margin, event sources agreeing on one place, and the event's venue name matching the venue's shown name.
- Step 0: fixed the dedupe address `UNIT_RX` bug ("Steinway St" → "st"); 958 music candidates' keys change but no
  venue had been merged across streets, so no dedupe/display rerun.
- Audit (self-estimated): the first pass looked like 99.35% but was 94.2% (LB 91.0%) once ticket pages showed 49
  Jazzcultural/Mezzrow shows pinned at Smalls; the same sample after the fixes is 307/307 (LB 98.8%).
- `scripts/run_linking.sh` (~4 min). Outputs `data/linking/` (`event_points.parquet` GeoParquet + `.geojson`,
  `review_unmatched.parquet`, `pair_decisions.parquet`, `venue_link_ledger.parquet`), DuckDB views `map_points`,
  `unmatched_review`, `flagged_points`. Docs `docs/linking/`, playbook `docs/playbook/linking/`.
  Check map: https://claude.ai/artifact/W1bfVnWKCFwnqLNihW2388 · Vetting sheet: https://claude.ai/artifact/DvN1acVC1nMmWp1egafrhN

## Rules (venue stages)
Identifies as `MusicMapPilotBot/0.1`; obeys robots.txt (including on every redirect hop) and skips Crawl-delay > 20 s;
≥2 s between requests per host (3 s for venue websites); no Ticketmaster or SeatGeek data; no API keys or paid sources;
blocked sources are logged, never evaded; no social-media scraping; facts plus ≤200-char evidence only; no private
individuals' names or contacts; withheld addresses stay withheld; raw pages only in the Actions cache.
