# NYC Performer Display Values (December 2026, rerunnable) — Build Prompt

You are choosing the **user-facing values** for each trusted performer in the Music Map: the name exactly as the performer presents themselves, one clean link per site, and pointers to the best two bios. Identity is already settled by the performer dataset stage; this stage is about **portraying each performer the way they present themselves** and **the cleanest link format**. It must run now on the December data and again every time the performer dataset is updated, picking up better values as new confirmed data arrives. Work largely unsupervised.

## Background
- **Input:** the performer stage in the repo `WaverlyLangston/Music-Map`. Read `docs/playbook/events/04-performers.md`, `docs/performers/` (METHODS, audit, LOG, source_families) and the Project doc `claude/event-pipeline-record.md` first.
  - `data/performers/performers.parquet`, `performer_names.parquet`, `performer_links.parquet`, `performer_descriptions.parquet`, `performer_events.parquet`, `performer_registry.parquet`: the confirmed performers (88 in December).
  - `data/performers/ledger/entities.parquet`, `name_link_pairs.parquet`, `link_observations.parquet`, `entity_registry.parquet`: every performer entity with its `performer_id`, `confirmed` flag, `confidence_level` (highly certain = 4+ independent sightings) and platform IDs.
  - `data/performers/fetch/pages.parquet`: fetched profile pages (names on page by field, final URLs, outbound links). Bio text is only in the private repo `WaverlyLangston/Music-Map-private`; `fetch/bio_features.parquet` has its scores.
- **Leave the inputs alone:** do not modify `data/performers/` outside a new `data/performers/display/` folder, or any event or venue stage data. Code in `musicmap/performers/display/` (or `musicmap/performerdisplay/`), docs in `docs/performerdisplay/`.

## Decisions already made by Waverly
- **Who gets display values:** performers that are `confirmed` **or** `highly certain` in the ledger. Nobody else for now. Keep a `trust_tier` field (`confirmed` / `highly_certain`).
- **Highly certain performers:** once a performer is highly certain, an event listing the same name with the same link counts as a good event link.
- **Name: defer to the performer's own style.** Use the styling the performer uses for themselves on their own media (their website, Bandcamp, Spotify, YouTube channel, SoundCloud, Apple Music) before any other party's representation (listings, ticketing, press, MusicBrainz). Keep their capitalisation, punctuation, diacritics, "&" vs "and" and "The" as they write it, including all caps or all lowercase when that is clearly their own choice.
- **Links: exactly one per site per performer.** One website, one Spotify, one Apple Music, one Bandcamp, one YouTube channel, one SoundCloud (and Tidal, Deezer, Audiomack if present). A single link per site is how we know it is the performer we think it is: if a performer has two different links on one site, **do not pick one**; leave that site blank and flag it for review.
- **Out for now:** Instagram and all ticketing / listing / platform pages (Songkick, Dice, RA, Ticketmaster, Eventbrite, Bandsintown, DoNYC, JamBase).
- **Bios:** only pick the best and second-best bio pointers (as the event stage does); nothing is written or displayed.
- **Out for now:** genres, home base, members, instruments, images, new fetching, link re-checks.
- **Identifiers:** every performer row must carry what is needed to match easily: `performer_id`, the anchor `url_norm`s, the platform IDs other sites use (DoNYC, Songkick, Dice, RA, JamBase, MusicBrainz), and the ledger `entity_key`s.

