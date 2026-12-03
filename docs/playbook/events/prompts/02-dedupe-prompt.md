# NYC Event Deduplication (December 2026) — Build Prompt

You are turning the raw December 2026 event collection into a **deduplicated event dataset**: every unique event once, with every value any source recorded about it kept with its provenance. A later step picks the best value for each field (as the display stage did for venues). Work largely unsupervised.

## Background
- **Input:** the event collection described in `docs/playbook/04-events.md` and `docs/events/` in the repo `WaverlyLangston/Music-Map`:
  - `data/events/observations/{events,performers,venues}/<source>[__shard].parquet` (≈9,200 event observations from 19 sources at the end of run 1; more if the Eventbrite API, Ticketmaster or SeatGeek runs have landed since; check `data/events/sources.parquet`)
  - `data/events/geocache/` (BIN/BBL on venue rows), `docs/events/sources.md`, `docs/events/LOG.md`
  - full descriptions and contacts live in the private repo `WaverlyLangston/Music-Map-private` (`events/`). The dedupe does not need them; do not copy them into the public repo. If you use description text as a feature, read it only inside Actions and commit features, never text.
- **Leave the inputs alone:** do not modify `data/events/` or the venue stages' data. New code in `musicmap/eventdedupe/`, new data in `data/eventdedupe/`, docs in `docs/eventdedupe/`.
- Read `docs/playbook/README.md`, `docs/playbook/lessons-learned.md` (venue-dedupe and event-collection sections) and `docs/dedupe/METHODS.md` first; reuse what worked there (normalisation helpers, Splink setup, stable IDs, values table, audit tooling).

## Decisions already made by Waverly
- **Unit:** one performance at one place at one time is one event.
  - **Early and late sets are two different events** (same act, same venue, same night, different start times). Link them as siblings (`same_night_group`), do not merge.
  - **Established groups of performances** — festivals, marathons, multi-act series — are **parents**; their individual sets or nights are **children**. A listing of the whole festival and a listing of one set are linked parent→child, never merged.
  - **Recurring events** (weekly jam sessions, residencies, monthly nights) are handled the same way: each dated occurrence is its own event, all occurrences share a parent series.
- **No location work now.** Do not geocode, map or link to the venue dataset; that is a later step. Venue identity *is* used as matching evidence: venue name, the source's venue ID and URL, venue website and socials, and the BIN already on the venue rows.
- **Scope:** dedupe everything, including events tagged `borderline`. Carry `scope`, `music_evidence`, `dj_evidence`, `exclusion_signals` through; do not filter.
- **Conflicting values:** keep all of them, with provenance. Do not pick winners beyond a provisional best guess.
- **AI review:** you judge borderline pairs yourself, in-session (no API key).
- **Validation:** self-check only; the report says clearly that the rates are self-estimates.

## Targets
- **Residual duplicates:** at most 3% of final events still have a duplicate elsewhere in the dataset.
- **False merges:** at most 1% of multi-observation events combine two different performances (including two sets of one night). Over-merging is worse than under-merging.
- **Reporting:** stratified random samples, Wilson 95% intervals; report point estimates and upper bounds. Iterate while a point estimate misses its target.

## Fixed rules
- No new fetching is needed. If you do fetch (for example to confirm a date on a ticketing page), it runs in Actions through the `events` workflow with the event-collection rules: honest User-Agent, ≥2 s per host, blocks are never evaded.
- Compute runs locally in the workspace: DuckDB, Splink with the DuckDB backend.
- Commit results to `main` after each stage. Keep committed files under 50 MB (split the values table if needed).
- Public excerpts stay ≤200 characters with no emails or phone numbers.

## Key evidence (from Waverly)
1. **Overlap of venue, date, time and performers is the strongest identifier.** A performer cannot be in two places at once or play implausibly close together in time:
   - same performer at **different** venues with start times within a few hours → **cannot-link** (they are different events; and the conflict is a signal to review: a venue-name variant, a wrong date or a bad listing);
   - same performer, same venue, same date, start times close → very likely the same event; start times far apart → early/late sets (siblings, not a match).
