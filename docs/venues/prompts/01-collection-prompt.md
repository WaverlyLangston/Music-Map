<!-- Verbatim copy of the Project doc claude/nyc-venue-collection-prompt.md as run on 2026-12-02.
     Started with: "Read the project doc claude/nyc-venue-collection-prompt.md and execute it end to end. The GitHub repo is WaverlyLangston/Music-Map. Begin now."
     Note: paths it mentions for pilot code (events/parsers.py, scripts/run_remote.sh, the pilot musicmap/ modules) were removed later; see ../README.md "Repo map". -->

# NYC Live-Music Venue Collection — Build Prompt

You are compiling the largest possible raw dataset of **places in New York City that host live music**, across all five boroughs. This step is **collection only**. Deduplication, validation and filtering come later, in a separate step. Work autonomously. Do not stop to wait for answers.

## Goal
Every time a venue is observed in any source, capture everything that source says about it. Focus on four groups of information:
- **Locating** it
- **Uniquely identifying** it
- **Communicating with** it
- **Finding its events**

Keep track of which source produced which observation. This build runs rarely, so favor robustness and completeness over speed.

## Scope: which places count
- **In:** any place that offers live music at all. That includes bars, clubs, DIY spaces, lofts with public listings, record stores, churches, libraries, parks stages, restaurants with live sets, cultural centers and festival sites.
- **Out (for the later filter):** comedy, karaoke, Broadway, plays/theatre, dueling pianos and trivia. DJ-only venues count only for **vinyl or composer DJs**.
- **Do not filter at collection time.** Collect broadly. Tag each observation with the evidence it contains (see the `music_evidence` and `exclusion_signals` fields) so the later step can filter.
- **Priority order:** smaller and DIY venues first, then everything else.

## Fixed rules
- **robots.txt:** obey it, including crawl-delay. Identify the bot with a clear User-Agent (reuse `musicmap/fetch.py`). Wait at least 2 s between requests to the same host.
- **Excluded sources:** no Ticketmaster and no SeatGeek data, not even for cross-checks.
- **No API keys** and **no paid sources**.
- **Blocked sources:** a 401, 403, 405, 429, captcha or login wall means the source is **blocked**. Log it and move on. Never try to evade a block.
- **Social media:** do not scrape Instagram, Facebook, TikTok or X. Store social profile URLs found elsewhere, as URLs only.
- **What to store:** facts only (names, addresses, IDs, contacts, URLs, dates, capacities, categories), plus excerpts of at most 200 characters that serve as evidence. No images, and no full descriptions.
- **Privacy:**
  - Business contact details are fine.
  - Do not store private individuals' names, phones or emails. This applies especially to the applicants and contacts on permits; keep organization names only.
  - Skip addresses of private residences and any listing marked "DM for address" or "ask a punk". Record those as name-only observations with the city/borough.
- **Raw page cache:** do not archive pages in the public repo. Use the Actions cache so reruns are cheap, and commit only the extracted fields. Do not add to the `raw-cache` branch.

## Infrastructure (reuse from the pilot)
- **Repo:** `WaverlyLangston/Music-Map` (public; the session can push to it). The LES pilot lives in `musicmap/`. Its daily schedule is paused; leave its code and data alone. Put new code in `musicmap/collect/` and new data in `data/collect/`.
- **Network:** the cloud workspace shell can reach only package registries and GitHub, so run all fetching in **GitHub Actions**.
  - Add a workflow `collect.yml` with two triggers: `workflow_dispatch`, and a push to `triggers/collect.txt` (its first line lists the steps).
  - Results are committed back to main.
  - Poll run status through the public GitHub API (`api.github.com/repos/WaverlyLangston/Music-Map/actions/runs`), then `git pull`. `scripts/run_remote.sh` shows the pattern.
- **Actions limits:** each job is capped at 6 hours. Shard long sources (by borough, ZIP, letter or page range) using matrix jobs. Make every step resumable through a checkpoint file per source. Commit after each source or shard. Keep each committed file under 50 MB; split by borough if needed.
- **Reusable pilot code:**
  - `fetch.py`: robots, rate limiting, caching. Add a mode that does not persist raw pages.
  - `events/parsers.py`: schema.org JSON-LD, Next.js state, and platform detection for Dice, Eventbrite, VenuePilot, Tixr, SeeTickets, Ticketweb and Squarespace.
  - The geocoder: NYC GeoSearch → BIN/BBL, with a guard against house-number mismatches.
  - The DoNYC card and venue-page parsers.
  - The Oh My Rockness venue-page JSON-LD.
  - Dice `__NEXT_DATA__` parsing, with prices in cents.
- **Known source status from the pilot:**

