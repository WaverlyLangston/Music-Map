# Event display info — methods

Input (read-only): the event dedupe output `data/eventdedupe/` (6,956 events, every value with provenance), the raw
observations `data/events/observations/`, and — inside Actions only — full description texts in the private repo
`WaverlyLangston/Music-Map-private` (`events/descriptions/`). Code `musicmap/eventdisplay/`, data
`data/eventdisplay/`, docs here. All quality numbers are **self-estimates** (Claude built the pipeline, labelled
the review samples and judged the audits).

## Decisions taken as given (Waverly)

- Fields: event name, performers, date, start and doors, venue name, ticket link, information link, price, age policy,
  status (atypical only). End time and room are also scored and stored.
- Display rule: an event is displayable only if **date, venue name, event name and performers** are all shown with
  confidence **and** its map-fit class is `fit` or `likely_fit`. Others are kept and flagged, never deleted.
- Since 2026-12-16 a missing name or missing performers can be stood in for (rules ES10–ES12); `name_basis` and
  `performers_basis` say which rule was used.
- Unconfirmed dates → `date_unconfirmed = true`, never displayed, no "TBA". No constructed event names (except the lineup, ES10).
- No description text displayed or committed; best and second-best description pointers stored.
- Venue name from the event sources only (venue linkage is a later stage).
- Map fit uses the collection scope: live music in any amount; out = comedy, karaoke, Broadway/plays/musicals,
  dueling pianos, trivia and clearly non-music listings; DJs only if vinyl / composer or with live music.

## Added by Claude (defaults, flagged in the report)

- **Outside NYC is `out`** (`fit_category = "outside NYC"`, 201 events): the collection let in Berlin, Turin, New
  Jersey, Long Island and Hudson Valley events (DoNYC "in Montclair", Dice city pages, coordinates). The map is NYC-only.
- **DJ-led club nights** (RA listings, b2b / open decks / "all night", club genres) count as out unless the listing
  also shows vinyl, composer/live-PA or live-band evidence — the collection rule applied per event.
- **Karaoke, dueling pianos and trivia are always out**, even with a live band ("Live Band Country Karaoke").

## Research notes (adapted)

- **schema.org `Event`** as the reference model: `startDate`/`doorTime` kept apart, `eventStatus` and
  `offers.availability` for status, `offers.price` for face value, `typicalAgeRange`, `performer`, `location.name`.
- **Truth discovery / source-trust conflation** (as in the venue display stage, after POI conflation practice):
  per field, each distinct value is supported by the trust of the distinct sources that report it; confidence
  `(1 − e^(−k·support)) · (0.45 + 0.55 · support / (support + rival))` rises with support and falls with a rival.
- **Measured source reliability** for clocks (`docs/events/2-dedupe/date-reliability.md`): a source's start time counts
  with its measured within-30-minute agreement with the selling page (DoNYC 0.96, Songkick 0.95, Oh My Rockness 0.92,
  NYC Jazz Record 0.88); several sources combine as `1 − Π(1 − r)`; the selling page counts 0.995.
- **Logistic map-fit model on judged labels**, with hand-set starting weights, refit on Claude's in-session labels
  (310 + the first two audits = 760 labelled events), thresholds read off 5-fold CV predictions.

## Pipeline

1. **Targets (`targets.py`)**: every ticket and source URL of every event (affiliate wrappers unwrapped, tracking
   stripped, PDFs and social links skipped) → 11,628 URLs on 181 hosts, hosts packed into 12 shards.
2. **Link check (Actions `eventdisplay` workflow, `actions.py linkcheck@i/12`)**: one GET per URL with redirects,
   honest User-Agent, ≥2 s per host, hosts interleaved. Records status, final URL, redirect chain, `<title>`,
   `og:title`, up to 10 JSON-LD `Event` nodes (name, start/door/end, eventStatus, availability, price range, offer URL,
   performers, location name, age range, @type, genre, description length/hash/features — no text) and status/age
   words in the visible text. A host that blocks 25 times is skipped for the rest of the run (logged, never evaded).
3. **Description features (Actions, `actions.py descscore`)**: reads the private descriptions (+ public subtitles) and
   writes per text: length, hash, how often the same text repeats in that source, share of boilerplate sentences
   (sentences ≥40 chars seen ≥5 times in the source), refund/SEO/contact boilerplate count, truncation, set-time /
   price / age mentions, parsed age, status words, how many of the listed acts and title words it names, other-date
   mentions, and fit signals (live band, vinyl DJ, stand-up, karaoke, workshop …). Only these are committed.