2. **Identical links are excellent identity evidence** wherever the observations being compared carry enough of them:
   - **events:** same ticket URL, same ticket-platform event ID, same platform event page, same source event URL;
   - **performers:** same performer page on a platform (Songkick, Dice, RA, Ticketmaster, Eventbrite artist IDs), same website, Bandcamp, Spotify, Instagram or other social URL, same MusicBrainz ID;
   - **venues:** same platform venue ID or page (Dice venue, RA club, DoNYC/OMR slug, Eventbrite venue ID), same venue website or socials.
   Normalise URLs (scheme, `www`, tracking parameters, trailing slashes, locale paths like `/en/`, affiliate parameters) before comparing. Ignore generic links (homepages of the platforms, linktr.ee roots, shared ticketing white-label roots).
3. **Use identical links to find misrepresented dates.** When two observations share an event link (or a strong performer + venue link) but carry different dates or start times, record a **date conflict**: both values, which sources, the size of the gap (±1 day after midnight, AM/PM swaps, time-zone shifts such as `Z` times read as UTC, doors given as start, month/day swaps, past-run residue). Do not discard either value; mark which one the event's own ticketing page (the platform that sells it) supports, and flag systematic source errors (for example Club Free Time's `Z` times) in the LOG and in a per-source date-reliability table.

## Start time versus doors
Sources disagree about what "start" means: some list the time **doors open** (e.g. 7:00 pm), others the time the **music starts** (e.g. 8:00 pm), some both (`doors_local` and `start_local`), some only a date. So a 60-minute gap between two listings of the same show is normal, not evidence against a match. Compare times like this:
- compute the smallest gap among `start_A–start_B`, `doors_A–start_B`, `start_A–doors_B`, `doors_A–doors_B`, using whatever each side has;
- a gap of ≤30 min is a strong agreement, 30–120 min is neutral-to-weak agreement (typical doors/show or listing rounding), >120 min on the same act and venue points to a different set (sibling) unless one side is date-only;
- date-only observations (no clock time) are neutral on time and must rely on venue, performers, title and links;
- record per source whether its "start" behaves like doors or show time (compare against sources that give both) and use that in the time comparison.

