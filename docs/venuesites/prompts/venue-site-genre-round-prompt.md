# Prompt: venue sites, genre round: collectors for the music we under-cover

Read `claude/music-map-playbook.md`, `claude/venue-site-record.md`, `claude/venue-site-round2-prompt.md` and
`claude/subscription-analysis.md` (section 2, the concentration finding). Then, in `WaverlyLangston/Music-Map`, read
`docs/START-HERE.md`, `docs/QUEUE.md`, `docs/venuesites/` (README, playbook, data-contract, platforms,
lessons-learned, open-decisions, blocked-sites, future-work, decisions-log), `docs/rules.md` (M, ES, VS and GN rules)
and `config/genres.csv`. Carry on the venue-sites process with the same permissions, limits, tools and acceptance
standard as round 2, except where this prompt changes them. Save this prompt verbatim in `docs/venuesites/prompts/`.

## Why
Five jazz rooms hold 42.5% of the events the app shows (21.8% of venue-nights). That's because accepted venue-site
collectors are jazz-heavy and their events pass display far more often than aggregator-only events (96% vs 54% of
music events), not because NYC's music is mostly jazz. This round builds collectors for the music we under-represent,
so the map reflects the city better.

## Standing decisions (Waverly, 2026-12-20)
- **Target genre families**, in this priority order (least covered first):
  1. hip hop, and soul and r&b;
  2. latin;
  3. african;
  4. avant-garde: experimental, noise, free improvisation, new / contemporary music, sound art. There is no family for
     it in `config/genres.csv` yet. Define the target set from genre words in that file plus a short list you add in
     a targeting config (`config/venuesites/genre_targets.csv`); don't change the app's families without Waverly;
  5. rock and indie (rock, indie / alternative, punk and hardcore, metal);
  6. DIY: a venue type, not a genre. Use the DIY score in `musicmap/venuesite/diy.py`. A DIY venue also counts toward
     its genre family.

  Caribbean is grouped with latin and african for targeting unless Waverly says otherwise; record that in the
  decisions log.
- **Order within a family:** by volume, measured as **venue-nights with music shows** in the live window
  (`config/window.json`, now January–February 2027). Use the count on the venue's own site from discovery wherever it
  is larger than the aggregator count. Don't count sets, so multi-set rooms don't win by default.
- **Assigning a venue to a family:** use GN rules output (`data/genre/venue_genres.csv`, `event_genres.parquet`) where
  it exists. Otherwise use evidence collected in Actions: genre tags and titles from aggregator listings at that
  venue, performer genres, and the venue's own description. Record the basis and the share per family, as
  `venue_genres.csv` does. A venue can be in more than one family. Mark these as targeting labels, not vetted genre.
- **Reuse first.** Inside each family's ranked list, venues on a platform we already collect (group A; the queue's
  D/E/S/W/J/G/I/M batches) go first when they save time and Claude usage. A new platform collector is built only when
  ≥2 target venues share that platform. Custom (group C) sites come after the reusable ones in the same family,
  unless a custom site is far larger.
- **Cloud-checkable first.** Only build and accept venues whose sites a WebFetch checker can open. Venues that need
  the built-in browser to check (DICE, JS widgets) get queue rows with owner `duet` and access `browser`, ranked by
  the same order, and wait.
- **New venues from research go to the venue pipeline as leads** (venue dedupe, best-info, confidence) with
  provenance. A venue gets a collector only once it is a confident, open music-candidate venue in `data/core/venues`.
- **Unchanged:** acceptance (independent checker, recall ≥98%, every checked field correct, stable over two runs, no
  pooling, counts plus the page formats covered); robots.txt read but not enforced (flagged); crawl-delay kept; never
  sign in, create accounts, solve CAPTCHAs, or get around bot walls or rate limits (403/429 stay blocked); Waverly is
  pinged at the start of each check; no scheduled or recurring workflows left running.

## Using less Claude usage (accuracy still comes first)
- Everything that can run as a script runs in GitHub Actions: discovery, platform fingerprinting, own-site event
  counts, genre evidence, ranking, collector runs, stability and diffs, emit → dedupe → display → linking → performer
  pipeline, coverage reports. Read their outputs (CSV summaries, counts, flags), not pages.
- The main session writes configs and fixes. Spawn agents only for independent checks: one checker per batch.
- Use web search for venue research in focused, per-family passes; don't re-search what the venue dataset already
  holds.
- Update this prompt's progress section before long stretches of work. If usage runs out, schedule a resume
  (`send_later`) with the current state.

## Step 0: what is mid-development (report before building anything)
1. From `docs/QUEUE.md` section 3 (open defects d-*, side collectors side-*) and any branch with venue-site work, list
   every collector that is built but not accepted. For each: venue, platform, status, who has it checked out and
   since when, what's left, and the venue's target families (if any).
2. Send Waverly a short message: how many there are, which are in target families, and which you propose to finish
   first. Finishing these first is allowed. **Don't touch rows another session has checked out** (e.g. the vet-drafts
   session's side collectors); if a checkout looks stale (no commits on its branch for several days), ask Waverly
   rather than taking it over.
3. Wait for her go-ahead on that list, then continue.