## Fixed rules
- **No new fetching.** Work from the fetched pages and data already in the repo. Bio text stays in the private repo; read it only inside Actions if a step needs it (it shouldn't: use `bio_features`).
- **Compute** runs locally with DuckDB. Commit to `main` after each stage; committed files under 50 MB.
- **Every chosen value keeps** its source (which page or observation), the alternatives seen, a confidence, a short reason, and `chosen_at`, so a later run can explain and revise it.

## Method
1. **Collect name candidates** per performer: every name string on each own-media page (by field: `og:title`, Bandcamp title, Spotify/YouTube channel name, JSON-LD name, `<title>` segments, `<h1>`) and every listing name from observations. Strip page furniture ("Official Site", "Home", "| Spotify", "- YouTube", "(@handle)", "Listen to … Songs").
2. **Choose the display name:**
   - candidates from the performer's own media first; listings only when no own-media name exists;
   - among own-media names, prefer the styling the performer uses most consistently across their own profiles; streaming and Bandcamp names are deliberate profile names, website titles often add furniture or caps for design. All caps or all lowercase wins only when it appears as a name field (not just a design heading) or on most of their profiles;
   - stylisation differences only (case, diacritics, "&"/"and", "The", punctuation): keep the performer's form; any other difference is a conflict, not a choice — flag it;
   - record `name_confidence`: high when own profiles agree exactly, medium when they differ only in case or punctuation, low when only listings carry the name.
3. **Choose links:** for each site type, the performer's single verified link. Format each in its **cleanest canonical form**: `https`, no tracking or session parameters (`si`, `utm_*`, `sub_confirmation`, `feature`…), no locale paths, no trailing deep paths (a Bandcamp album URL becomes the artist root `https://<name>.bandcamp.com/`), canonical artist URL patterns (`https://open.spotify.com/artist/<id>`, `https://music.apple.com/us/artist/<id>`, `https://www.youtube.com/channel/<id>` or the channel's `@handle` if the performer uses it, `https://soundcloud.com/<user>`), and for websites the root the site redirects to (keep `www.` only if the site itself uses it). Store both the display URL and `url_norm`. A website that now redirects to a store or a different domain: keep the root they redirect to only if it still carries the performer's name; else flag.
4. **Bios:** best and second-best pointers from `performer_descriptions` (performer's own site > streaming / Bandcamp bio > platform page > listing text), using the existing scores; no text.
5. **Identifiers:** gather `performer_id`, anchor `url_norm`s, platform IDs (from `performer_links` supporting rows and ledger `platform_ids`), MusicBrainz IDs, ledger `entity_key`s, `performer_key`s.
6. **Incremental behaviour:** on every rerun, recompute all candidates from the current inputs; if a new candidate beats the stored value (e.g. a newly confirmed Spotify profile gives the performer's own styling), replace it and append the old value to a history table with the reason. Never change `performer_id`. Values that disappear from the inputs are kept but flagged `stale`.

## Outputs
1. `data/performers/display/performer_display.parquet`: one row per performer: `performer_id`, `trust_tier`, `display_name`, `name_confidence`, one column per site (`website_url`, `spotify_url`, `apple_music_url`, `bandcamp_url`, `youtube_url`, `soundcloud_url`, `tidal_url`, `deezer_url`, `audiomack_url`), `bio_best`, `bio_second` (pointers), `flags`, `updated_at`.
2. `display_fields.parquet`: one row per performer × field: chosen value, source, alternatives (with sources), confidence, reason, `chosen_at`, `stale`.
3. `display_history.parquet`: every replaced value with old value, new value, reason, date.
4. `performer_ids.parquet`: `performer_id` → every identifier (anchor `url_norm`s, platform IDs by platform, MusicBrainz ID, `entity_key`s, `performer_key`s), one row per identifier, for easy matching.
5. **DuckDB:** `data/performers/display/performerdisplay.duckdb` (gitignored) with the view `performer_card` (what the app reads: one row per performer with name and links) joined to `performer_schedule` for upcoming events. Postgres-portable types.
6. **Docs:** `docs/performerdisplay/METHODS.md`, `audit.md`, `LOG.md` (Potential issues, Went well, Could be improved; one dated line per item).

## Review and audit
- The set is small: **review every performer yourself** in-session: the chosen name against each own-media name, and every chosen link's format. Judge `correct` / `wrong` / `unclear`; fix rules for anything wrong and rerun.
- Targets (self-estimated): display name as the performer styles it ≥99%, link format clean and pointing at the right profile ≥99%. Unclear counts as wrong.
- **Vetting sheet:** every performer with the chosen name, the own-media name variants it was chosen from, each link, and a correct / wrong / unclear dropdown for name and links, flagged rows first, for Waverly to label.

## How to work
- **Start:** short plan and task list; profile the name variation (how many performers have one own-media styling, case-only differences, real differences) and the link formats; check-in; continue without waiting.
- **Ask Waverly only** for decisions that would change what is shown; use the strictest default meanwhile (blank and flagged rather than guessed).

## When you finish
- **Concise final report:** performers covered by tier; names chosen from own media vs listings, with name confidence; how many names differ from the confirmed dataset's current `display_name` and why; links shown per site; sites left blank because of two links; bios with pointers; review results; vetting-sheet link; how the rerun picks up better values.
- **Update the docs:** README ("Performer display values" section), `docs/performerdisplay/*`, the playbook (`docs/playbook/events/` stage file, this prompt verbatim under `docs/playbook/events/prompts/`, lessons in `lessons-learned.md`), and the Project docs `claude/venue-app-pilot-status.md`, `claude/music-map-playbook.md` and `claude/event-pipeline-record.md`.