| Status | Sources |
|---|---|
| Worked | Songkick, DoNYC, Oh My Rockness venue pages, Dice browse and venue pages, NYC/NYS Open Data (Socrata), NYC GeoSearch, MusicBrainz, Overpass, the Overture CLI |
| Blocked | Eventbrite (405), Resident Advisor (403), Bandsintown (403), Hot House calendar (JavaScript-rendered), OMR shows API (401) |

Re-probe the blocked sources once in case anything has changed, then skip them.

## Output data model
1. **`data/collect/observations/<source>.parquet`** holds one row per observation and is append-only across runs. Columns:
   - **Provenance:** `obs_id`, `source`, `source_type` (gov / open_data / listing / directory / venue_site / reference), `source_record_id`, `source_url`, `fetched_at`, `run_id`
   - **Names:** `name`, `alt_names`, `legal_name`, `dba`
   - **Category and status:** `category_raw` (exactly as the source says), `status_raw` (open/closed/licence status)
   - **Address as given:** `address_raw`, `street`, `city`, `borough`, `zip`, `lat`, `lon`
   - **Geocode:** `geo_label`, `bin`, `bbl`, `geo_lat`, `geo_lon`, `geo_match_type`
   - **Contacts:** `phone`, `email`, `booking_email`, `website`, `contact_url`, `socials` (JSON of URLs)
   - **Event finding:** `calendar_url`, `ical_url`, `rss_url`, `ticketing` (JSON list of {platform, account_or_venue_id, url}), `jsonld_events` (bool)
   - **Venue attributes:** `capacity`, `occupancy_group`, `rooms`, `age_policy`, `hours`
   - **Licences and permits:** `licenses` (JSON list of {type, id, status, start, end}), `permits` (JSON list of {type, id, date(s), event_type, event_name})
   - **Evidence:** `music_evidence` (JSON list of {kind, excerpt ≤200 chars, url}), `dj_evidence` (vinyl / composer / generic / none), `exclusion_signals` (JSON list, e.g. comedy, karaoke, trivia, theatre)
   - **Recency and extras:** `last_event_seen`, `extras` (JSON for anything else the source gives)
2. **`data/collect/sources.parquet`** plus **`docs/collect/sources.md`**: one row per source with url, method, robots verdict, status (done / partial / blocked / empty / skipped), records fetched, observations produced, how many have a geocode / phone / website / music evidence, runtime, and notes.
3. **DuckDB:** rebuild it from the parquet files for querying. Keep the schema portable to Postgres.

Don't dedupe. Do normalize phone numbers (E.164), URLs and borough names, and geocode every observation that has an address. Cache geocodes by normalized address; DOHMH and some other datasets already ship BIN/BBL.

## Sources
For NYC and NYS Open Data, find dataset IDs through the Socrata catalog API (`api.us.socrata.com/api/catalog/v1?domains=data.cityofnewyork.us&q=...`, and the same with `data.ny.gov`). Confirm the columns before you pull. Pull **all five boroughs** unless noted otherwise.

**A. Government: pull whatever you can**
- **NYS Liquor Authority** active licences (data.ny.gov `9s3h-dpkz`). Also look for an expired/historical licence dataset; recently closed venues are still useful as identifiers.
- **NYC DOHMH** restaurant inspections (`43nn-pn8j`; one row per CAMIS), plus any food-service permit dataset.
- **NYC DCWP** Legally Operating Businesses and issued licences. Note the categories, such as catering hall, sidewalk café and any historical cabaret or public dance hall licences.
- **NYS Department of State** active corporations. This is huge, so take NYC counties only, and either keep names matching a music/venue keyword list (music, jazz, lounge, hall, club, bar, tavern, cabaret, records, sound, stage, live, studio, church…) or treat it as a lookup table for names found elsewhere. Record which approach you used.
- **DOB / Certificates of Occupancy:** assembly use groups (A-1 to A-5) with maximum occupancy, plus Place of Assembly permits/filings in DOB NOW or BIS datasets. These give capacity.
- **All event permits:**
  - NYC Permitted Event Information (CECM/SAPO), street activity and block parties
  - Parks special-event permits
  - the NYC Parks events listing (music events)
  - Mayor's Office / NYC Events data
  - Pull everything, public and private. Tag the music-related ones with evidence.
- **NYC Parks** facilities: bandshells, amphitheaters, stages, and the venues of SummerStage-type series.
- **DCLA** cultural organizations, CIG members and grantee lists.
- **Libraries:** NYPL, BPL and QPL branch locations, with evidence where they host concerts.
- **IRS Exempt Organizations Business Master File** (free bulk CSV): NY records in NYC ZIPs with NTEE codes A6x (music, performing arts) and A2x/A5x as context.
- Any other government source you find that locates places hosting performances.

