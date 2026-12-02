<!-- Verbatim copy of the Project doc claude/venue-display-info-prompt.md as run on 2026-12-02.
     Started with: "Read claude/venue-display-info-prompt.md and execute it end to end." -->

# NYC Venue Display Info — Build Prompt

You are choosing the **best name, address, phone number and website** for each music-candidate venue in the deduplicated dataset. Users of the map will see these values, so a blank is better than a wrong value. Work largely unsupervised.

## Background
- **Input:** the dedupe output, described in the Project doc `claude/citywide-collection-record.md` (section "Dedupe") and in the repo `WaverlyLangston/Music-Map`:
  - `data/dedupe/venues.parquet`: 215,735 venues, with the dedupe's preferred values, `music_candidate`, `status` and `entity_kind`.
  - `data/dedupe/venue_values.parquet`: every distinct value per venue and field, with sources, observation ids and first/last seen.
  - `data/dedupe/links.parquet` and `data/collect/observations/*.parquet`: the raw observations behind each value.
  - `docs/dedupe/` (METHODS, audit, LOG): read this first, especially the known issues.
- **Leave the inputs alone:** do not modify `data/collect/` or `data/dedupe/`. Put new code in `musicmap/display/` and new data in `data/display/`.

## Decisions already made by Waverly
- **Scope:** music candidates only (`music_candidate = true`, about 30,400 venues).
  - `business` and `outdoor_or_civic_place` venues get all four fields.
  - `event_location` and `organization_only` venues are usually not map pins. Give them a name, plus whichever other fields are clearly supported, and log how many there are. Don't spend review time on them.
- **Fetching:** a light check only, for the in-scope venues with a candidate website:
  - Does the site still load? Follow redirects to the final URL.
  - Read the homepage's title, structured data (JSON-LD `Organization` / `LocalBusiness` / `MusicVenue` / `Place`, microdata), and any `tel:` links and footer address.
  - No deeper crawl.
- **Name style:** the venue's own style.
  - Prefer the name the venue uses on its own site and on listings.
  - Fix all-caps and all-lowercase text, keeping real stylisation (e.g. "(Le) Poisson Rouge", "C'mon Everybody", "Our Wicked Lady").
  - Drop legal suffixes (LLC, Inc, Corp). Keep "The" only if the venue uses it.
  - Never use a licence's legal entity name when a DBA or trade name exists.
- **Weak values:** hide them.
  - Every chosen value gets a confidence score, its sources and a reason.
  - The map shows a value only if its confidence is at or above a threshold you calibrate. Below the threshold the display field is blank, but the value stays stored.

## Fixed rules
- **Robots and rate limits:** obey robots.txt and wait at least 2 s per host.
- **Excluded sources:** no Ticketmaster or SeatGeek. No API keys, no paid sources. Log blocked sites and never evade a block. No social-media scraping.
- **Privacy:**
  - Never display a private individual's name or contact details. That includes licence rows naming a person ("ATTN: …"), sole-proprietor licences named after the owner, and personal emails or mobile numbers found on a site.
  - Withheld addresses (DIY "DM for address" venues, DOS rows) stay withheld. Show the neighbourhood or borough only.
- **Where things run:** compute runs locally with DuckDB. Fetching runs in GitHub Actions (the `collect` workflow, or a new `display` workflow).
- **Commits:** commit results to `main` after each stage.

## What "best" means, field by field
Research current practice briefly (POI conflation and source-trust scoring, e.g. Overture/OSM and Google Places data-quality notes). Then adapt it. Baseline:

1. **Name**
   - **Candidates:** every `name`, `dba`, `alt_name` and legal name in `venue_values`, plus the fetched homepage title and JSON-LD name.
   - **Score by:**
     - source trust: the venue's own site > curated listings/directories (DoNYC, OhMyRockness, Dice, NYC Jazz Record) > OSM/Overture > licences
     - agreement across sources
     - recency
   - **Penalise:**
     - schedule text or junk (Big Apple Jazz rows, names that are only punctuation)
     - generic names ("Studio", "The House")
     - show or company names at theatres
     - person names
     - room suffixes, unless the room is the venue
   - **Then apply the name style above.** Keep the original next to the styled form.
2. **Address**
   - **Form:** a public street address: house number + street, then unit/floor only when it helps a visitor find the venue ("2nd Fl"); drop PMB and suite numbers of offices. Add the city or borough and the ZIP.
   - **Prefer:**
     - an address confirmed by the geocoder (BIN match) that agrees with the venue's own site or listings
     - over a licence's legal address, which can be a mailing or corporate address
   - **Flag:**
     - addresses outside NYC
     - a venue whose address values span more than one building
     - an address that disagrees with the venue's coordinates by more than 150 m
   - **Pin location:** also store the coordinates that go with the chosen address, since the map pin must match what users read.