4. **Build (`build.py`)**, per event, from its member observations and the matched fetched pages:
   - **Matching fetched pages to the event**: the JSON-LD node with the best name/performer similarity, on the
     event's night (UTC/offset times converted to New York; starts before 6 am belong to the previous night).
     Verdicts: same / same name other date / other event / ambiguous / no JSON-LD.
   - **Name**: each title variant cleaned (JamBase "– City – Venue – Date" tails, "@ Venue", age tags, "Tickets",
     dates, years, clock times, promoter spam; all-caps/all-lowercase → title case with acronyms kept). Variants that
     are equal, near-equal or one a prefix of the other form one group ("X Quartet" ⊂ "X Quartet with …"); the group
     with most trusted-source support wins and its **shortest** variant is shown. Songkick titles whose headliner no
     other source mentions are ignored (noisy "Bill Cunliffe @ Mezzrow" rows). Generic or venue-only titles
     ("Live Music", "Jam Session", "$50+") ×0.45.
   - **Performers**: performer keys from dedupe; names cleaned (RA "(2)" / "(US)" suffixes, "(album release)", trailing
     venue names, "w/" fragments); comma lists split; support = trust of distinct sources + 0.4 for a performer link;
     flyer-OCR-only names 0.25 unless the title or a second source corroborates; names split from a title that carry
     event wording (jam, recital, show, festival, holiday, presents …) ×0.2; a Songkick-only name other sources omit
     ×0.2; fragments contained in another listed name dropped; order = position in the (non-Songkick) titles, then
     billing. Lineup titles ("A, B // C • D") add the missing names at 0.75 when at least one part is a confirmed act.
     If no performer rows exist, a clean title that equals a known act elsewhere in the dataset is used (0.82 linked,
     0.66 name only). Field confidence = the headliner's.
   - **Date**: selling page confirms → 0.995; ≥2 sources agree, none disagree → 0.99; one reliable source → 0.97;
     any disagreement, a dedupe date conflict, or a selling page showing another date → ≤0.5 and `date_unconfirmed`.
   - **Start** (rules T1–T7, [docs/rules.md](../../rules.md), since 2026-12-07): the ticket seller's time; else a
     time two or more independent sources give with none contradicting; else a time one source gives with none
     contradicting. Any disagreement → no time, `time_conflict`, listed in `review/time_price_conflicts.csv`. AM/PM
     and UTC twins merge first; exact 00:00 and Songkick 03:30/06:00/09:00/12:00 are date-only; a jazz calendar's later
     sets are not a disagreement and are kept as `times_text`. Columns `start_rule` (seller / agree / single /
     conflict) and `times_text` in `event_display.parquet`.
   - **Doors / end**: the selling page wins; >30 min conflicts lower confidence; doors later than start or more than
     4 h before it are treated as placeholders.
   - **Venue name**: cleaned (city suffixes, legal suffixes, casing), prefix-merged ("Sugar Mouse NYC" ~ "Sugar
     Mouse"), fetched `location.name` added; address-as-name replaced only by another source's name; TBA / secret /
     borough-only "venues" ×0.3. Room is kept apart when a source states it.
   - **Ticket link**: primary sellers (Dice, Eventbrite, RA, Ticketmaster, AXS, SeeTickets, Etix, Tixr, Humanitix,
     Partiful, TicketWeb, VenuePilot, KYD …) 1.0 > venue box office 0.8–0.9 > aggregator 0.4 > resale 0.25; × page
     alive (live 1, redirected 0.95, blocked 0.8, dead 0) × same-event (same 1, no JSON-LD 0.9, blocked 0.95, other
     event 0); generic calendar pages and add-on/merch paths penalised; `offers.url` of matched pages added.
   - **Info link**: alive × same-event × completeness of the page's JSON-LD (start, doors, performers, location, price,
     age, description) × trust (venue's own site 1.0 > seller 0.9 > other 0.85 > aggregator 0.7).
   - **Price** (rules P1–P6, since 2026-12-07): price text is turned into numbers at collection
     (`musicmap/events/price.py`). Same order as start: sellers' prices; else the other sources when they all agree
     (equal within $1, or a range that includes the other value → the range is shown); "free" shows "Free" (a seller's
     price beats it); any disagreement → no price, `price_conflict`, on the review list. Column `price_rule`.
     Display "$15", "$15–20", "$15+", "$15 adv / $20 door", "Free", "Free w/ RSVP".
   - **Age**: source fields, title tags, parsed description age (×0.7), fetched `typicalAgeRange`, and age words on a
     single-event selling page; normalised to all ages / 16+ / 18+ / 21+ / stated variant.
   - **Status**: atypical only, from source status fields, title tags and fetched `eventStatus`/availability;
     "low tickets" only from selling pages; a live selling page that now shows a normal sale cuts older flags to 35 %.
     Stored with the date seen.
5. **Map fit (`fit.py`)**: 39 features per event (music-only sources, DoNYC music section, performers with music-
   platform links, multi-act bills, genres and categories, live / band / concert wording, vinyl / composer evidence,
   DJ wording, RA club listing, club genres, party/NYE titles, podcast/talk wording, exclusion signals, theatre-district
   venues, the venue's share of curated-music and of DJ/club listings across the dataset, fetched @type, general-
   aggregator-only, single bare act from Songkick-style feeds …) → logistic model → class thresholds. Hard rules:
   outside NYC → out; karaoke / dueling pianos / trivia → ≤0.04; stand-up comedy → ≤0.3 (≤0.6 with live-band wording).
6. **Descriptions (`write_desc_choice`)**: score = 0.35·trust + 0.25·length + names the acts + title words + set
   time/price/age − boilerplate share − repeated text − truncation − other-date mentions − listing templates
   (DoNYC/Songkick "X at Venue …"). Second-best prefers a different source and a different text.
7. **Report (`report.py`)**: DuckDB `data/eventdisplay/eventdisplay.duckdb` (gitignored) with tables and the views
   `event_map` (displayable events — what the app reads), `event_missing`, `event_fit_review`; `missing.md`.

## Scope rules (v2, 2026-12-03)
Map fit applies the numbered scope rules of `docs/events/music-scope.md` (code: `musicmap/eventscope.py`) on
top of the fitted model: M7 outside NYC → out; M2 karaoke, dueling pianos, trivia → out; M5 DJ events without vinyl,
composer or live evidence (live wording, a performer with a music-platform link, a page typed MusicEvent) → out;
M3 comedy capped below likely_fit; M8 grey areas (Nutcracker/ballet, opera, Lessons & Carols, drag/cabaret,
piano-bar singalongs — by title, venue names removed) lowered from fit/likely_fit to borderline. v1 (the audited run)
had M7 and a softer M2 only; v2 changed 43 classes and no displayable events.

## Calibration

- **Fields** (`review/thresholds.json`), from ~300 judged hard cases (`review/field_labels.csv`: 272 correct, 19
  wrong, 9 unclear — the wrong ones led to fixes) and the audits: name 0.70, performers 0.70 (each act 0.60), date 0.90,
  start 0.95, doors 0.95, end 0.97, venue 0.72, ticket 0.70, info 0.70, price 0.85, age 0.80, status 0.80. With these,
  a single NYC Jazz Record clock time (0.88) or a single aggregator page time (0.90) stays hidden.
- **Map fit** (`review/fit_model.json`): logistic regression (C 0.8, borderline labels weight 0.6 as "not in") on the
  310 fit labels + audits 1–2 (760 events); thresholds from CV: `fit` ≥0.95 (CV in-rate ≥98.5%), `likely_fit` ≥0.86
  (≥97%), `borderline` ≥0.45, `unlikely_fit` ≥0.05 (below: CV out-rate ≥97%).

## Rebuild

```bash
python -m musicmap.eventdisplay.targets                # link targets (commit, then trigger Actions)
# Actions: triggers/eventdisplay.txt = "linkcheck@0/12 … linkcheck@11/12 descscore"
python -m musicmap.eventdisplay.build                  # ~3 min
python -m musicmap.eventdisplay.calibrate fit && python -m musicmap.eventdisplay.build   # after new fit labels
python -m musicmap.eventdisplay.report                 # DuckDB views + missing.md
python -m musicmap.eventdisplay.audit sample <k> ; … show <k> i0 i1 ; … rates <k>
```

Weekly runs: rebuild after each event dedupe; the link check only needs URLs not checked in the last 7 days
(`link_checks/` parts are append-friendly). Thresholds and the fit model are reused; re-audit when a source is added.
