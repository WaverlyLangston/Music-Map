# NYC Event–Venue Linking and Map Points (December 2026) — Build Prompt

You are linking each **confirmed, displayable December 2026 event** to **one confirmed venue** in the venue dataset, then giving that event a point on the NYC map. This is not the final visual. It builds the clean, combined dataset that the map will read later. **Accuracy comes before coverage**: an event with no point is far better than an event pinned to the wrong venue. Map only links you are very highly confident in, put everything else on a review list, and see how many good matches this yields before trying looser options. Work largely unsupervised. Reuse what worked in the venue dedupe, event dedupe and performer ledger.

## Background
- **Repo:** `WaverlyLangston/Music-Map`. Playbook index: `docs/playbook/README.md` (venues `docs/playbook/venues/`, events `docs/playbook/events/`, performers `docs/playbook/performers/`). Read each pipeline's `lessons-learned.md` and `open-decisions.md` first.
- **Event input** (`docs/eventdisplay/`, `docs/eventdedupe/`):
  - `data/eventdisplay/event_display.parquet`: use only rows with `displayable = true` (1,332 events as of commit `2e97035`). Carry `event_kind`, `parent_id`, `same_night_group`, `series_id` and the display values.
  - `data/eventdisplay/display_fields.parquet` (`venue_name`, `room`) and `data/eventdedupe/event_values_venue.parquet`: every venue name, address, platform venue id, venue URL, BIN and geocode recorded for each event, with sources and observation ids.
  - Raw venue rows from events: `data/events/observations/venues/`.
- **Venue input** (`docs/dedupe/`, `docs/display/`):
  - The venue dedupe output in `data/dedupe/` (215,735 venues; 30.4k music candidates; `venue_values.parquet` holds every value with its sources; `links.parquet` maps observations to venues, including any listing-source venue ids collected by both pipelines).
  - The venue display output in `data/display/`: best name, address and pin, phone and website per venue, with `show` flags and confidence, plus the 1,499 venues flagged possibly closed.
- **Leave the inputs alone:** do not modify `data/events/`, `data/eventdedupe/`, `data/eventdisplay/`, `data/collect/`, `data/dedupe/` or `data/display/`, except through the address fix below. New code in `musicmap/linking/`, new data in `data/linking/`, docs in `docs/linking/`, playbook in `docs/playbook/linking/`.

