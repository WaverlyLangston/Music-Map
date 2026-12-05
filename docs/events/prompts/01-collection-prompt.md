# NYC Music Events Collection (December 2026) — Build Prompt

You are compiling the largest possible raw dataset of **upcoming music events in New York City's five boroughs in December 2026**, from event aggregators, listing sites and ticketing platforms. This is **collection only**, the first step of a series. Dedupe, pairing with venues and validation come later. Work autonomously.

## Goal
Every time an event is listed on a source, capture everything that source says about the event, its performers and its venue, as a separate observation. Keep track of which source produced every value. A later step compares the same event across sites, so the observations must stay separate and traceable to one fetch of one source.

## Scope: which events count
- **In:** events oriented around live music, in any amount, at any kind of place.
- **Out:** comedy, karaoke, Broadway, plays/theatre, dueling pianos, trivia.
- **DJs:** only vinyl or composer DJs count. Keep other DJ events only if the listing also has live music.
- **Borderline:** keep and tag. Drop only listings that are clearly out. Record the evidence for every kept event (`music_evidence`, `dj_evidence`, `exclusion_signals`), as in the venue collection, so the filter step can decide.
- **Where and when:** events in the five boroughs with a date between 2026-12-01 and 2026-12-31 (America/New_York). Drop the rest at collection; log how many were dropped per source.
- **Priority:** DIY and small events first, then everything else. Large-venue ticketing (Ticketmaster, SeatGeek, AXS) comes last.

