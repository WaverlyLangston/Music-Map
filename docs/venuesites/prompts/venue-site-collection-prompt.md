# Prompt: venue website collectors (authoritative event data from venues' own sites)

Read `claude/music-map-playbook.md`, the three venue/event/linking run records, then in `WaverlyLangston/Music-Map`
the README ("How to run"), `docs/sources.md`, `docs/venues/`, `docs/events/` (incl. `music-scope.md`, `lessons-learned.md`)
and `docs/linking/`. Build a new process, **venue sites**: an authoritative registry of where each venue publishes its
events, and collectors that pull December 2026 events from venue websites and calendars, accurate enough to rank as
highly authoritative in event dedupe and linking. Goal for this round: **20 venues accepted** (bar below).

## Permissions and limits
- You can push to both repos, add and run GitHub Actions workflows, and run the existing pipelines. No need to ask.
- Production collection runs in Actions only. For **development** (inspecting a site, its network calls, its embeds)
  you may use my browser (built-in browser preferred). Never sign in, enter credentials, create accounts, or solve or
  bypass CAPTCHAs or bot checks. Respect robots.txt and crawl-delay as in `docs/venues/lessons-learned.md`.
- Free tools only. Public fields only in `Music-Map`; descriptions, bios and raw HTML go to `Music-Map-private`.
- Window: **December 2026 only** (dates in config, not hard-coded across files). Sites drop past shows; collect what
  remains and note what couldn't be checked. No refresh schedule — runs on command like every other process.
- No summaries of descriptions yet; store the text as published.

## Stage 1 — Venue source registry (all venues, built from existing data first)
Long table `data/venuesites/registry.parquet` (+ CSV), one row per venue × URL:
- `venue_id`, `venue_name`, `name_flag` (`shown` = the display name; `best_affiliated` = most-affiliated name so far
  where no display name passes, flagged)
- `url`, `url_role` (`venue_calendar` — where the bulk of events live; `venue_website`; `third_party_listing` — a Dice,
  TicketWeb, Eventbrite, SeeTickets, etc. page or embed confirmed as this venue's; `social` reserved for later),
  `platform` (fingerprint), `confidence`, `evidence` (e.g. "embedded on venue site", "linked from venue site",
  "event-source venue id"), `first_seen`, `last_checked`, `status` (ok / blocked / no calendar / needs browser).
- A third-party page embedded in or linked from the venue's own site is high confidence. Track how often it duplicates
  the vendor-API work later, and the time it costs, so we can drop it if it becomes redundant.
- Seed it cheaply from what we have (venue websites in venue display/dedupe, event-source venue ids, ticket links in
  deduped events) for all music candidates. Fetch-based discovery (finding the calendar page, embeds, platform) only
  for the ranked venues below. My overrides: `data/curated/venue_sources.csv` (same format as other curated files;
  always wins).

## Stage 2 — Priority ranking
Score each venue (music candidates and core venues, **including unlinked venue names on the event side**):
- **Volume:** all deduped December events attributed to the venue (linked, or on the unmatched/closed reviews by name),
  plus an **expected-busy boost** for venues likely to be busy but under-listed (music evidence count, venue type,
  number of independent event sources naming it, known daily-show rooms). Keep the boost modest and documented.
- **Coverage gap**, weighted in this order: date/time, price, performer names, ticket link, event name, event
  description, performer description, performer links, then the rest.
- Priority = volume × gap. Send me the top 30 with a one-line reason each, then start on the top 20; I may swap some.
  If a venue fails (blocked from Actions, no usable calendar, bot wall), record why and take the next one in rank.

## Stage 3 — Extraction framework (`musicmap/venuesite/`), cheapest tier first
1. **Generic structured data:** schema.org Event JSON-LD / microdata extractor.
2. **Platform adapters:** WordPress (e.g. The Events Calendar REST API), Squarespace, Wix, Google Calendar embeds, and
   ticket widgets (Dice, SeeTickets, TicketWeb, Etix, Prekindle, Tixr, OpenDate, VenuePilot, Eventbrite, …). Prefer
   the JSON endpoint behind a page to parsing its HTML.
3. **Per-venue config:** `config/venuesites/<venue_id>.yaml` (URLs, platform, selectors, pagination, detail-page
   rules) read by a shared parser.
4. **Bespoke code:** last resort, small, with a fixture test.
Each venue gets the lowest tier that passes acceptance. Add a platform adapter as soon as two venues share a platform.

## Fields (one observation per event per source page)
In priority order, each with its raw text alongside the parsed value:
- date, show time, doors time, end time (America/New_York; starts before 6 am belong to the previous night)
- price: min/max, advance vs door, free, currency, raw text
- performers in listed order with role (headliner / support / opener / unknown) — never split names from titles alone
- ticket purchase URL; event page URL
- event name; event description (private)
- performer descriptions (private) and performer links (website, Bandcamp, Spotify, YouTube, socials)
- age restriction; room (for multi-room venues); status (cancelled, postponed, sold out)
- provenance: `venue_id`, source URL, `url_role`, tier, adapter/config version, fetched_at
Write a short data contract in `docs/venuesites/data-contract.md` before collecting.

## Efficiency
- List/calendar pages first; detail pages only for fields the list lacks. Cache raw responses in `Music-Map-private`
  so parsers can be rerun without refetching; cached pages become regression fixtures.
- Plain HTTP where possible; headless rendering (Playwright in Actions) only for venues that need it.
- Record requests, bytes and seconds per venue per run.
- Health checks each run: event count drop, empty required fields, platform fingerprint change → flag the venue.

## Acceptance (per venue)
Checked by an agent that did not build that venue's collector, against the live rendered page:
- **Recall** ≥98% of December events visible on the site captured.
- **Field precision** ≥97% for date/time, price, performers (names and order), ticket link and event name; a field the
  site doesn't show counts as correctly absent.
- **Stable** across two independent runs.
- Report each as a self-estimate with a confidence interval, as in the other pipelines.
Then build a **vetting sheet** (artifact, like the earlier ones): ~10 events per accepted venue showing the site
values next to a link to the source page, for me to label. Document how labels are read back.

## Stage 4 — Integration
- Emit observations to the event pipeline as source `venue_site` (sub-source per venue), ranked **below my curated
  facts and above every other source**. Add the venue id as a strong linking signal; use the room field for umbrella
  venues (e.g. Smalls / Mezzrow).
- Rerun event dedupe, display and linking. Report: events added, fields filled (by field, in the priority order above),
  conflicts where the venue site disagrees with aggregators (with examples), and map-point changes.

## Agents
Keep the main chat lean: decisions and results only. Background subagents for discovery and collector building
(batches of venues); a separate checker agent for acceptance; reuse adapters across agents rather than duplicating.

## Deliverables
- Code `musicmap/venuesite/`, configs `config/venuesites/`, run script `scripts/run_venuesites.sh`, a workflow for
  Actions runs, tests with fixtures.
- Data `data/venuesites/` (registry, observations, per-venue status table).
- Docs `docs/venuesites/`: README, playbook (how to add a venue), `platforms.md` (fingerprints and adapters),
  `data-contract.md`, `lessons-learned.md`, `open-decisions.md`, `prompts/` (this prompt); a row in the repo README's
  "How to run" table; rows in `docs/sources.md`.
- Project doc `claude/venue-site-record.md` (outcome, per-venue status, versions, what waits on me) and a process
  row in `claude/music-map-playbook.md`.
- Before the chat gets long, update this prompt file with new decisions so a fresh chat can continue.
- End with a short report: accepted venues and their tiers, failures and why, coverage gains, the vetting sheet link.