## Output data model
1. **`data/eventdedupe/events.parquet`:** one row per unique event.
   - `event_id` (stable: derived from the earliest founding observation's `(source, source_event_id)`, so it survives reruns and new weekly data), `event_kind` (`performance`, `parent_festival`, `parent_series`, `listing_only` for observations that could not be resolved to a performance)
   - provisional best: `title`, `date`, `start_local`, `doors_local`, `end_local`, `venue_name`, `venue_keys` (JSON of platform venue IDs/URLs/BIN), `headliner`, `performers` (ordered JSON), `ticket_urls`, `price_min`, `price_max`, `free`, `genres`, `age_policy`, `status`
   - relations: `parent_id`, `same_night_group`, `series_id`
   - flags: `scope` (most inclusive across members), `music_evidence_n`, `dj_evidence`, `exclusion_signals`, `date_conflict` (bool), `time_conflict` (bool)
   - cluster quality: `n_obs`, `n_sources`, `source_types`, `min_link_prob`, `review` (auto / claude / unsure)
2. **`data/eventdedupe/event_values.parquet`:** every distinct normalised value of every field from every linked observation: `event_id`, `field`, `value`, `value_norm`, `sources`, `obs_ids`, `n_sources`, `is_best`. Performers (with role and role_basis), ticket links, platform IDs, venue keys and description hashes go in as values too.
3. **`data/eventdedupe/links.parquet`:** `event_obs_id`, `event_id`, `role` (member / parent_listing / unlinked), `method` (key, link, splink, rule, claude), `prob`, `key_or_reason`. Every observation appears exactly once.
4. **`data/eventdedupe/relations.parquet`:** parent–child, sibling (same night) and series edges with method and evidence.
5. **`data/eventdedupe/performer_keys.parquet`:** a light performer identity table used for matching (not the full performer dataset, which comes later): `perf_obs_id` → `performer_key`, with the link evidence (shared URLs, IDs) and name variants.
6. **`data/eventdedupe/date_conflicts.parquet`** plus a per-source date/time reliability table (`docs/eventdedupe/date_reliability.md`).
7. **`data/eventdedupe/pair_decisions.parquet`:** every rule-, model- or Claude-decided pair: features, decision, deciding party, reason ≤200 chars, iteration.
8. **DuckDB:** `data/eventdedupe/eventdedupe.duckdb` (gitignored) with views `event_best`, `event_conflicts`, `event_family` (parents, children, siblings). Postgres-portable types.
9. **Docs:** `docs/eventdedupe/METHODS.md` (method + one entry per iteration), `audit.md` (samples, judgements, rates), `LOG.md` (three lists: Potential issues, Went well, Could be improved; one dated line per item).

## Method: research it, then adapt it
Check current best practice for event / record linkage (Fellegi–Sunter with Splink, term-frequency adjustment for common names, set-similarity for performer lists, temporal blocking, constraint-based clustering with cannot-links, LLM adjudication of borderline pairs) and adapt it. Baseline pipeline:

0. **Profile.** Per source: rows, share with clock time, doors, performers, performer IDs/URLs, venue IDs/URLs, ticket links, date-only rows, within-source duplicates. Decide which observations are performances, festival/series listings, or venue-titled placeholders ("Live music at X", club nights without a lineup). Report counts in the first check-in.
1. **Normalise.**
   - **Performer names:** casefold, unicode-fold, `&`→`and`, strip leading "the", bracketed notes ("(DJ set)", "(album release)", "(solo)"), "feat./ft./with/w/" tails (keep the featured names as separate performers), trailing "Trio/Quartet/Band/Orchestra" kept as a variant, not dropped. Down-weight generic tokens (DJ, band, live, NYC).
   - **Performer keys:** cluster performer observations by shared links/IDs first, then exact normalised name, then near-identical names that co-occur at the same venue/date. Never merge two performers on name similarity alone when their links disagree.
   - **Venue names:** casefold, strip "the", room/stage suffixes kept separately (room is an attribute: Rockwood Stage 2 is the Rockwood venue), common aliases learned from shared venue links and BINs.
   - **Titles:** strip presenter prefixes ("X presents:"), tour names after a colon kept as a separate token set, ticket boilerplate ("tickets", "sold out", "21+").
   - **Times:** to America/New_York; flag date-only rows; flag after-midnight sets (00:00–05:00) so they compare with the previous evening.
   - **URLs:** canonical form as in "Key evidence" 2.
2. **Within-source duplicates first** (same source listing the same event twice, shards, repeated runs: same `source_event_id` across runs is always the same event).
3. **Deterministic links (high precision).** Same ticket-platform event ID or ticket URL; same platform event page; same source event URL across sources. Guard against shared links: a URL used by many different dates (a venue's generic ticket page, a festival pass) is not an event key — compute frequencies and log them. A shared event link with different dates goes to the date-conflict check, not straight to a merge.
4. **Blocking.** Candidate pairs only within the same date (±1 day for after-midnight and date errors), and sharing at least one of: venue key (normalised name, platform venue ID/URL, BIN), performer key, or a rare title token. Report pair counts per rule.
5. **Probabilistic scoring (Splink).** Comparisons:
   - venue: same platform venue ID/URL or website → same BIN → venue-name similarity (Jaro-Winkler / token-set, TF-adjusted) → different;
   - time: the doors/start rule above, banded;
   - performers: headliner key equal; Jaccard of performer-key sets (banded); any shared performer link;
   - title: token-set similarity (TF-adjusted), with the lineup-vs-title case handled (a title that equals the other side's headliner counts as a performer match);
   - links: shared ticket platform but different event IDs is evidence *against*;
   - price and age policy as weak features.
   Train with EM seeded by the deterministic links; set auto-match / auto-non-match thresholds from the data.
6. **Rules.**
   - **Cannot-link:** same performer key at different venue keys with start times within ~3 h (tune from the data; DJs on multi-venue nights are the known exception — treat as review, not merge); same venue, same act, start gap > 2 h with both sides having clock times (siblings); two different ticket-platform event IDs on the same platform.
   - **Siblings:** same act and venue, same night, different set times → `same_night_group`.
   - **Parents:** titles or listings that name a festival / series / residency, multi-day date ranges, platform "series" or recurrence fields, or a listing whose lineup is a superset spanning several child events → `parent_festival` / `parent_series` with child edges. Recurring weekly titles at one venue form a `series_id`.
   - **Multi-set listings:** a single observation that gives several set times (e.g. NYC Jazz Record "7, 9:30 pm") links to the matching set events by time; if it can't be split, it links to the first set as member and to the later sets as `listing_covers` relations, and is flagged.
   - **Placeholders:** venue-titled listings without performers match only on exact venue + date + time agreement or a shared link; otherwise they stay as separate `listing_only` events.
7. **AI review (you, in-session).** Review borderline pairs in compact batches of 50–100 shown side by side (title, date, start/doors, venue, performers, links, source). Record match / sibling / parent-child / non-match / unsure with a short reason. Priority: pairs involving DIY/small sources, date conflicts, and cannot-link conflicts. If there are more than ~3,000 borderline pairs, review a stratified sample of ~500, recalibrate, apply, log. "Unsure" stays unmerged and flagged.
8. **Cluster.** Graph from match edges; split components that break a cannot-link, contain two different platform event IDs of one platform, span more than one date (beyond the after-midnight case) or more than one venue key without alias evidence; remove weakest edges. Assign stable IDs.
9. **Merge.** Every value into `event_values`. Provisional best: date/time from the selling platform's own page, then the source with the best date reliability, then majority; performers from sources with performer IDs/links and stated roles; venue name from platform venue pages and listing sites; otherwise most frequent, then most recent.
10. **Audit (self-check).**
    - **Residual duplicates:** ≥300 final events stratified by source, borough, week, single- vs multi-source and placeholder vs performance; search each for duplicates (same date ±1, shared venue key, performer key or title tokens) and judge.
    - **False merges:** ≥200 multi-observation events, checked for merged different performances, merged early/late sets and merged parent/child listings.
    - **Dates:** sample 100 date conflicts and report how often the selling platform's date was right, by source.
    - Wilson intervals; if a target is missed, classify the errors, change rules/thresholds/features and rerun; log each iteration.
11. **Incremental design.** Keep a registry `(source, source_event_id) → event_id` and the trained model so weekly and daily runs only match new or changed observations against existing events; describe how a rerun works in METHODS.md.

## How to work
- **Start:** short plan and task list; profile; send a check-in with the profile, the blocking pair counts and planned thresholds, and continue without waiting.
- **Ask Waverly only** for a decision that would materially change the output (for example how to treat DJ multi-venue nights, or whether to fetch ticket pages to settle date conflicts). Meanwhile continue with your best default.
- **Check-ins:** after each iteration's audit, a short message with counts and estimated rates.
- **If a turn must end:** use scheduled wake-ups so the work continues.

## Stopping rule
Stop when any one is true: both targets met (point estimates) with upper bounds reported; 4 iterations done; 24 hours since you started.

## When you finish
- **Concise final report:**
  - observations in, unique events out, by kind, source mix, borough and week; multi-source share
  - links by method; pairs decided by rule, link, Splink and Claude
  - parents, children, sibling groups and series found
  - performer keys: count, share linked by URL/ID vs name
  - date and time conflicts: counts by type and by source; per-source reliability
  - audit rates with intervals, labelled as self-estimates
  - fields with the most conflicting values; top LOG items; suggested next steps (best-value selection, venue linkage, performer dataset, weekly runs)
- **Update the docs:** README ("Event deduplication" section), `docs/eventdedupe/*`, the playbook (`docs/playbook/05-event-dedupe.md` in the same layout as the other stage files, this prompt copied verbatim to `docs/playbook/prompts/05-event-dedupe-prompt.md`, new lessons in `lessons-learned.md`, links from `docs/playbook/README.md`), and the Project docs `claude/venue-app-pilot-status.md` and `claude/music-map-playbook.md`.