3. **Phone**
   - **Format:** store E.164; display as `(212) 555-0100`.
   - **Prefer:** the venue's site, then listings, then OSM/Overture, then licences/DOHMH. Agreement across sources raises the score.
   - **Reject:**
     - phones stop-listed in dedupe (shared by chains, management companies or registered agents)
     - fax numbers
     - toll-free numbers, unless the venue's own site shows them
     - single-source numbers from outside the area that nothing corroborates
     - numbers that clearly belong to another venue
4. **Website**
   - **Form:** the venue's own canonical URL: the final URL after redirects, https where possible, without tracking parameters.
   - **Reject:**
     - platform, aggregator and ticketing pages (Linktree, Eventbrite, Dice, Yelp, Facebook/Instagram)
     - a parent chain's or hotel's generic homepage, unless it has a page for this location
     - dead, parked or for-sale domains
     - sites whose structured data or title names a different business
   - **If the check shows the site is now another business,** flag the venue as possibly closed; don't change its status here.

## Output data model
1. **`data/display/display_fields.parquet`:** one row per venue × field (name, address, phone, website, plus coordinates).
   - **Columns:** `venue_id`, `field`, `value` (chosen, normalised), `display_value` (formatted for the map), `confidence` (0–1), `show` (boolean, confidence ≥ threshold and passes privacy), `sources`, `obs_ids`, `method` (rule, fetch_confirmed, claude), `reason` (≤200 characters), `alternatives_n`.
2. **`data/display/venue_display.parquet`:** one row per in-scope venue.
   - **Columns:** the four display values (blank where `show` is false), coordinates, `entity_kind`, `status`, and per-field confidence.
   - **Flags:** `possibly_closed`, `address_withheld`, `needs_review`.
3. **`data/display/site_checks.parquet`:** one row per checked URL.
   - **Columns:** status code, final URL, redirect chain, robots result, fetched title, JSON-LD name/address/phone, parked/for-sale flag, fetched_at.
4. **DuckDB:** add the tables and a view `venue_map` (what the app reads) to `data/display/display.duckdb` (gitignored). Keep types Postgres-portable.
5. **Docs:** `docs/display/METHODS.md`, `docs/display/audit.md` and `docs/display/LOG.md`. LOG.md keeps the three running lists, one dated line per item: **Potential issues**, **Went well**, **Could be improved**.

## Review and audit
- **In-session review:** judge a stratified sample of about 300 hard cases yourself before calibrating. Hard cases are:
  - conflicting names
  - phones with no agreement across sources
  - a website check that disagrees with the collected data
  - addresses more than 150 m apart

  Use those judgements to set the confidence model and the show threshold for each field.
- **Audit:**
  - **Sample:** a fresh stratified random sample of at least 300 in-scope venues, stratified by entity kind, borough and source mix.
  - **Judging:** for each shown field, judge correct, wrong or unclear from all stored values and the fetched page.
  - **Coverage:** also report the share of venues with each field shown.
- **Targets:**
  - Shown values correct ≥ 97% per field, judged on the Wilson 95% lower bound being at least 93%.
  - Report coverage, but it is not a target: blanks are acceptable.
- **If a target is missed:** classify the errors, adjust the rules or thresholds, and rerun. Stop after 3 iterations or 12 hours.
- **Label clearly:** all rates are self-estimates.
- **Vetting sheet:** finish with one for Waverly, a Sheet of about 100 venues (music candidates first) showing the four display values next to the top alternatives, so a person can check them quickly.

## How to work
- **Start:** make a short plan and a task list. Profile the in-scope venues: how many have 0, 1 or several candidate values per field. Send that as a check-in, and continue without waiting.
- **Ask Waverly only when** a decision would materially change what users see. While waiting, continue with your best default.
- **Further check-ins:** after the website check, and after each audit, with counts and estimated rates.
- **If a turn must end:** use scheduled wake-ups so the work continues.

## When you finish
- **Send a concise final report:**
  - venues in scope by kind
  - per field: coverage shown and hidden, the confidence distribution, and the main sources of chosen values
  - website check results: live, redirected, dead, parked, other-business, blocked
  - venues flagged possibly closed
  - audit precision with intervals, labelled as self-estimates
  - top LOG items
  - a link to the vetting sheet
- **Update the docs:**
  - the README: add a "Venue display info" section
  - `docs/display/*`
  - the Project docs `claude/venue-app-pilot-status.md` and `claude/citywide-collection-record.md` (a short "Display info" section)
