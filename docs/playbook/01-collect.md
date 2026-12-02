# Stage 1 — Collect

**Goal:** every sighting of an NYC place that might host live music, from every free, robots-allowed source,
with everything the source says about locating, identifying, contacting and finding events at it. No dedupe, no filter.
**Prompt:** [prompts/01-collection-prompt.md](prompts/01-collection-prompt.md). **Detail:** `docs/collect/sources.md`
(one row per source, with robots verdict, counts and notes) and `docs/collect/LOG.md`.

## Decisions and why
| Decision | Why |
|---|---|
| Observations table (one row per sighting), append-only, `run_id` per run | Keeps every source's view separate so dedupe can weigh them; reruns add, never overwrite |
| Collect broadly, tag `music_evidence` / `dj_evidence` / `exclusion_signals` | Most sources (licences, Overture, permits) don't say whether a place has music; filtering early drops venues whose music shows up only in a second source |
| Government data first-class, all permit types | Free, citywide, authoritative identifiers (licence numbers, CAMIS, BIN); permits find outdoor and pop-up music |
| Fetching in Actions; raw pages only in the Actions cache | The workspace can't reach the web; republishing thousands of third-party pages in a public repo was rejected |
| Same-host sources chained in one job; only cross-host work sharded | Parallel shards on one host break the 2 s/host rule |
| NYS DOS corporations by keyword filter (54 music/venue words) | The full table is huge; it ended up used as a lookup table in dedupe anyway |
| Geocode every address with NYC GeoSearch → BIN/BBL, cached by normalised address | BIN is the strongest building key for dedupe; house-number guard rejects wrong-building matches |
| Skip robots-disallowed APIs, use dumps/extracts instead | Overpass → Geofabrik extract; MusicBrainz ws/2 → MetaBrainz JSON dump; Wikipedia api.php → `/wiki/` pages; Wikidata SPARQL blocked |

## Sources (94 with a status; full table in `docs/collect/sources.md`)
- **A. Government (Socrata via the catalog API, plus IRS):** SLA active / inactive / pending licences; DOHMH inspections
  (one row per CAMIS); DCWP issued + historical licences (cabaret, dance hall, catering…); sidewalk cafés; NYS DOS
  corporations; DOB BIS job filings with assembly occupancy or job type PA (CO datasets had no occupancy columns → empty);
  CECM permitted events current + historical (aggregated per event location); Parks structures, permit areas, events
  upcoming + archive; DCLA orgs, CIG, programs; NYSCA grants; library branches (computer-centres dataset, Queens Library);
  NYCHA facilities; MARCH inspections; IRS EO BMF (NTEE A2x/A5x/A6x).
- **B. Open data / reference:** Overture Places (music-plausible categories), OSM (Geofabrik extract), MusicBrainz
  (JSON dump), Wikipedia category and list pages.
- **C. Listings / directories:** Oh My Rockness venue pages, DoNYC (venue sitemap + pages), Dice (browse + venue
  sitemap), Songkick, NYC Jazz Record club directory (PDF), Big Apple Jazz, ny.com, Time Out, DoDIY, City Parks Foundation.
- **D. Venue websites:** 42k distinct sites, homepage + up to ~8 linked pages (contact/about/events/calendar), 3 s/host,
  16 host-sharded jobs × 8 threads.
- **Blocked (24):** Resident Advisor, Bandsintown, AXS, SeeTickets, Shotgun (429), Eventbrite search (405),
  BrooklynVegan, Bushwick Daily, NIVA, Eventworld, OMR shows API (401), nycgovparks events (403); robots-disallowed:
  Tixr, Bachtrack, Live Music Project, CECM pages, Overpass, MusicBrainz API, Wikidata.
- **Skipped / empty:** Foursquare OS (now needs an account), WBGO, Hot House (JS-rendered), NYPL events (JS), Ticketweb,
  VenuePilot, Opendate, The Skint, Gothamist/WNYC and others — reasons in `docs/collect/sources.md`.

## Commands
Job names come from `python -m musicmap.collect list`. Order that worked:
1. `catalog+explore` — Socrata catalog sweep and structure probes (`triggers/explore.txt` holds URLs to probe).
2. Same-host sources in one job each, e.g. all `data.cityofnewyork.us` sources chained with `+`.
3. Listing sources, one job each (`donyc`, `ohmyrockness`, `dice`, `songkick`, …).
4. `geocode@0/2 geocode@1/2` (GeoSearch at 0.5 s/request per job; ~102k addresses, ~88% to a BIN).
5. `venue_sites@0/16 … venue_sites@15/16` (~1 h per shard, 2 rounds).
6. `geocode+geoapply+summary` → `data/collect/sources.parquet`, `docs/collect/sources.md`.

Outputs: `data/collect/observations/<source>[__shard].parquet`, `geocache/`, `checkpoints/`, `stats/`, `logs/`.

## Results
558,986 observations, ~15 h wall clock. By type: government 425k, open data 83k, venue websites 42k, listings 4.9k,
reference 3.9k, directories 283. Field coverage: address 73%, coordinates 50%, BIN 48%, phone 23%, website 19%,
email 8%, music evidence 10%, calendar/ticketing 2%, capacity 1%.
Largest sources: permitted events (hist) 136k, DOS 96k, Overture 75k, DOB jobs 54k, venue sites 42k, DOHMH 31k,
SLA inactive 30k / active 25k.
