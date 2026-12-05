<!-- Verbatim copy of the Project doc claude/venue-dedupe-prompt.md as run on 2026-12-02.
     Started with: "Read claude/venue-dedupe-prompt.md and execute it end to end." -->

# NYC Venue Deduplication — Build Prompt

You are turning the raw citywide collection into a **deduplicated venue dataset**. It must keep every piece of information that any source recorded about each venue. Work largely unsupervised.

## Background
- **Input:** the collection output is described in the Project doc `claude/citywide-collection-record.md`. It is in the repo `WaverlyLangston/Music-Map`: `data/collect/observations/*.parquet` (559k rows, 41 collectors), `data/collect/geocache/`, `data/collect/sources.parquet` and `docs/collect/`.
- **Leave the inputs alone:** do not modify `data/collect/`. Put new code in `musicmap/dedupe/` and new data in `data/dedupe/`.

## Decisions already made by Waverly
- **Unit:** one business is one venue.
  - Rooms or stages of the same business are attributes of a single venue (for example, Rockwood Stage 1/2/3 is one venue).
  - Different businesses in the same building stay separate (a bar downstairs and a club upstairs are two venues).
  - Successor businesses at the same address are separate venues, linked as predecessor and successor.
- **Scope:** everything. Dedupe all place records, not only music candidates. Do not filter here; carry the music and exclusion flags so a later step can filter.
- **AI review:** you judge borderline pairs yourself, in-session. There is no API key.
- **Validation:** self-check only. You estimate the confidence numbers with your own audit, and the report says clearly that they are estimates.
- **Conflicting values:** keep all of them, with provenance. Validation happens later.

## Targets
- **Residual duplicates:** at most 5% of final venues still have a duplicate elsewhere in the dataset. This is the "95% confidence a venue has no duplicate" target.
- **False merges:** at most 2% of multi-record venues combine two different businesses. Over-merging is worse than under-merging, because it hides real venues.
- **How to report them:** estimate both from stratified random samples and report Wilson 95% intervals. If the upper bound is above the target, iterate.

## Fixed rules
These carry over from the collection prompt:
- **Robots and rate limits:** obey robots.txt and wait at least 2 s per host.
- **Excluded sources:** no Ticketmaster or SeatGeek.
- **No API keys** and **no paid sources**.
- **Blocked sources:** log them and never evade a block.
- **Social media:** no scraping.
- **Privacy:**
  - Do not store private individuals' names or contacts.
  - Withheld street addresses (DOS rows, DIY "DM for address" rows) stay withheld.
- **Where things run:**
  - Run compute locally in the workspace. The data fits; use DuckDB and Splink with the DuckDB backend.
  - Any new fetching runs in GitHub Actions, through the `collect` workflow or a new `dedupe` workflow.
- **Commits:** commit results to `main` after each stage.

## Output data model
1. **`data/dedupe/venues.parquet`:** one row per entity.
   - **Identity:** `venue_id` (stable; derived from the earliest founding observation, so it survives reruns) and `entity_kind`.
   - **Kinds:**
     - `business`, a venue as defined above.
     - `outdoor_or_civic_place`: park stage, permit area, library branch.
     - `event_location`: a street segment or other location from permitted events.
     - `organization_only`: a corporation, grantee or nonprofit with no confident place match.
   - **Best-guess fields:**
     - `name`, `address`, `borough`, `zip`, `lat`, `lon`, `bin`, `bbl`
     - `phone`, `email`, `booking_email`, `website`, `socials`
     - `calendar_url`, `ical_url`, `ticketing`, `capacity`, `rooms`, `hours`
   - **Flags:**
     - `music_evidence_n`, `music_sources`, `dj_evidence`, `exclusion_signals`
     - `status`: open, closed or unknown, with evidence
     - `predecessor_id` and `successor_id`
   - **Cluster quality:** `n_obs`, `n_sources`, `source_types`, `min_link_prob`, `review` (auto, claude or unsure).
