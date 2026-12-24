
## 2026-12-12 — performers named only in description prose; drag nights with a DJ (Waverly)
- Performers that a venue names only in an event's description prose (not in the title or a lineup list) are **not required** for acceptance: performers stay empty and the gap is noted (prose parsing risks wrong names).
- Drag / burlesque nights count as music events **when their own text bills a DJ or a dance party** (Starr Bar "Bite Me! Drag Show" with DJ Mizz Pepperz). Config key `exclude_keep_text`.

## 2026-12-12 — open decisions 11–14 (Waverly)
- **11 SmallsLIVE prices (VS4):** leave as is (no price unless the room's page or its linked TicketWeb page shows one). Future: with regular site checks, split the TicketWeb pulls into small slices across runs (noted in rules.md VS4).
- **12 Berlin "Album Listening Party":** not an album release; `event_type` stays empty ("listening party" is a different kind of event).
- **13 Five Spot NYE:** the site describes events in the first horizontal image carousel the visitor flips through; read it (see Five Spot notes).
- **14 Phase 2 ordering:** Basement and Rubulad moved to the top by hand for now (`diy.py` MANUAL_TOP).
- Five Spot carousel built (v4): the home page's first panel is an Instagram feed; each image caption opens 'DEC 20 (SUN.) [BAND]'. Run 48961571313: 7 cards, all on nights the shows page already lists, names agree (recorded as `extras.carousel_name`); no December 30–31 show in either as of 2026-12-12. A card for a night the shows page lacks becomes its own event. No accepted fields changed (stable 13/13 slots), so no re-check.

## 2026-12-12 — DICE venues: checked in the built-in browser, on hold (Waverly)
- DICE's robots.txt blocks ClaudeBot site-wide, so WebFetch checkers cannot open dice.fm (checker pd1: nothing verifiable). Our collector's user agent is not blocked (no robots flags).
- Decision: the checker reads dice.fm pages in the built-in browser on Waverly's computer. **On hold** until she can run the Claude desktop app. The 10 DICE configs stay `building` (not emitted).
- Defects pd1 found in the data, fixed in dice_venue v4: roles reversed (playing order), duplicate act, $0 DICE tickets marked free, doors time unlabeled, fees-included prices unlabeled, non-music events by DICE tags.
- 2026-12-13 batch 4: The DL accepted (15/15, p2b4b). 3 Dollar Bill open (labeled description lineups, a contest prize, one doors time). Elsewhere deferred to an elsewhere.club collector (Eventbrite titles miss most acts; its 6 PM is the door time).

## 2026-12-15 — DICE accepted via the built-in browser; 3 Dollar Bill accepted; scrapercheck reconcile
- DICE checks ran in the built-in browser on Waverly's desktop (pd2 → pd3 → final). Accepted (11): Union Pool, Pianos, Sleepwalk, Saint Vitus, Cassette, Gold Sounds, The Delancey, Public Records, The Sultan Room, Alphaville, Rough Trade NYC. Madame X: no December music event left after excluding its drag show (held). Basement deferred.
- 3 Dollar Bill accepted (labeled lineups, Squarespace v15).
- Scrapercheck reconcile (`scrapercheck-reconcile.md`): Village Vanguard nb-hyphen date ranges fixed (a week had collapsed to one night); the rest are site changes, second-source fields or conventions — listed in `future-work.md`.

## 2026-12-16 — January–February 2027 becomes the live window
- Window set once, in `config/window.json` (2027-01-01 to 2027-02-28); December frozen in `data/archive/december-2026/`
  (source commit `c350854`; the git tag could not be pushed from a cloud session, queue item w-9).
- Claude's choice, for Waverly to confirm: until January 1 the app keeps showing the remaining December nights from the
  archive next to the new data, so the site doesn't go empty for two weeks (`export_app_data.py`, `--no-archive` turns it off).
- Side collectors run from main into their own folder (VS10). Open work is tracked only in `docs/QUEUE.md`.
- **What the app shows (Waverly):** every event we have good data for, as long as its date isn't past. December's remaining nights stay
  beside January–February. The app already hides shows that have started.
- **No filter on act names (Waverly):** the list of non-music acts is gone. Events read and ruled out one by one are in
  `config/ruled_out_events.csv` and apply to that date only. Every event kept off the map is recorded with its wording in
  `data/events/ruled_out/<window>.csv`, so patterns can inform the filters later. Nothing reads that record yet.
- **Daily change monitor off (Waverly):** `change-monitor` (side session `vet-venue-map-work`) is disabled in GitHub.
- **No scheduled runs at all (Waverly, 13:26):** `eventchanges` (every 3 hours) is disabled in GitHub too. No other workflow has a schedule.
  Exception: work she has asked to continue until it is resolved or when usage refreshes.

## 2026-12-16 (evening) — Missing names and performers (Waverly)
- An event with no separate name is shown under its performers when date, time, venue, address, performers and price are all confident (ES10).
- A genre list is started (`config/genres.csv`); a title that is only genre words is enough when the rest, price included, is confident (ES11).
- Acts read from a title must match our performer records; then the genre list; the rest is for manual review (ES12).
- A trio and a quartet are different billings and are never merged across times (ES13).
- Claude added: a composer list, so "Elgar & Britten" is not shown as performers; and ES9, the cause of the missing Dizzy's early sets.

## 2026-12-17 — Title review, first notes (Waverly)
- A missing price never holds an event back when the other fields and the deduplication are confident; some events are free, and the link tells.
- Claude's suggestions on the [title review sheet](https://claude.ai/artifact/Vp8UVpF6aPRR2Mf89NGa6t) are not applied in bulk. Only her answers count; she will add more.
- Eight answers applied (`data/curated/title_acts.csv`). A title can stand without performers when she says so ("PROTOTYPE Festival | Dog Days", "Philip Glass (The 90th Birthday Concert)").
- Her notes on where the names were led to these repairs:

| Venue | Cause | Repair |
|---|---|---|
| Blue Note | "Name (Guitar & Vocals)" lines in the description not read | `bluenote.py` `_lineup_parens()` |
| Wonderville | "Name @handle" acts in the description not read | config v9 `lineup_handles_last` |
| Freddy's Bar | "Nose - Music": the suffix hid the act | config v5 title pattern "A - Music" |
| Barbès | the feed has no performer field | `viewcy.py` v5: the title is the act when its own description says so ("Anbessa Orchestra is a seven piece group"). https://www.barbesbrooklyn.com/events loads the same Viewcy feed |
| Littlefield, Chelsea Table & Stage (via Eventbrite) | lists repeated in the text, "Pianist: A / Vocalist: B" lines not read | `events/schema.py` `title_list_confirmed()`, `role_lines()`; takes effect at the next Eventbrite run (QUEUE jf-3) |
- Found on the way: an instrument was treated as an ID, so Bryan Vargas and Francois Wiss (both "Guitar & Vocals") became one person (`eventdedupe/prep.py`);
  "$2O" with a letter O was read as $2 (Barbès); Messer Chups' free Eventbrite page is only an RSVP, so no price is shown (`data/curated/events.csv`).
- The four changed collectors gave the same result in two runs. No checker agent has looked at them since the change.

## 2026-12-20 — Genre round starts (Waverly)
- Target families, in order: hip hop and soul/r&b; latin; african; avant-garde; rock and indie; DIY (a venue type that
  also counts toward its genre). Caribbean is grouped with latin and african for targeting. Prompt:
  [prompts/venue-site-genre-round-prompt.md](prompts/venue-site-genre-round-prompt.md).
- Finish partly built collectors first: The Broadway (d-1), Bowery Palace (d-2), Bar LunAtico (d-7), Groove (d-8),
  Purgatory (d-13).
- The vet-drafts checkout (no commits since its final report on 2026-12-16) is released for the target-family drafts:
  Racket, Gramercy Theatre, Irving Plaza, Brooklyn Steel, Webster Hall, The Iridium, H0l0, ISSUE Project Room, Bronx
  Music Hall, Hostos, Sunny's, Young Ethel's. Take them to accepted, or to a new `rejected` status with reasons when
  they can't meet the standard.
- Code changes this round are opt-in, so accepted collectors on the same code keep their output:
  `tw_wp` `detail` / `attractions_support` (Bowery Palace), `eventbrite_org` v7 `series` (Groove; the adapter version
  moves 6 → 7 for every Eventbrite-organizer venue, output unchanged without the option), `wp_cards` v2 `range_ampm`
  (Young Ethel's). New platform module `plat/livenation.py` (Gramercy Theatre, Irving Plaza: two target venues share
  it): Ticketmaster link, doors, age and show time from each event page; Live Nation's own segment decides music
  (`include_category`); second listings sold elsewhere are dropped.
- Checking JS-built pages from the cloud (AEG, Wix, Tockify, Live Nation lists): the checker reads a page rendered in
  a real browser in Actions the same day (`sidework/vet` snapshot workflow on branch `vet-drafts`, outputs on
  `vet-out`), plus WebFetch for server-rendered event pages. This counts as the live check.
- New status `rejected` (QUEUE header, [rejected.md](rejected.md)): Purgatory first (no source).

## 2026-12-21 — Side channel vet-venue-map-work works on main (Waverly)
- **How the channel works:** the `vet-venue-map-work` channel now pushes straight to `main`, carefully (pull first, own files and own QUEUE rows only), instead of pull requests.
- **Split of work:** genre-ranked venues (`data/venuesites/genre_rank.csv`), Bar LunAtico and the AEG, Iridium, ISSUE, Bronx Music Hall and Sunny's draft fixes stay with the Venue App project's genre round. Terminal 5 is handed back to it.
- **The Bitter End:** split "W/FW/" lineup lines into acts; a line that won't split stays one string, headliner first.
- **JALC Main Stage (w-5):** price stays blank; the ticket/event link shows.
- **Zinc Bar:** left as is; Waverly wants to come back to it later.
- **Sour Mouse (2026-12-21):** Waverly asked for the cloud browser to read the script-drawn calendar so the collector could be checked and finished; accepted the same day (47/47 nights).
- **Run-summary alarm (2026-12-21):** Waverly approved a warning in each collect run's summary when a venue drops to zero shows or below half of its previous run; summary only, nothing on the map changes.
- **Festival passes (Waverly, 2026-12-21):** the map wants events at venues, not categories or festival groupings. A multi-venue festival pass a venue's page lists but sells elsewhere (NYC Winter Jazzfest at Williamsburg Music Center, VenuePilot) is out of scope for a collector's recall.

- 2026-12-23 (Waverly): DICE rules: other acts follow the page order after flagged headliners; DICE tickets that are only $0 (RSVP) are marked free (replaces checker rule pd1; 'From free' with paid tiers stays unmarked); when DICE shows only doors, start = the doors time. `dice_venue` v7.

- 2026-12-23 (Waverly, vet-venue-map-work, QUEUE jf-6): NYC Jazz Record calendar lines written `"Event name" with Act` gave
  the performer "with Act" (54 Below, The Pocket, The Red Pavilion, Dizzy's Club in December). `njr_items()` now drops a
  "with" that comes right after a quoted event name; a name starting "With" on an unquoted line is kept (rule E-NJR3,
  tests in `tests/test_price_and_njr.py`). The fixed December copy was cleaned by hand in `app/app.json` (9 events) and
  `linking/event_points.geojson` (8 points); its parquet files and `run_carried.csv` still hold the old names, so
  `scripts/rebuild_december.sh` would bring them back.


- 2026-12-23 (Waverly): a show's start is the time presented to ticket buyers, or the time most of the event's sources give. A doors time is not a start. (Drom's Fanoos Ensemble, Jan 18: 18:00 from dromnyc.com and DICE's event data; the DICE page shows only doors 17:30.)

- 2026-12-23 (cloud, from the Brooklyn Monarch check): DICE 'From free' means a free RSVP tier plus paid tiers, so free stays empty; only a card that says 'Free' is free (dice_venue v9). Re-collect of the 25 accepted DICE venues: 4 rows changed free true -> empty (Sultan Room 2, SILO 2), nothing else.