**B. Open place data and references**
- **Overture Places** citywide: every category plausibly hosting music (music_venue, jazz/blues club, bar, pub, nightclub, lounge, concert hall, performing arts, community center, church, record store, café…). Keep `category_raw`.
- **OpenStreetMap via Overpass** citywide: `amenity` in music_venue, nightclub, bar, pub, theatre, arts_centre, events_venue, community_centre, plus any object with `live_music=*`. Split the query by borough if it is large.
- **Wikidata SPARQL:** music venues, concert halls and nightclubs located in NYC (QIDs, official websites, capacity, inception and dissolution dates). **Wikipedia:** "List of music venues in New York City" and its related categories.
- **MusicBrainz places** in the New York area (no key; 1 request/s): place MBIDs, type, address, coordinates, and links to official sites and socials.
- **Foursquare Open Source Places**, only if it downloads without a key or account; otherwise log it as skipped.

**C. Listing and event sites: the DIY and small-venue priority**
- **DoNYC:** the music listings over as many days ahead as it shows, plus the venue directory and `/venues/<slug>` pages (address, phone, upcoming events).
- **Oh My Rockness:** the `/venues/all` list, then each venue page. It covers about 2,300 venues worldwide; the JSON-LD gives addresses, so keep the NYC ones.
- **Dice:** `/browse/new-york` (and any paging it allows), plus the venue sitemap. Fetch NYC venue pages, identified by name match against already-observed names or by the address on the page.
- **Songkick:** the NYC metro calendar (all pages robots allows) and each venue page/calendar.
- **BrooklynVegan:** NYC show listings and tour-date posts (venue names, addresses).
- **WNYC / Gothamist** event guides; the **WBGO** jazz calendar.
- **Jazz:** NYC Jazz Record listings, jazz venue directories (e.g. Jazz NYC), Smalls/Mezzrow and similar.
- **Time Out New York** venue pages, **The Skint**, **Bushwick Daily**, **Brooklyn Magazine / BKMAG**, **Brooklyn Paper** events, **Nonsense NYC** (public pages only).
- **Ticketing platform venue pages** that robots allows: VenuePilot, Opendate, Tixr, SeeTickets, Ticketweb, AXS, Shotgun, Eventbrite venue pages (if reachable). Capture the platform's venue/account IDs.
- **Directories:** NIVA (National Independent Venue Association) member directory and any NYC independent-venue lists.
- **Find more:** search for other NYC music listing sites, genre calendars (jazz, punk/DIY, experimental, folk, classical/new music, Latin, Caribbean, African, gospel) and neighborhood blogs. Add each one you find to the sources table, probe it, and collect from it if it's allowed.

**D. Venue websites** (after A–C)
For every distinct website found, fetch the homepage and up to about 8 linked pages (contact, about, events, calendar). Capture:
- emails (including booking@ / talent@)
- phone and address
- social URLs
- calendar URL, iCal/RSS feeds, JSON-LD events
- ticketing platforms and their account IDs
- capacity or rental info
- music and exclusion evidence

Use 3 s per host.

## How to work
1. **Short plan and task list.** Then check that `collect.yml` works with a tiny probe of one government dataset and one listing site.
2. **Phase 1:** sources A, B and C, DIY/listing sources first. Use small end-to-end slices: one source all the way to committed observations, then widen.
3. **Check-in after Phase 1, without waiting for a reply.** Send a concise message: observations by source and by borough, geocoded share, share with phone/website/music evidence, blocked sources. Then continue straight into Phase 2 (source D).
4. **Further check-ins** at sensible intervals, roughly every 4–6 hours of work or at a major milestone, in the same format.
5. **Use scheduled wake-ups if a turn must end.** If a long Actions run outlives a turn, schedule a message back to this session (send_later) so the work resumes without the user.
6. **Keep `docs/collect/LOG.md` short.** Three running bullet lists: **Potential issues**, **Went well**, **Could be improved**. One line per item, with a date.

## Stopping rule
Stop when **either** of these is true:
- every source, including any you discovered, is marked done / blocked / empty / skipped, and you can't find any further sources, **or**
- **24 hours** have passed since you started.

## When you finish
- **Send a final concise report:**
  - totals by source, source type and borough
  - field completeness (geocode, BIN, phone, email, website, calendar/ticketing, capacity, music evidence)
  - blocked and skipped sources
  - the top items from LOG.md
  - suggested next steps for dedupe and validation
- **Update the docs:** the README (add a "Citywide venue collection" section), `docs/collect/sources.md`, and the Project status doc `claude/venue-app-pilot-status.md`, adding a short section on citywide collection.