2. **`data/dedupe/venue_values.parquet`:** the long table that keeps every value.
   - **Columns:** `venue_id`, `field`, `value`, `value_norm`, `sources`, `obs_ids`, `n_sources`, `first_seen`, `last_seen`, `is_best`.
   - **What goes in:** every distinct normalized value of every field, from every linked observation. Licences, permits and platform IDs go in as values too.
3. **`data/dedupe/links.parquet`:**
   - **Columns:** `obs_id`, `venue_id`, `role` (member or evidence), `method` (key, splink, rule or claude), `prob`, `key_or_reason`.
   - **Coverage:** every observation appears exactly once. An observation that is not part of any venue gets `role = unlinked_evidence` with a reason.
4. **`data/dedupe/pair_decisions.parquet`:** every reviewed or rule-decided pair.
   - **Columns:** the two observations, the features, the decision, the deciding party (rule, splink or claude), a reason of 200 characters or less, and the iteration.
5. **DuckDB:** rebuild `data/dedupe/dedupe.duckdb` (gitignored) with views `venue_best` and `venue_conflicts`. Keep the types portable to Postgres.
6. **Docs:** `docs/dedupe/METHODS.md` (methods plus one entry per iteration), `docs/dedupe/audit.md` (samples, judgements, rates) and `docs/dedupe/LOG.md`. LOG.md keeps three running lists: **Potential issues**, **Went well** and **Could be improved**, one dated line per item.

## Method: research it, then adapt it
Start by checking the current best practice for entity resolution of points of interest and businesses:
- Splink settings for name and address linkage
- term-frequency adjustment
- blocking on geohash and building IDs
- LLM adjudication of borderline pairs
- cluster-splitting with cannot-link constraints

Then adapt what you find to this data. Baseline pipeline:

0. **Profile and assign roles.**
   - For each source, decide whether its rows describe a place or are evidence only. Examples of evidence only: DOS corporations with no street, DCLA and NYSCA grant rows, DOB filings with no name, permit street segments.
   - Evidence-only rows attach to venues when there is a confident match. Otherwise they stay as `organization_only` or `event_location` entities, or as unlinked evidence. Never drop a row.
   - Report the counts.
1. **Normalize.**
   - **Names:** casefold and unicode-fold; turn `&` into "and"; strip legal suffixes (LLC, Inc, Corp) and leading "the"; keep a separate DBA name and legal name.
   - **Generic tokens** (bar, club, restaurant, nyc) are down-weighted, not removed.
   - **Addresses:** use the geocoder label, house number and street, with unit or floor kept separately.
   - **Phones** in E.164 format.
   - **Website host:** strip "www". Platform and aggregator hosts (linktr.ee, squarespace subdomains, ticketing sites) don't count as a site.
   - **Social handles** and **platform IDs** as further keys.
2. **Fill location gaps (optional).**
   - Give a BIN to rows that only have coordinates, using point-in-polygon on NYC building footprints, and a BBL from PLUTO.
   - Reverse-geocode rows that have coordinates but no address.
   - Fetch any of this through Actions.
3. **Dedupe within each source first.** For example: repeated rows across runs or shards, licence renewals of the same premises, and the same host crawled twice in `venue_sites`.
4. **Deterministic links (high precision).**
   - **Shared platform IDs:** CAMIS, SLA licence or serial, Dice slug, Songkick ID, MusicBrainz ID, OSM ID, Wikidata QID, DoNYC/OMR slug.
   - **Matching website host,** when name or address is compatible.
   - **Same phone and same BIN.**
   - **Guard against shared keys:** if a phone, host or email is shared by many distinct addresses or names (restaurant groups, hotel chains, registered-agent phones, management companies), it is not a link key. Compute these frequencies and log them.