## Rules (Waverly's decisions for this run; some differ from the venue stages)
- **robots.txt:** not required for this run. Record each source's robots verdict anyway.
- **Blocks are still blocks.** A 401, 403, 405, 429, captcha, Cloudflare challenge or login wall means the source is blocked. Log it and move on. Never evade: no proxies, IP rotation, browser impersonation, captcha solving or fake accounts. Identify the bot honestly (reuse `musicmap/fetch.py`'s User-Agent).
- **Rate:** at least 2 s between requests to the same host. Never shard one host across parallel jobs.
- **Allowed sources:** free sources only. Ticketmaster and SeatGeek are now allowed. **Free API keys are allowed** (see "API keys").
- **Not in this stage:**
  - venues' own websites and calendars
  - arts presenters' and series' own sites (Lincoln Center, BAM, SummerStage, BRIC, NYC Parks, etc.; a separate process later)
  - social media (Instagram, Facebook, TikTok, X). Store social URLs given on a listing, as URLs only.
- **Allowed page types:** aggregator and listing pages, event detail pages on those sites, and **organizer or venue pages on ticketing platforms** (an Eventbrite organizer page, a Dice venue page, a Ticket Tailor box office).
- **Performer pages:** store the performer page URLs and IDs found on an event page. Do not fetch performer pages or crawl them for more events (a performer process comes later).
- **What to store:** everything the listing gives, including the **full description text** and any **contact information** (organizer, promoter, box office emails and phones). No images; store image URLs only.
- **Where sensitive fields go:** full description text and contact details are copied third-party text and personal data, so they do not go in the public repo (see "Storage").
- **Withheld addresses** ("DM for address", "ask a punk") stay withheld: record what the listing shows (neighbourhood, borough) and the withholding note.
- **Commits:** commit to `main` after each source or shard.

## API keys
- Use free official APIs where they exist (for example Ticketmaster Discovery, SeatGeek, Bandsintown, Eventbrite, Songkick, Skiddle-type APIs). Record each API's terms on storage, caching and attribution in the sources table.
- **Do not create accounts or sign up for keys yourself.** Signing up means agreeing to terms in Waverly's name. List each key in the Phase 1 report with its signup link, what it unlocks and its key terms. Waverly creates them and adds them as repo secrets (Settings → Secrets → Actions) while you work on other sources. Check for the secrets before each API source and use them once present.

## Infrastructure
- **Repo:** `WaverlyLangston/Music-Map` (public). New code in `musicmap/events/`, new public data in `data/events/`, docs in `docs/events/`. Leave `data/collect/`, `data/dedupe/`, `data/display/` alone. Read `docs/playbook/README.md` and `docs/playbook/lessons-learned.md` first.
- **Network:** the workspace shell reaches only package registries and GitHub. All fetching runs in GitHub Actions: add a workflow `events.yml` triggered by `workflow_dispatch` and by a push to `triggers/events.txt` (first line = jobs; `+` chains steps in a job; `name@i/n` shards). Same pattern as `collect.yml`; `scripts/run_collect.sh` and `collect_status.sh` show how to trigger and poll.
- **Limits:** 6 h per job, so make every source resumable with a checkpoint. Keep committed files under 50 MB.
- **Reuse:** `musicmap/fetch.py` (rate limiting, caching; it has a no-robots option to add), `musicmap/parsers.py` (JSON-LD events, Next.js state, platform detection for Dice, Eventbrite, VenuePilot, Tixr, SeeTickets, Ticketweb, Squarespace), the DoNYC / Oh My Rockness / Dice parsers in `musicmap/collect/listings.py`, and `musicmap/collect/geo.py` (GeoSearch cache) for venue addresses.
- **Storage:**
  - Public repo: everything except full description text and contact details. In their place keep an excerpt of at most 200 characters, a character count and a hash of the full text.
  - Full descriptions and contacts go to a **private store**, keyed by the same observation IDs. Preferred: a private repo `WaverlyLangston/Music-Map-private`, written from Actions with a fine-grained token in the secret `PRIVATE_DATA_TOKEN`. If that repo or secret is missing, ask Waverly in the Phase 1 check-in, and meanwhile keep these fields only in Actions artifacts (they expire after 90 days). Never commit them to the public repo.
- **Raw pages:** Actions cache only, never committed.

## Output data model
All tables are append-only across runs, with `run_id`. Every row traces back to one fetch of one source page.

1. **`data/events/observations/events/<source>.parquet`:** one row per event per source page.
   - **IDs and provenance:** `event_obs_id` (unique; hash of source + source event ID + run_id), `source`, `source_type` (aggregator / listing / ticketing / api / editorial), `source_event_id`, `source_url`, `fetch_method` (html / jsonld / embedded_json / api / feed), `fetched_at`, `run_id`
   - **Event:** `title`, `subtitle`, `date`, `start_local`, `doors_local`, `end_local`, `timezone`, `status_raw` (on sale / sold out / cancelled / postponed), `recurrence_raw`
   - **Description:** `description_excerpt` (≤200 chars), `description_len`, `description_hash` (full text in the private store)
   - **Genre and type:** `genre_raw` (exactly as the source says), `tags_raw`, `category_raw`, `age_policy`
   - **Tickets:** `ticket_url`, `ticket_platform`, `ticket_platform_event_id`, `price_min`, `price_max`, `currency`, `price_text`, `free`
   - **Organizer:** `organizer_name`, `organizer_source_id`, `organizer_url` (contacts in the private store)
   - **Evidence:** `music_evidence` (JSON list of {kind, excerpt ≤200 chars}), `dj_evidence` (vinyl / composer / generic / none), `exclusion_signals`
   - **Extras:** `extras` (JSON of anything else the source gives)
2. **`data/events/observations/performers/<source>.parquet`:** one row per performer per event observation.
   - `perf_obs_id`, `event_obs_id`, `source`, `run_id`
   - `name_raw`, `source_performer_id`, `performer_url_on_source`
   - `billing_order` (position as listed, 1 = first), `role` (headliner / support / opener / dj / host / unknown), `role_basis` (stated / inferred_from_order / single_performer)
   - `bio_excerpt` (≤200 chars; full in the private store), `genre_raw`, `website`, `socials` (JSON of URLs), `musicbrainz_id` and other external IDs if the source gives them
3. **`data/events/observations/venues/<source>.parquet`:** one row per event observation: the venue exactly as this source lists it for this event.
   - `venue_obs_id`, `event_obs_id`, `source`, `run_id`
   - `source_venue_id`, `venue_url_on_source`, `name_raw`, `room_raw`
   - `address_raw`, `street`, `city`, `borough`, `zip`, `lat`, `lon`, `address_withheld` (bool + note)
   - geocode: `geo_label`, `bin`, `bbl`, `geo_lat`, `geo_lon`
   - `phone`, `website`, `socials`, `hours_raw`, `capacity`, `age_policy`
4. **Private store** (same IDs): `event_obs_id` → full description; `perf_obs_id` → full bio; contacts as {event_obs_id or venue_obs_id, kind, value, label as listed}.
5. **`data/events/sources.parquet`** plus **`docs/events/sources.md`:** one row per source attempted: url, how it was found, method (html, embedded JSON, API, feed), robots verdict, key needed / free / terms, status (done / partial / blocked / empty / skipped / needs_key), events found in December, kept after scope filter, field completeness (start, doors, performers, performer IDs, venue ID, address, ticket URL, price, genre, description), runtime and notes.
6. **DuckDB:** rebuild `data/events/events.duckdb` (gitignored) from the parquet files; Postgres-portable types.

## Performer billing rules
- If the source labels roles ("headliner", "with", "support", "opening", "special guest"), use them (`role_basis = stated`).
- Otherwise the **first performer listed is the headliner** and performs last. Performers listed after it are support, and **the last one listed is the opener** (on stage first). Record `role_basis = inferred_from_order`.
- Larger type or a separate headline field also marks the headliner; record it in `role_basis`.
- Split performer lists from titles conservatively ("X w/ Y, Z", "X + Y", "X / Y"). Never turn event titles, tour names or words like "TBA", "special guests", "and more" into performers; record them in `extras`.
- Keep the source's order exactly in `billing_order`.

## Sources
**Phase 1 builds the inventory, so add to this list.** For each candidate, find how it serves data: listing pages, detail pages with JSON-LD, embedded JSON (`__NEXT_DATA__`, Apollo state), a public JSON endpoint the site's own pages call without login, iCal/RSS feeds, sitemaps, or an official API.

- **DIY and small-venue focus:** Oh My Rockness, DoNYC, The Skint, Nonsense NYC, Dice, Resident Advisor, Shotgun, Partiful public event pages (only if public and loginless), BrooklynVegan show listings, NYC Jazz Record, Hot House, Songkick, Bandsintown, JamBase, Time Out NY, Village Voice, WNYC/Gothamist, WBGO, Bushwick Daily, BKMAG, Brooklyn Paper, Secret NYC, Nonsense-style newsletters with public web archives, genre calendars (punk/DIY, experimental, jazz, folk, classical/new music, Latin, Caribbean, African, gospel).
- **Ticketing platforms (event, organizer and venue pages):** Eventbrite, Dice, Ticket Tailor, Withfriends, Humanitix, Posh, VenuePilot, Opendate, Tixr, SeeTickets, Ticketweb, Etix, Universe, Showclix, Ticketleap, Prekindle, Fever.
- **Large ticketing last:** Ticketmaster (Discovery API), SeatGeek (API), AXS, Live Nation.
- **Re-probe** sources that blocked the venue collection (Resident Advisor, Bandsintown, Eventbrite search, AXS, SeeTickets, Shotgun, BrooklynVegan, NIVA) once, including through any official API.

## How to work
1. **Plan and task list.** Check that `events.yml` works with a tiny probe of one source.
2. **Phase 1: source inventory.** Probe every candidate above plus any you discover through search. Fill `docs/events/sources.md`. Collect a small sample (about 20 events) from each working source to confirm which fields it really has.
3. **Phase 1 check-in, without waiting:** the inventory by status, December event estimates per source, which sources need keys (signup link, what it unlocks, terms), whether the private store is ready, and your planned order. Then start Phase 2.
4. **Phase 2: collect.** DIY and listing sources first, one source end to end to committed observations, then widen. Fetch event detail pages where the listing lacks performers, times, venue or description. Geocode venue addresses (`geocode` step, cached). Pick up API sources as their keys arrive.
5. **Check-ins every hour or so:** progress (events, performers and venues by source), issues found, blocked sources, keys still needed. Don't wait for replies. Pause and ask only for a big issue that would change the output. Use scheduled wake-ups (send_later) so the work continues if a turn must end.
6. **Running log:** `docs/events/LOG.md` with three lists, **Potential issues**, **Went well**, **Could be improved**, one dated line per item.

## Stopping rule
Stop when **either**: every source, including discovered ones, is done / blocked / empty / skipped / needs_key and you can find no more; **or** 24 hours have passed since you started.

## When you finish
- **Concise final report:**
  - events, performers and venue observations by source and source type; December events by borough and by week
  - field completeness per source (start, doors, performers with roles, performer IDs and links, venue ID, address, geocode/BIN, ticket URL, price, genre, description, contacts)
  - share of events with a stated headliner vs inferred from order
  - music scope: kept, dropped and tagged counts
  - blocked, skipped and needs_key sources; API keys still missing
  - top items from LOG.md and suggested next steps (dedupe across sources, pairing with venues, weekly/daily runs)
- **Update the docs:**
  - README: add an "Event collection" section
  - `docs/events/*`
  - the playbook: add `docs/playbook/04-events.md` in the same layout as the other stage files, copy this prompt verbatim to `docs/playbook/prompts/04-events-prompt.md`, add the new lessons to `lessons-learned.md`, and link it all from `docs/playbook/README.md`
  - Project docs: `claude/venue-app-pilot-status.md` and `claude/music-map-playbook.md`
