# NYC Event Display Info (December 2026) — Build Prompt

You are choosing the **best value of each display field** for every unique event in the deduplicated December 2026 event dataset, from among all the versions of each value that the different sources recorded, and scoring **how confident you are that each event belongs on Waverly's map**. Users of the map will read these values and act on them (go to a show, buy a ticket), so **a blank is better than a wrong value**, above all for date and time. Work largely unsupervised. This follows the venue display-info stage (`docs/playbook/03-display.md`, `docs/display/METHODS.md`); reuse what worked there.

## Background
- **Input:** the event dedupe output in the repo `WaverlyLangston/Music-Map`, described in `docs/playbook/05-event-dedupe.md` and `docs/eventdedupe/` (METHODS, audit, LOG, date_reliability — read the known issues first):
  - `data/eventdedupe/events.parquet`: 6,956 events (6,417 performances, 316 series parents, 80 festival parents, 143 listing-only) with provisional best values, relations (`parent_id`, `same_night_group`, `series_id`), `scope`, `music_evidence_n`, `dj_evidence`, `exclusion_signals`, `date_conflict`, `time_conflict`, `review`, `review_flag`.
  - `data/eventdedupe/event_values_{core,venue,performers,links}.parquet`: every distinct value per event and field (including genres, tags, categories), with sources and observation ids.
  - `data/eventdedupe/links.parquet`, `date_conflicts.parquet`, `performer_keys.parquet`, `relations.parquet`.
  - Raw observations: `data/events/observations/{events,performers,venues}/` (with each source's `music_evidence`, `dj_evidence`, `exclusion_signals`, `genre_raw`, `tags_raw`, `category_raw`). Full descriptions live only in the private repo `WaverlyLangston/Music-Map-private` (`events/`), keyed by the same observation ids.
  - The event-collection scope rules: Project doc `claude/nyc-events-collection-prompt.md` (section "Scope") and `docs/events/METHODS.md`.
- **Leave the inputs alone:** do not modify `data/events/`, `data/eventdedupe/` or the venue stages' data. New code in `musicmap/eventdisplay/`, new data in `data/eventdisplay/`, docs in `docs/eventdisplay/`.

## Decisions already made by Waverly
- **Fields:** event name, performers, event date, event time (start and doors), venue name, event description, ticket purchase link, event information link, price, age policy, and status.
- **Map fit:** every event also gets a **map-fit confidence**: how sure you are that it is an event Waverly wants on the map (rules in "Map fit" below, the same scope as the event collection).
- **Scope:** every unique event in `events.parquet` goes through the same process, whatever its kind or scope (kind, scope and flags are carried through, not used to skip events).
- **Selection:** for each event, choose among all versions of each value from the different sources. Every chosen value gets a confidence, its sources, a method and a reason; it is shown only at or above a calibrated threshold. Below threshold the display field is blank and the value stays stored.
- **Display rule for the app:** an event is displayable only if its **date**, **venue name**, **event name** and **performers** can all be shown with confidence **and** its map-fit class is `fit` or `likely_fit`. Events failing this are kept and flagged (`displayable = false`, with the missing fields or the fit reason listed), not deleted.
- **Date:** if the data are not sufficient to confirm the date, flag the event (`date_unconfirmed = true`); it will not be displayed. No "TBA" values.
- **Event name:** favour a clean title. When the sources agree (or nearly agree) on a title, use that most common version. Do not construct names ("Headliner with Support"); if no title can be shown confidently, leave it blank and the event is not displayable.
- **Description:** do **not** display any description text for now. Using the texts as they are (read inside Actions, from the private repo), pick the **best** and the **second-best** description field for each event and store pointers to both (observation id, source, field, length, hash, quality score, reason). A later stage may generate a short original description from the two.
- **Status:** record status only when it is atypical (cancelled, postponed, rescheduled, moved, sold out, delayed, low tickets). A normal scheduled event has an empty status.
- **Venue:** the venue name comes from the event sources only. Linking events to the venue dataset is a separate later stage.
- **Fetching:** allowed with no extra restrictions beyond the fixed rules below.

## Fixed rules
- **Fetching:** through the `events` workflow: honest User-Agent, ≥2 s per host, blocks never evaded (log them). A light check: load each candidate ticket link and information link once, follow redirects, record status, final URL and the page's JSON-LD `Event` (`name`, `startDate`, `doorTime`, `eventStatus`, `offers` price/availability/url, `performer`, `location.name`, `typicalAgeRange`, `@type` such as `MusicEvent`/`TheaterEvent`/`ComedyEvent`, `genre`), plus visible "sold out / cancelled / postponed / 21+" text. No deeper crawl.
- **Descriptions:** full texts stay in the private repo and are read only inside Actions. Commit to the public repo only pointers, hashes, lengths, scores and parsed signals (e.g. "mentions live band", "vinyl-only DJ", "stand-up comedy") — never description text.
- **Privacy:** never display a private individual's contact details.
- **Compute** runs locally with DuckDB; fetching runs in Actions. Commit to `main` after each stage; committed files under 50 MB.

## Map fit: is this an event for the map?
Same scope as the event collection, now judged per unique event using every source's evidence together.
- **In:** events oriented around **live music, in any amount**, at any kind of place (concerts, club shows, jazz sets, jam sessions, open mics that are music-focused, classical and opera, choirs, music festivals, live-band parties, record-store performances, house shows).
- **Out:** comedy, karaoke, Broadway, plays/theatre and musicals, dueling pianos, trivia. Also clearly non-music listings that slipped through: classes and workshops, talks and screenings, exhibitions and tours, markets, networking/speed-dating, pub crawls, fitness, revues and strip shows, dinner cruises or parties with no music evidence.
- **DJs:** only **vinyl or composer DJs** count (vinyl nights, record-collector sets, producers/composers playing their own music). Other DJ-only events count only if the listing also has live music (a live band, live PA, a named live performer).
- **Grey areas (score, don't guess):** dance performances with live music (Nutcracker with orchestra), music-forward theatre (opera vs musical), drag/cabaret with live singing, skating or dance parties, multi-genre arts nights, NYE packages, worship services with choirs. Decide from the evidence; when it is thin, use `borderline` rather than in or out.
- **Evidence to combine across all linked observations:** each source's `music_evidence`, `dj_evidence` (vinyl / composer / generic / none) and `exclusion_signals`; `scope` from collection; genres, tags and categories; JSON-LD `@type` from the fetched pages; performers (a performer with a music-platform link — Songkick, Dice, RA, Bandcamp, Spotify — is strong music evidence); title and description signals (parsed in Actions); source type (music-only sources such as NYC Jazz Record, nyc-noise, Oh My Rockness, Songkick, JamBase, Resident Advisor weigh toward music; general aggregators such as allevents and Eventbrite need more evidence); venue name type (theatre, comedy club, karaoke bar).
- **Output per event:** `fit_confidence` (0–1), `fit_class` (`fit` ≥ high threshold, `likely_fit`, `borderline`, `unlikely_fit`, `out`), `fit_reasons` (the main signals for and against, ≤200 chars), `fit_signals` (JSON list of {signal, source, direction}), and `fit_category` for out/unlikely events (comedy, karaoke, theatre, musical, trivia, dueling pianos, DJ non-vinyl, class/workshop, talk/screening, exhibition/tour, market, social/networking, fitness, other).
- **Calibration:** set the class thresholds from your in-session judgements so that `fit` events are ≥97% truly in scope and `out` events ≥97% truly out (self-estimated, Wilson intervals).

## What "best" means, field by field
Research current practice briefly (event-data conflation, source-trust scoring, schema.org `Event` as the reference model) and adapt it. Baseline:

1. **Date and time**
   - **Candidates:** every `date`, `start_local`, `doors_local`, `end_local` value, plus fetched JSON-LD `startDate`/`doorTime`.
   - **Prefer:** the selling platform's own event page (fetched, then the platform's collected row) > sources with high measured reliability (`docs/eventdedupe/date_reliability.md`) > agreement across sources > rank.
   - **Rules:** keep doors and show/start as separate fields; treat known placeholder times (Songkick 03:30/06:00/09:00/12:00, exact 00:00) as date-only; after-midnight sets keep the calendar night they belong to and the real clock time; resolve AM/PM swaps with the selling page or venue norms, and log them.
   - **Confirmed date:** the selling page supports it, or two independent sources agree and none disagrees, or one reliable source with no conflict (calibrate). Otherwise `date_unconfirmed = true`. Time is shown only at or above its threshold; otherwise blank (the event can still be displayed on its date).
2. **Event name**
   - **Candidates:** every title variant and the fetched JSON-LD name.
   - **Clean** each variant before comparing: strip "@ Venue", JamBase " - City - Venue - Date", "Tickets", "(18+)", years, date stamps, ticket boilerplate and promoter spam ("#1", "FREE B4 12am w/RSVP"); fix all-caps/all-lowercase, keeping real stylisation; keep a presenter or series prefix only when it identifies the event.
   - **Choose:** the cleaned variant most sources share (exact or near-exact after cleaning); without consensus, the cleanest title from the most trusted source (venue/selling page > curated listings such as DoNYC, Oh My Rockness, NYC Jazz Record, nyc-noise > aggregators). Titles that are only the venue name or generic ("Live Music", "Jam Session") get low confidence.
3. **Performers**
   - **Candidates:** performer rows of all linked observations, grouped by `performer_key`; billing order and roles.
   - **Rules:** ordered list, headliner first; keep names that several sources (or one source with a performer link) agree on; drop names only one weak source lists when two others disagree; OCR flyer names only when another source or the title corroborates them; never noisy-headliner rows (Songkick "Bill Cunliffe @ Mezzrow"); display spelling = the most common well-formed spelling among sources with performer links. Store each performer's key for the later performer dataset.
4. **Venue name**
   - **Candidates:** every venue name value and fetched `location.name`.
   - **Rules:** the venue's own style (as in the venue display stage); room/stage kept as a separate attribute; prefer platform venue pages and curated listings over aggregator text; an address used as a name is replaced only when another source on the same event names the venue. Keep the venue keys (platform ids, BIN) beside it for the later linkage.
5. **Description (not displayed)**
   - **Candidates:** description texts of all linked observations (private repo), subtitles, fetched JSON-LD descriptions.
   - **Score:** information about *this* event (lineup, style, set times, age, price) from the venue/selling page first, then curated listings; penalise boilerplate (text repeated on many events of one source or venue, refund policies, SEO keyword lists, promoter contact blocks), truncation, wrong-event text.
   - **Store:** best and second-best pointers with scores and reasons (second-best preferably from a different source).
6. **Ticket purchase link**
   - **Candidates:** every ticket URL, platform event link and fetched `offers.url`.
   - **Prefer:** the primary seller's event page (venue box office or its platform: Dice, Eventbrite, RA, Ticketmaster, AXS, SeeTickets, Etix, Tixr, Humanitix, Partiful) > the venue's event page with a buy button > aggregator outbound links. Unwrap affiliate redirects; drop tracking parameters.
   - **Reject:** dead links, links whose fetched name/date belong to another event, generic venue ticket homepages, add-on/merch pages. Resellers only when no primary link exists (flag `resale_only`). Free events: an RSVP link if one exists.
7. **Event information link**
   - The one page a user should open for the fullest, most accurate information (may equal the ticket link). Score candidates by: live on fetch; same event (name/date match); completeness (date, start/doors, lineup, description, price, age, venue); source trust (venue's own page > selling platform > curated listing > aggregator); no login wall. Ties → the venue's own page.
8. **Price**
   - **Candidates:** `price_min`, `price_max`, `free`, fetched `offers` prices, price text.
   - **Rules:** confirm across sources; the selling page wins for face value; display a range ("$15–20", "Free", "Free w/ RSVP"); separate advance vs door when sources state it; fees noted if stated; disagreeing values without a selling page → lower confidence; never show a reseller price as face value.
9. **Age policy**
   - **Candidates:** `age_policy` values, fetched `typicalAgeRange`, "21+ / 18+ / all ages" in titles and descriptions (read in Actions; store only the parsed value).
   - **Rules:** confirm across sources; normalise to `all ages`, `18+`, `21+`, `under-21 with guardian`, or the stated variant; a venue's default policy is used only if a source states it for this event.
10. **Status (atypical only)**
    - From fetched `eventStatus`/availability and source text ("[POSTPONED]", "Sold Out", "Cancelled", "Moved to …"). Empty for normal events; when set, keep the source and date seen.

## Output data model
1. **`data/eventdisplay/display_fields.parquet`:** one row per event × field (`name`, `performers`, `date`, `start`, `doors`, `end`, `venue_name`, `room`, `ticket_url`, `info_url`, `price`, `age_policy`, `status`): `event_id`, `field`, `value`, `display_value`, `confidence` (0–1), `show`, `sources`, `obs_ids`, `method` (rule, fetch_confirmed, claude), `reason` (≤200 chars), `alternatives_n`, `agreement` (share of sources supporting the chosen value).
2. **`data/eventdisplay/event_display.parquet`:** one row per event: display values (blank where not shown), per-field confidence, `fit_confidence`, `fit_class`, `fit_category`, `fit_reasons`, relations carried (`parent_id`, `same_night_group`, `series_id`), `event_kind`, `scope`, flags `displayable`, `not_displayable_reasons` (missing fields and/or fit), `missing_fields` (list), `date_unconfirmed`, `needs_review`, `resale_only`, `review_flag`, and `status`.
3. **`data/eventdisplay/map_fit.parquet`:** one row per event: `fit_confidence`, `fit_class`, `fit_category`, `fit_reasons`, `fit_signals`, `method` (rule, model, claude).
4. **`data/eventdisplay/description_choice.parquet`:** `event_id`, best and second-best description pointers (obs id, source, field, length, hash, score, reason). No text.
5. **`data/eventdisplay/link_checks.parquet`:** one row per checked URL: status, final URL, redirect chain, JSON-LD Event fields, availability text, fetched_at.
6. **DuckDB:** `data/eventdisplay/eventdisplay.duckdb` (gitignored) with views `event_map` (displayable events only — what the app reads), `event_missing` (non-displayable events and what they lack) and `event_fit_review` (borderline and unlikely events with their signals). Postgres-portable types.
7. **Docs:** `docs/eventdisplay/METHODS.md`, `audit.md`, `LOG.md` (three lists: Potential issues, Went well, Could be improved; one dated line per item), and `missing.md` (below).

## Missing-data and fit reporting
Write `docs/eventdisplay/missing.md` (also in the final report): for every field, how many events have it shown, stored-but-hidden (below threshold), or missing entirely; the counts of events by **combination of missing fields** (e.g. "missing performers only", "missing time and price", "missing date + venue"), sorted by frequency; map-fit counts by class and by out-category; displayable vs not displayable, and why (missing fields, fit, or both); all broken down by event kind, source mix (single/multi-source and first source), borough and week.

## Review and audit
- **In-session review:** before calibrating, judge a stratified sample of ~300 hard cases yourself: date/time conflicts, AM/PM and placeholder times, title variants without consensus, performer lists that disagree, multiple ticket links, conflicting prices or age policies, description choices, same-source double listings. Separately judge ~300 events for **map fit** (stratified by collection `scope`, `dj_evidence`, exclusion signals and source type, grey areas over-sampled) as in / out / borderline with a reason. Use the judgements to set the confidence models and the per-field and fit thresholds.
- **Audit:** a fresh stratified random sample of ≥300 events (by kind, source mix, borough, week, single vs multi-source, fit class); for each shown field judge correct / wrong / unclear against all stored values and the fetched pages; judge map fit (is a `fit`/`likely_fit` event really in scope; is an `out` event really out); check that `date_unconfirmed` events really lack a confirmable date; check description choices (best really better than second-best). Report coverage per field (not a target).
- **Targets:** shown values correct ≥97% per field with the Wilson 95% lower bound ≥93%; **date** and **time** ≥99% with lower bound ≥96%; **map fit:** displayable events (`fit` + `likely_fit`) truly in scope ≥97% with lower bound ≥93%, and report how many in-scope events were classed `unlikely_fit`/`out` (missed). Unclear counts as wrong.
- **If a target is missed:** classify errors, adjust, rerun. Stop after 3 iterations or 12 hours. All rates are self-estimates.
- **Vetting sheet:** finish with a Sheet of ~100 events (multi-source, flagged and borderline-fit first) showing each display value next to its top alternatives and the links, plus the fit class and reasons, with a correct/wrong/unclear dropdown per field and an in/out/borderline dropdown for fit.

## How to work
- **Start:** short plan and task list; profile all events: per field, how many have 0, 1 or several candidate values and how often they disagree; the distribution of collection `scope`, `dj_evidence` and exclusion signals. Send that as a check-in and continue.
- **Ask Waverly only** when a decision would materially change what users see (for example a grey-area category that affects many events); meanwhile continue with your best default.
- **Check-ins:** after the link check and after each audit, with counts and estimated rates.
- **If a turn must end:** use scheduled wake-ups so the work continues.

## When you finish
- **Concise final report:** events by kind; displayable vs not and the main reasons; map fit by class and out-category, with the grey areas that need Waverly's call; per field: coverage shown/hidden/missing, confidence distribution, agreement, main sources of chosen values; the top missing-field combinations; link check results (live, redirected, dead, other event, blocked); atypical statuses found; date conflicts resolved vs flagged `date_unconfirmed`; audit precision with intervals (self-estimates); top LOG items; vetting-sheet link; next steps (generated descriptions from the best two texts, venue linkage, performer dataset, weekly runs).
- **Update the docs:** README ("Event display info" section), `docs/eventdisplay/*`, the playbook (`docs/playbook/06-event-display.md`, this prompt verbatim in `docs/playbook/prompts/06-event-display-prompt.md`, lessons in `lessons-learned.md`, links from `docs/playbook/README.md`), and the Project docs `claude/venue-app-pilot-status.md` and `claude/music-map-playbook.md`.