## Decisions already made by Waverly
- **Events in scope:** only displayable events. **Map individual performances only**, including children of series and festivals. Series and festival parents get no point; their children carry `parent_id`. Listing-only and non-displayable events are skipped.
- **Venues in scope:** only venues that are music candidates, have a confidently shown name **and** a confidently shown address and pin, and are not flagged possibly closed. A strong match to a venue outside this set is not mapped; it goes on the review list with that reason. Start strict and report how many events this yields before suggesting any loosening.
- **Match rule (all required to map):**
  1. **At least two independent signals agree** (see "Signals"). The venue name, once normalized, counts as one signal at most.
  2. **The match is unique:** no other eligible venue comes close (calibrate a minimum score margin; ties or near-ties → review list).
  3. **Distance check (flag, don't block):** if the event's own geocode and the venue's pin are more than about 75 m apart, or either is missing, still map the event when rules 1 and 2 hold, but set `distance_flag` and give the reason.
- **Point location:** the event's point is the venue's display pin. One business is one venue (rooms are attributes): the event's room or stage is kept as an attribute, not a separate point.
- **Unmatched events:** every displayable performance without a point goes on a review list with its most likely venue match(es), if any, and the reason it was not mapped.
- **Accuracy target:** accuracy first (targets under "Audit").
- **Accepted suggestions:** fix the venue dedupe address bug before linking; keep a reusable link ledger; strict rules before scores; GeoParquet/GeoJSON output plus a plain check map; add this as a fourth pipeline in the playbook with a run record in the Project.

## Step 0: fix the address normalization bug first
- `musicmap/dedupe/norm.py`: the unit regex (`UNIT_RX`) has no word boundary, so "Steinway St" becomes "st" and "Flatbush Ave" becomes "ave" (`docs/playbook/venues/lessons-learned.md`, first "fix first" item). Fix it, add tests to `tests/` (street suffixes, real units such as "Apt 2", "Fl 3", "#4B", "Ste 200").
- **Measure the impact** before rebuilding anything: how many venue and event address keys change, and how many music candidates are affected.
- **If the impact is material** (it may affect clustering or display), rerun the venue dedupe and display stages with the fix. **Keep venue ids stable:** write `data/linking/venue_id_crosswalk.parquet` (old id → new id, with split/merge flags) and check that display values for unchanged venues did not move. Send a check-in with the impact numbers before a full rerun; continue with your best default if there is no reply.
- If the impact is small, apply the fixed normalizer inside the linking stage and log the decision.

## Signals
Normalize first: venue names (case, punctuation, "the", "NYC", "Brooklyn", "bar/lounge/club" suffixes kept as a weak feature, "&"/"and", stylisation), addresses (fixed normalizer, USPS suffixes, house-number ranges, ordinal streets), URLs (domain plus path, `www`, tracking parameters, redirects from the venue site check), phones (E.164).

**Identity signals** (two independent ones are required):
- **Name:** exact or near-exact normalized name, or a known alias in `venue_values.parquet`. Generic names ("Studio", "The Loft", "Rooftop") are weak and must not be the deciding signal.
- **Location:** same BIN, or same normalized house number and street. BIN and address derived from the same geocode count as **one** location signal, not two.
- **Platform venue id:** the same source venue id (DoNYC, Songkick, Dice, RA, Eventbrite, Bandsintown and others) appears on the event side and in the venue's linked observations.
- **Website:** the same venue domain (or exact path for multi-tenant hosts such as nypl.org, nycgovparks.org, eventbrite.com, linktr.ee; a host match alone is not identity there). Lapsed domains that only keep the brand in the title are weak.
- **Phone:** the same number, not a ticketing or promoter number shared across venues.
- **Ledger:** a confirmed entry in the link ledger from an earlier run (counts as one signal, never on its own).

Independence: two signals are independent only if they came from different underlying facts (for example the name from one source and the platform venue id, not a name and a geocode that one source derived from that same name).

**Hard constraints (cannot-link, checked before any score):**
- One event links to at most one venue.
- The event's stated borough or ZIP contradicts the venue's address (unless one side is clearly a geocoding error; then review list, not mapped).
- The venue is outside the eligible set (not mapped; review list).
- Siblings in one `same_night_group` and children of one series must point to the same venue unless the sources say the venue moved; any disagreement → those events go to review.
- Different businesses sharing a building (same BIN) are only distinguished by name, website, platform id or phone, never by location alone.

**Scoring:** after the hard constraints, score remaining candidate pairs (rules first; a simple model such as Splink or logistic scoring calibrated on your in-session judgements, as in the dedupe stages). Record the score, the margin over the next candidate and each signal.

## Link ledger (reusable for later months)
`data/linking/venue_link_ledger.parquet`: one row per **event-side venue key** (source + source venue id, or else the normalized name + normalized address + source) → `venue_id`, `status` (`confirmed`, `rejected`, `review`), `confidence`, signals, method (`rule`, `model`, `claude`), first and last seen, event count, notes. Keep rejections too, so a wrong pairing is never proposed again. Future runs reuse confirmed keys and match only new ones; a ledger entry still needs a second independent signal on each new event.

## Validation and in-session review
- **Profile first:** of the displayable performances, how many have a platform venue id, address, BIN, geocode, venue URL; how many eligible venues share each normalized name; candidate counts per event.
- **In-session review:** before setting thresholds, judge yourself a stratified sample of ~300 hard pairs: same name at different addresses, shared buildings, generic names, venues with rooms, renamed or moved venues, events whose geocode is far from the pin, near-tie candidates, ineligible-venue matches. Use the judgements to set the score threshold and margin.
- **Light fetching is allowed** for verification only (through Actions, honest User-Agent, ≥2 s per host, robots honoured, blocks logged, never evaded): an event's ticket/info page `location` JSON-LD and a venue's homepage or contact page address, for flagged, review and audit cases. No crawling.

## Output data model
1. **`data/linking/event_points.parquet`** (GeoParquet, EPSG:4326) and **`data/linking/event_points.geojson`**: one row per mapped performance: `event_id`, `venue_id`, `geometry` (venue display pin), `lat`, `lon`, event display values (name, date, start, doors, performers, ticket/info links, price, age, status), venue display values (name, address, website), `room`, `parent_id`, `same_night_group`, `series_id`, `borough`, `zcta`, `match_confidence`, `match_margin`, `signals` (JSON list of {signal, event_value, venue_value, source}), `method`, `distance_m` (event geocode to pin), `distance_flag`, `flags`, `reason` (≤200 chars).
2. **`data/linking/review_unmatched.parquet`** and a readable **`docs/linking/review_unmatched.md`**: one row per displayable performance without a point: event id, display name, date, event-side venue name/address/ids, `unmatched_reason` (`no_candidate`, `one_signal_only`, `ambiguous`, `venue_ineligible` with which test failed, `constraint_conflict`, `sibling_disagreement`), the top 1–3 candidate venues with venue id, name, address, eligibility, score, margin, signals and distance. Also a grouped view: **event-side venues that recur across unmatched events** (likely venues missing from or weak in the venue dataset, often DIY spaces), sorted by event count.
3. **`data/linking/pair_decisions.parquet`:** every scored pair with its decision (match, nonmatch, review), constraint hits and method.
4. **`data/linking/venue_link_ledger.parquet`** (above) and, if needed, `venue_id_crosswalk.parquet`.
5. **DuckDB:** `data/linking/linking.duckdb` (gitignored) with views `map_points` (what the map reads), `unmatched_review`, `flagged_points` (distance or other flags). Postgres-portable types.
6. **Check map:** a plain, single-page HTML map (Leaflet or MapLibre, free tiles) of all points, coloured by flag (clean / distance flag / other flag), with a popup showing the event, venue, signals and distance, plus a toggle layer for the top candidate of each unmatched event. Publish it as an artifact for checking outliers. It is not the Dusk design.
7. **Docs:** `docs/linking/METHODS.md`, `audit.md`, `LOG.md` (three lists: Potential issues, Went well, Could be improved; one dated line per item).

## Audit
- **Fresh stratified random sample** of ≥300 mapped events (by borough, week, venue type, number of signals, single vs multi-source event, flagged vs clean; flagged over-sampled and reweighted). Keep the audit sample out of the in-session review and threshold setting.
- For each event judge: **right venue** (correct / wrong / unclear) against all stored values and fetched pages, and **right place** (is the pin at that venue's actual location, checked against the event's selling page, the venue's own site, or the event geocode). Unclear counts as wrong.
- Also judge a sample of ~100 unmatched events: how many had a correct top candidate that the rule held back (report it; this is the price of accuracy, not an error).
- **Targets:** right venue ≥99% with Wilson 95% lower bound ≥97%; right place ≥98% with lower bound ≥95% (venue addresses audited at 92.9% in the display stage, so check this carefully and log venue display errors you find for that pipeline). Report coverage (mapped share of displayable performances) as a result, not a target.
- **If a target is missed:** classify errors, tighten rules or thresholds, rerun. Stop after 3 iterations or 10 hours. All rates are self-estimates.
- **Vetting sheet:** finish with a Sheet of ~100 rows (flagged points and close margins first, plus a few unmatched events with their top candidate) showing event venue values beside venue values, signals, distance and links, with a correct/wrong/unclear dropdown for venue and for place.

## How to work
- **Start:** short plan and task list; Step 0 impact numbers and the profile as a first check-in; then continue.
- **Ask Waverly only** when a decision would materially change what users see (for example loosening venue eligibility, or a large group of events at one ineligible venue); meanwhile continue with the strict default.
- **Check-ins:** after Step 0, after the first full match pass (mapped / review counts by reason), and after each audit.
- **Compute** runs locally with DuckDB; fetching runs in Actions. Commit to `main` after each stage; committed files under 50 MB.
- **If a turn must end:** use scheduled wake-ups so the work continues.

## When you finish
- **Concise final report:** displayable performances in scope; mapped vs unmatched, with unmatched by reason; how many failed only on venue eligibility (and which test); distance flags and what caused them; signals used (most common combinations); ledger size (confirmed, rejected, review); the recurring unmatched venues worth adding or fixing; Step 0 impact; audit precision with intervals (self-estimates); top LOG items; check-map and vetting-sheet links; options to raise coverage without losing accuracy (for Waverly to choose).
- **Update the docs:** README ("Event–venue linking" section), `docs/linking/*`, the new playbook folder `docs/playbook/linking/` (README with run order and commands, stage file, `lessons-learned.md`, `open-decisions.md`, this prompt verbatim in `prompts/`), the playbook index `docs/playbook/README.md`, the venue lessons (address fix done, venue display errors found), and the Project docs: a new run record `claude/event-venue-linking-record.md`, plus `claude/venue-app-pilot-status.md` and `claude/music-map-playbook.md`.