5. **Blocking plus probabilistic matching (Splink).**
   - **Comparisons:** name (Jaro-Winkler, token-set, with term-frequency adjustment), BIN/BBL, house number plus street, distance bands (under 30 m, 100 m, 300 m), phone, website host, ZIP.
   - **Blocking rules:** same BIN; same BBL; same geohash-7 plus first name token; same phone; same host; same ZIP plus name phonetic code.
   - **Training:** EM, seeded with the deterministic links.
   - **Thresholds:** set auto-match and auto-non-match thresholds from the data. Everything in between is borderline.
6. **Business-versus-building rules.**
   - **Same building, different names:** keep them separate unless there is alias evidence. Alias evidence means one of: DBA versus legal name; one name containing the other; both names on the venue's own site; a room or stage suffix.
   - **Cannot-link:** two different licences active at the same time at the same premises.
   - **Successors:** a non-overlapping licence or business sequence at the same address is a predecessor/successor pair, not a merge.
7. **AI review (you, in-session).**
   - **Batches:** review borderline pairs in compact batches of about 50–100 pairs per table. Show key fields and evidence side by side. Record match, non-match or unsure, with a short reason.
   - **Priority:** pairs that touch music candidates and listing or directory records come first.
   - **If there are more than about 3,000 borderline pairs:** review a stratified sample of about 500. Use those decisions to recalibrate thresholds and rules, apply them to the rest, and log what changed.
   - **"Unsure" pairs** stay unmerged and are flagged.
8. **Cluster.**
   - Build a graph from the match edges.
   - Split any component that breaks a cannot-link rule, or that loses coherence: diameter over about 150 m, more than 2 BINs, or more than 2 unrelated normalized names. Split by removing the weakest edges.
   - Assign stable IDs.
9. **Merge.**
   - **Every value goes into `venue_values`.**
   - **Best-guess rules:**
     - Contacts and calendar: prefer the venue's own site and listing sources.
     - Address, BIN and coordinates: prefer the geocoder or source BIN.
     - Name: prefer listing, directory or website sources, then the DBA.
     - Otherwise: use the most frequent value, then the most recent.
   - **Evidence-only rows** attach as `evidence`.
10. **Audit (self-check).**
    - **Residual-duplicate sample:** at least 300 final venues, stratified by source type, borough and music candidacy. For each, search for possible duplicates within 150 m, in the same BIN, or with a similar name across the city, and judge them.
    - **False-merge sample:** at least 200 multi-record venues, checked for merged businesses.
    - **Rates:** compute both with Wilson intervals.
    - **If a target is missed:** classify the errors, change rules, thresholds or features, and rerun. Log each iteration in METHODS.md.
11. **Use other sources if they help.** For example: NYC building footprints, PLUTO, GeoSearch reverse geocoding, or additional open data.

## How to work
- **Start:** make a short plan and a task list. Profile the data, then send a check-in that shows the role assignment and the planned thresholds, and continue without waiting.
- **Ask Waverly only when** a decision would materially change the output. Examples: how to treat a chain or group that shares one phone or site, or whether to fetch a large new source. While waiting, continue with your best default.
- **Further check-ins:** after each iteration's audit, send a short message with counts and the estimated rates.
- **If a turn must end:** use scheduled wake-ups so the work continues without Waverly.

## Stopping rule
Stop when any one of these is true:
- Both targets are met at the 95% upper bound.
- 4 iterations are done.
- 24 hours have passed since you started.

## When you finish
- **Send a concise final report:**
  - observations, entities by kind, borough and music candidacy
  - links by method
  - pairs reviewed by rule, Splink and Claude
  - the audit's estimated residual-duplicate and false-merge rates, with intervals, labelled as self-estimates
  - conflict statistics: the fields with the most multi-valued venues
  - the top items from LOG.md
  - suggested next steps for validation
- **Update the docs:**
  - the README: add a "Venue deduplication" section
  - `docs/dedupe/*`
  - the Project status doc `claude/venue-app-pilot-status.md`
  - the run record: add a short "Dedupe" section to `claude/citywide-collection-record.md`