## Step 1: research and targeting (mostly in Actions)
1. **Research per family** for important NYC venues missing from our venue dataset: genre-specific listings and
   presenters (e.g. NYC Noise for avant-garde; latin, african and caribbean promoters and cultural centres; hip-hop and
   R&B nights and promoters' venue lists; DIY listings), the master source list in `docs/sources.md`, and our own
   aggregator observations at venues we haven't matched. Add new venues as leads with provenance; run them through the
   venue pipeline. Record new useful sources in `docs/sources.md`.
2. **Rank** in Actions: a script (e.g. `musicmap/venuesite/genre_rank.py`) builds `data/venuesites/genre_rank.csv` with
   venue, families and basis, venue-nights (own site / aggregator), platform, group A/B/C, cloud-checkable or
   browser-only, blocked status, DIY score, and queue row if any. Document the method in `docs/venuesites/README.md`.
3. **Queue it:** add a section to `docs/QUEUE.md` for this round, with batches of about 10 venues each (grouped by
   platform where that lets one collector serve the batch), in family priority order. Browser-only venues get their
   own `duet` rows. Fold in existing queue rows rather than duplicating them.
4. **Check-in 1:** send Waverly the top 5 per family with one-line reasons (volume, family evidence, platform, what's
   reused), the list of browser-only venues held back, and the new venues found by research. Continue unless she
   asks for changes.

## Step 2: build in batches
1. Check a batch out in the queue, commit and push. Confirm each venue's own calendar first (discovery tags are
   hints).
2. Configs on existing collectors where possible; fix the shared collector where a venue shows a new variant; new
   platform collectors only under the reuse rule. Harvest everything the site publishes (contract v1.2: performers and
   links, prices, doors, age, event type, minimum, ticket links). Capture the site's own genre words as evidence (GN2).
3. Two Actions runs, stability by script, then one checker agent per batch (ping Waverly first). Venues needing more
   than a small collector option move to group B or C with a note.
4. After each batch: emit → dedupe → display → linking → performer pipeline (Actions); a short batch report (venues
   accepted, events and venue-nights added, fields filled, conflicts); vetting rows (about 10 per new venue) on a new
   tab of the vetting sheet; queue rows set to done.
5. **Coverage report by family** after each batch, generated in Actions: shows and venue-nights on the map per target
   family, before and after, plus the top-5-venue share of events and of venue-nights. Keep it in
   `docs/venuesites/genre-coverage.md`.

**Check-ins:** after the top 3–5 venues in each family are handled (accepted, deferred with reasons, or queued for
duet), send a progress check-in with the coverage report; otherwise check in every two batches. Wait only if a
decision is needed.

## Keep the records current
- `docs/QUEUE.md` (checkouts, done rows), `docs/venuesites/` (decisions-log, lessons-learned, platforms,
  blocked-sites, open-decisions, integration-report, genre-coverage), `docs/rules.md`, `docs/sources.md`,
  `docs/usage-log.md`.
- Project docs `claude/venue-site-record.md` (a "genre round" section) and `claude/music-map-playbook.md`.
- End with a short report: accepted venues by family and tier, failures and why, coverage gains per family (shows and
  venue-nights), duet rows waiting, new venues added as leads, vetting sheet links, and what waits on Waverly.

## Progress
- **2026-12-20 ~17:00 ET — Step 0 done.** 67 built-not-accepted collectors. Waverly: finish The Broadway, Bowery
  Palace, Groove, Purgatory, Bar LunAtico first; release vet-drafts' target-family drafts; add a `rejected` status.
- **2026-12-20 ~21:30 ET — first batch checked.** Accepted: Bowery Palace (event pages), The Broadway, Groove
  (Eventbrite series dates, 30 → 77 shows; Sunday prices fixed), Young Ethel's (moved to `config/venuesites/`).
  Rejected: Purgatory (no source). Waiting: LunAtico, H0l0 (no Jan–Feb listings yet). 11 target drafts checked, none
  pass yet; fixes listed per queue row (AEG lineups and music filters, Iridium second nights, ISSUE / Bronx Music
  Hall ticket links, Sunny's age in text); Brooklyn Steel, Gramercy, Irving Plaza need the built-in browser (duet).
  `genre_rank.py` first ranking (`data/venuesites/genre_rank.csv`). Rebuild under way. Next: finish the rebuild
  and coverage report, then the draft fixes, then Step 1 research and Check-in 1.
- **2026-12-21 ~19:30 ET — batch 2 accepted.** Racket, Webster Hall (AEG v3 lineups, non-music out), The Iridium (every
  night of a run), ISSUE Project Room and Bronx Music Hall (date_lines card mode: ticket links, prices, doors),
  Sunny's (age from text). ISSUE merged / set open / pinned and Hostos set open via `data/curated/venues.csv`.
  Finding: many genre venues sit outside `data/core/venues` (status unknown or wrongly closed, no address or pin);
  list in `data/venuesites/genre_noncore_listed.csv`. Map 2,590 Jan–Feb shows (other sessions' acceptances
  included), app 4,548. Next: Step 1 research (genre listings, venue status fixes), Check-in 1, duet rows.
- **2026-12-22 ~00:00 ET — map deployed, batch 3 under way.** Rebuild deployed (2,659 Jan–Feb shows, app 4,611).
  Cassette and Bossa Nova Civic Club set open (closed-venue review, curated vf024–vf025). Research per family: the
  african / latin / avant-garde / hip-hop venues found (Drom, Shrine, Silvana, Lehman Center, Mama Tried, Knockdown
  Center, Public Records, Umbra, Apollo) are already in core; their platforms are mostly DICE (duet) or custom (gr-c1).
  Night Club 101 draft (TicketWeb JSON-LD + event-page price and doors) checker pending. DICE pre-builds for duet:
  SILO Brooklyn, Knockdown Center, Xanadu (gr-d1). New opt-in code: jsonld `drop_title_performer`, detail-pass
  `regex` fields. Next: Night Club 101 verdict; then custom collectors in gr-c1, biggest first (Drom, Shrine, LPR).
