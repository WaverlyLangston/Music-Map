# Prompt: venue sites, round 2: improve the 20 accepted venues, then expand via existing platform collectors

> **Retired 2026-12-16.** Open items now live in [docs/QUEUE.md](../../QUEUE.md); this file stays as the detail behind them. Add nothing new here.

Read `claude/music-map-playbook.md`, `claude/venue-site-record.md` and `claude/venue-site-collection-prompt.md`. Then,
in `WaverlyLangston/Music-Map`, read `docs/venuesites/` (README, playbook, data-contract, platforms, lessons-learned,
open-decisions, blocked-sites, prompts/decisions-log) and `docs/rules.md`. Carry on the venue-sites process with the
same permissions, limits and tools as round 1, except where this prompt changes them.

## Standing decisions (Waverly, 2026-12-10/11)
- **Window:** December 2026 only.
- **Acceptance:** keep the current standard. An agent that did not build the collector checks the live site:
  - recall ≥98%;
  - every checked field correct on the sampled events;
  - stable across two runs.
  Do **not** pool checks across venues. Drop the Wilson intervals from reports. Report counts checked out of the
  total, and which page formats or variants the sample covered. Errors cluster by page template, so the useful
  question is whether every format was checked.
- **Accuracy first.** Tune each collector to its own site. Harvest as much event, venue and performer information
  as the site publishes.
- **robots.txt:** may be ignored from now on. Every request it would disallow gets `robots_disallowed = true`
  (requests log and observation provenance). `docs/venuesites/blocked-sites.md` keeps the count of affected events.
  Keep honoring each site's crawl-delay. Still never sign in, create accounts, solve CAPTCHAs, or get around bot walls or rate limits (403/429 stay
  blocked).
- **SmallsLIVE price (Smalls, Mezzrow, Jazzcultural):** when the venue's own page shows no price, show no price. The
  only exception is a price from the page it links to for buying that event's tickets (the TicketWeb event page).
  Implement this as a per-venue config flag, `site_price_authoritative`, read by display rule VS2; set it for all
  three rooms, and add a rules-register row.
- **Second sources for custom-collected venues:** where a venue with a bespoke (tier 4) collector also publishes its
  events in another format or on another site (a platform page, a ticket seller, iCal), collect that too, eventually.
  Agreement between the two is the ongoing accuracy check for both collectors. Record each known second source in
  the registry now; build them as capacity allows.
- **Expansion order:**
  1. Improve the 20 accepted venues (Phase 1).
  2. Then venues on platforms we already have collectors for (group A, Phase 2).
  3. Later rounds alternate between group B (a known platform without a collector; build one when ≥2 venues share
     it) and group C (custom sites), picking the most important venues and events in each.
  Record this order in the decisions log.

## Using less Claude usage (accuracy still comes first)
- All fetching, discovery, platform fingerprinting, OCR and repeat runs happen in GitHub Actions, which costs no
  Claude usage. Use pipeline output (counts, diffs, health flags) to decide what to look at.
- The main session makes the fixes. Spawn agents only for **independent checks**: one checker agent per batch,
  covering several venues. Use builder agents only if a batch is too large for the main session.
- Compare runs with scripts (`accept.stability`, diffs of fields between runs), not by reading pages.
- Use the built-in browser only to understand a site's structure, not to collect data.
- Before a long stretch of work, update this prompt's progress section. If usage runs out, schedule a resume
  (`send_later`) with the current state.

## Phase 1: improve the 20 accepted venues
Waverly's vetting notes are in the sheet https://claude.ai/artifact/3oXQsCC7keKP5nocNPPQYx (column `correction`; read
it back with `vetting read`). Turn each note into a fix that works for every page format on that site, and where the
cause is shared, fix it for the whole platform.

1. **Data contract v1.2.** Add to `docs/venuesites/data-contract.md` and `extract.build`:
   - `event_type`: jam session, album/record release, happy hour, residency, holiday show, other, or null.
     Evidence comes only from the site's own words.
   - `purchase_minimum`: text such as "one drink minimum", plus a parsed form where clear.
   - Performer links per performer: website, Instagram, Spotify, Bandcamp, YouTube and other socials, using the
     existing `website` / `socials` fields.
   - Group performers: one link for the whole act ("MOMENTUM WEBSITE") creates a performer for the group, with
     that URL.
   - `title_raw` stays as published. `event_name` becomes the clean name. Performers listed inside a title may be
     split out **only** with a per-venue pattern in config that the checker verifies (an exception to "never split
     names from titles alone").
2. **Venue fixes:**
   - **Five Spot:**
     - Read the weekly image's text with free OCR (tesseract in Actions) for the cover price, hours and dates.
       Cross-check against Waverly's pattern: $20 Tue–Thu, $30 Fri–Sun; Monday jam "No Music Charge" = free.
     - Capture per-artist web and Instagram links.
     - Use full titles (e.g. "RECORD RELEASE "HOUSE OF TRANE"").
     - The Monday jam: event name "EVERY MONDAY [JIHEE HEO] w/ Jam Session", type jam session, host Jihee Heo as
       headliner with links.
   - **The Pocket:**
     - Capture the Instagram links beside the artists and the Spotify link lower on the page.
     - Keep one event per set: 7 and 9 pm are already separate. Check that multi-day runs (Dec 19–20, 23–24)
       produce every set.
   - **Bar Bayeux:**
     - Clean event names ("SAT 8 & 9:30 - …" → name, sets, performers).
     - "w/" support performers; "album release show" as `event_type`; jam session house band as headliner.
     - "one drink minimum, tips encouraged" → `purchase_minimum`.
3. **Sweep all 20 venues for the same kinds of gaps.** Check each site for:
   - performer links;
   - prices held only in images;
   - event types;
   - purchase minimums;
   - titles that combine times and names.

   Fix what is found. Also record `robots_disallowed` sources, and add second sources for the custom-collected
   venues (Blue Note, Vanguard, Django, Five Spot, Pocket, SmallsLIVE, JALC/Dizzy's) to the registry.
4. **Unlocked by the robots.txt decision.** Re-run and check:
   - Bar LunAtico, with its `/api/` calendar;
   - SmallsLIVE's calendar JSON, as a second source that must agree with the sitemap walk;
   - Groove and Sour Mouse, through the Wix events API (fetching the page to get its token is normal page loading).

   Accept the ones that pass the standard.
5. **Re-check every collector that changed:** two runs after the fix, then an independent checker.
   - The checker also looks for any **events or fields the site publishes that we don't collect**, not only for
     errors in the fields we do collect.
   - Also check that the vetting rows Waverly marked are fixed.
6. **Integrate.**
   - Run `emit` → event dedupe → display → linking, then the performer pipeline (Actions), so new performers and
     links are consolidated.
   - Snapshot and compare against `after.json` from round 1.
   - Add new vetting rows only for changed fields and new venues.

**Check-in A (short message):** report:
- what was fixed;
- fields gained (performer links, prices, types);
- any venue that newly passed or fell back;
- the robots.txt-flagged event count;
- anything that needs Waverly's decision.

Wait for her go-ahead only if a decision is needed; otherwise continue.

## Phase 2: expand to group A venues (platforms we already collect)
1. **Find candidates for free.** Run discovery in Actions over the ranked list (`priority.csv`) beyond the top 40
   (a few hundred venues). Tag each venue with:
   - its platform;
   - group A / B / C (A = a collector exists in `adapters.py` / `plat/`);
   - blocked status.

   Update the registry with the discovery results (`status` is still "unchecked" in it).
2. **Prioritize small, hip, DIY venues.** Waverly's examples of the target kind:

   | Venue | venue_key | Rank now | Note |
   |---|---|---|---|
   | Baby's All Right | v_ec7b560dec02 | 34 | |
   | Gold Sounds | v_00327e4c21c6 | 175 | |
   | Rubulad | v_56fb5ac2ecf6 | 243 | |
   | Littlefield | v_9ae2056a7143 | 76 | |
   | Nublu | v_b878cae5a990 (Nublu Classic), n:nublu151 (Nublu 151) | 195 / 148 | two rooms |
   | The Stone | v_fe70cabdecdf | 54 | |
   | Public Records | v_b2857b248dec | 84 | rooms incl. Sound Room |
   | Basement | v_164b03eb6189 | 272 | |
   | TV Eye | v_37476141178c | 35 | blocked (403): skip unless that changes |
   | Trans-Pecos | v_eb5504575e94 | 87 | |
   | Wonderville | v_f4c45726e245 | 374 | |
   | IBEAM | v_363d6773faec | 61 | |

   - Most of these rank low only because aggregators under-list them; the coverage gap is the point. So
     discovery in Actions also counts the **December events each venue's own site shows**, and scoring uses that
     count in place of the aggregator volume wherever it is larger.
   - Score a DIY/hip profile from signals and check it reproduces the list above. Signals:
     - venue type: bar, club, gallery or DIY space rather than arena, theater or institution;
     - small size; no major ticketing parent;
     - ticketing through Dice, VenuePilot, Viewcy, Eventbrite, Squarespace, or none;
     - listings on Oh My Rockness / DoNYC rather than Ticketmaster.

     Calibrate it so these venues rank high, but don't hand-boost them.
   - Discover the example venues first. Any that are group A join the first batch; record the group (A/B/C) of the
     others.
   - Document the scoring in `docs/venuesites/README.md`. Send Waverly the top 20 with one-line reasons, then start
     on them.
3. **Build in batches of about 10.** Each venue gets a config on an existing collector; fix the shared collector
   where a venue shows a new variant. Then two Actions runs, then one checker agent per batch. Venues that need
   new code beyond a small collector option move to group B or C with a note in the registry.
4. **After each batch:**
   - emit → dedupe → display → linking → performer pipeline;
   - a short report: venues accepted, events added, fields filled, conflicts;
   - a vetting sheet with about 10 rows per new venue, added to the existing sheet or as a new tab.

**Check-in B (after the first batch):** report:
- accepted and failed venues and why;
- coverage gains;
- the projected group A pool size;
- whether to continue in batches without checking in (default: continue, checking in every two batches).

## Keep the records current
- `docs/venuesites/`: decisions-log, lessons-learned, platforms, blocked-sites, open-decisions,
  integration-report.
- `docs/rules.md` and `docs/sources.md`.
- Project docs `claude/venue-site-record.md` (add a round 2 section) and `claude/music-map-playbook.md`. Note there
  that `PRIVATE_DATA_TOKEN` is already set and working; it was wrongly listed as missing.
- Update this prompt's progress section before the chat gets long.
- End with a short report:
  - improvements to the 20;
  - newly accepted venues and their tiers;
  - failures and why;
  - coverage gains;
  - vetting sheet links;
  - what waits on Waverly.

## Progress
- **2026-12-11 ~02:00 ET (session 1).** Vetting sheet labels are empty; Waverly's notes are the ones in this prompt.
  - Done (commits `dbf3790` … `723d6bb`): robots.txt read but not enforced (`Page.robots_disallowed`,
    `Ctx.disallowed`, run json `robots_disallowed_*`, `runs/<run>/<id>.requests.jsonl`, `extras.robots_disallowed`),
    crawl-delay kept. Contract v1.2 in `extract.build` (`title_raw`, `event_name`, `event_type(_raw)`,
    `purchase_minimum(_parsed)`, per-venue `title_performers` patterns, performer `host`/`group`/`name_basis`); emit
    passes them on. VS4 `site_price_authoritative` (SmallsLIVE config; `eventdisplay/build.py choose_price`).
    Second sources: `data/venuesites/second_sources.csv` merged into the registry; SmallsLIVE calendar JSON collected
    as a check-only source (`bespoke/smallslive_json.py`, `accept agree`). Five Spot v2 (per-performer links, group
    act, full names, Monday host, poster OCR cover via tesseract in Actions). Pocket v3 (Spotify/YouTube embeds to the
    headliner). Bar Bayeux title pattern. LunAtico month API. Groove = Eventbrite organizer 37068192633 behind its Wix
    calendar (eventbrite_org). Sour Mouse = public Google Calendar iCal (RRULE expansion added to `ical`). Run census
    of act links / flyer images per venue (`link_census` in run json).
  - Run 1 after fixes triggered (`723d6bb`). Next: run 2, stability, one checker agent for the changed collectors,
    then integrate (emit → dedupe → display → linking → performers), Check-in A.
- **2026-12-11 ~06:00 ET (session 2).** Found: after run 1 (48726835219) the fixes `c544aaf` (act links from
  event bodies) and `dbca1ca` (SmallsLIVE JSON night rule, Five Spot footer OCR); runs 2–3 (48728476035,
  48730074635) after them; discovery v2 (`71c1360`) run over the 13 calibration venues + ranks 41–400
  (48731848696). Now: stability on runs 2–3, one checker agent for the changed collectors, integrate, Check-in A;
  then Phase 2 scoring from the discovery output.
- **2026-12-11 ~11:00 ET (session 2, cont.).** Runs 2–3 stable for all 21 collectors (100% same slots, no field
  changes). Sweep fixes (`d4c9240`): Pocket v4 (page lineup lines → headliner/band, purchase minimum from seating
  text, title pattern fallback), eventbrite_org v4 (purchase minimum from event pages: Groove, Cafe Wha?),
  checker-verifiable `title_performers` patterns for Cellar Dog, Terra Blues, Groove, Cafe Wha?, Sour Mouse.
  Performer share now: Pocket 9→86%, Cellar Dog 0→92%, Terra Blues 23→100%, Groove 0→84%, Cafe Wha? 0→87%,
  Sour Mouse 0→73%. Run 48807374284 = first run after; second run triggered (`f025896`). One checker agent running
  (report → scratchpad `checker_round2.md`). `snap` step added (structure-only page snapshots) but its Actions
  trigger was refused by the session's permission check; not needed further. Discovery: 19 probes had been cut at
  120k before their summary keys (fixed, re-run); phase-2 ordering `musicmap/venuesite/diy.py` → `phase2_rank.csv`
  (README section). Next: checker results → fixes → integrate → Check-in A; then Phase 2 top 20.
- **2026-12-11 ~12:15 ET (session 2) — Phase 1 done, Check-in A sent.** Two independent checkers
  (`checker_round2*.md` in the session scratchpad; summaries in the decisions log and `acceptance.csv`). All 20 stay
  accepted; LunAtico, Groove, Sour Mouse failed (reasons in `acceptance.csv`). Integrated (map 1,420, app 1,418;
  `integration-report.md`); vetting tab "Round 2 changes" (68 rows); performer fetch triggered (`c122507`), local
  review pending. Open decisions 11–14. **Next: Phase 2 batch 1** = top 10 group-A unblocked venues of
  `data/venuesites/phase2_rank.csv` (verify each venue's own calendar first; group-A tags from discovery are hints),
  configs on existing collectors, two runs, one checker; then emit → rebuild → short report + vetting rows.
- **2026-12-11 ~15:00 ET (session 2) — Phase 2 batch 1 built.** Waverly: SmallsLIVE may be the third source after a
  room's own site and ticket page where it's officially affiliated (decisions log). Dice-widget venues re-tagged group
  B (`phase2_groups.csv`). Batch 1 (9): Wonderville, Freddy's, Lowlands, Kato Sake Works, Peck Slip Social, The
  Broadway, Market Hotel, Trans-Pecos, Bowery Palace — configs with music filters and title patterns, stable over two
  runs (48848203738/48848593571; Bowery 48849114172/48849397745). Judson, Purgatory deferred. Checker running →
  scratchpad `checker_p2b1.md`. Next: fixes, set accepted, emit → rebuild, batch report + vetting rows, Check-in B.
- **2026-12-11 ~14:30 ET (session 2).** Batch 1 checks 1–2 (`checker_p2b1.md`, `checker_p2b1b.md`): only Wonderville
  and The Broadway reachable; both failed on fixable defects, fixed (runs 48855588113/48856212075, stable; accepted
  venues unchanged). Check-in B sent. Waverly: ping her at the start of each check (decisions log). Check 3 running →
  `checker_p2b1c.md`. Next: accept what passes, emit → rebuild, batch report + vetting rows; batch 2 = next group-A
  venues in `phase2_groups.csv` (Wood Shop/Sugar Mouse need Inffuse ids; Hart Bar iCal; Union Hall, Elsewhere,
  St. Mazie, Anyone Comics Eventbrite; People's Forum tribe).
- **2026-12-11 ~15:50 ET (session 2) — batch 1 integrated.** Check 3 (`checker_p2b1c.md`): Lowlands, Kato Sake Works,
  Peck Slip Social accepted; Wonderville, Freddy's, The Broadway, Bowery Palace failed (fixes in for Wonderville /
  Freddy's; Broadway 8PM line, '&' co-headliners and Bowery lineups open); Market Hotel, Trans-Pecos unverifiable
  (JS widget). Found and fixed: single-source venue-site events had been hidden (date confidence 0.8) → rule VS7; the
  stale aggregator duplicates that surfaced → rule VS8. App 1,418 → 1,666 events. Vetting tab "Phase 2 batch 1" (27
  rows). Next: batch 2.
- **2026-12-11 ~17:00 ET (session 2).** Freddy's Bar and Wonderville accepted (accepted so far in Phase 2: Lowlands,
  Kato Sake Works, Peck Slip Social, Freddy's, Wonderville). Batch 2 (Hart Bar, IBeam, One Flight Up, An Beal Bocht,
  Bowery Ballroom, Stone Circle, St. Mazie, pinkFROG) built and stable, but two checks (`checker_p2b2*.md`) could not
  reach the sites: the first fetch prompt timed out, after which the tool refuses further prompts for that agent.
  Open with Waverly: how checker fetches get approved (prompts from background agents may not reach her). Open fixes:
  The Broadway (separate "8PM" line, '&' co-headliners), Bowery Palace (page lineups), Hart Bar ' X ' bills,
  St. Mazie "Miss Maybell" pattern gap.
- **2026-12-11 ~18:00 ET (session 2) — batch 2.** With Waverly approving prompts live: IBeam, Bowery Ballroom, One
  Flight Up accepted (One Flight Up's Resy links are reservations: empty ticket_url is correct by rule). Fixed and
  re-checking: St. Mazie ("$35 pp minimum order"), Stone Circle (iCal UTC times → local, so 7 pm shows keep their
  start; site event pages from ticket slugs). Open: An Beal Bocht (Square ticket link on one page not reached), Hart
  Bar (Google Calendar embed is robots-disallowed for the checker → unverifiable), pinkFROG deferred (venue page lists
  shows not on Eventbrite), Union Hall deferred (comedy-heavy; needs description filter), The Broadway / Bowery Palace
  open defects, Market Hotel / Trans-Pecos unverifiable (JS widgets). Map 1,692 performances, app 1,690 events.
  Next: batch 3 from `phase2_groups.csv`; then the Dice collector (group B, 36 venues).
- **2026-12-11 ~21:45 ET (session 2) — batch 3 built.** Superior Ingredients, Friends and Lovers, B Scene, Starr Bar,
  Soho Live, Brooklyn Art Haus, Bar Milagro: configs, filters, title patterns, stable (48916131827/48916337288).
  Good Room, Roulette deferred (VenuePilot id not in page HTML). Check (`checker_p2b3.md`) blocked: the first fetch
  prompt timed out. Leads to verify: B Scene rows lack start/ticket, Superior Ingredients missing Dice links,
  Bar Milagro fee-inclusive prices. Next: re-run the batch 3 check when Waverly is present; then the Dice collector.
- **2026-12-12 ~04:45 ET (session 2) — batch 3 accepted (5 of 7).** Checks p2b3c→p2b3g (checker agents, WebFetch with
  Waverly approving). Accepted: Superior Ingredients 6/6, B Scene 12/12, Bar Milagro 5/5, Starr Bar 13/13, Friends and
  Lovers 16/16 (all fields correct on every event checked; stable). Deferred: Brooklyn Art Haus (filter/venue mix-up),
  Soho Live (VenuePilot widget lacks lineup/price/doors). Fixes on the way: robots.txt now RFC 9309 (wildcards; the
  Squarespace `?tag=` lists were never flagged — F&L now reads /upcoming); Squarespace v9–v12 (dated Dice slugs pick the
  event's own link, room word breaks same-night ties, page+excerpt links counted once, tags from class tokens and event
  pages, event-page body without the column wrapper, bare-hour 'Doors at 6' / 'Show starts at 7', 'Doors 7PM Music 8PM',
  promoter /tickets links, 'Band @handle' lineups for Starr Bar); Eventbrite v6 (listed Free + no stated charge = free);
  prices '$5 online / $10 at door' and lone 'early bird' as advance; false frees ('free of…', 'Free roses', 'Kids under
  1 are free'). Waverly decided: prose-only performers not required; drag nights that bill a DJ count. Integrated
  (post_b3): map 1,694→1,693 performances, 157 venues with points; app 1,691 events. Most batch-3 nights are DJ/dance
  nights or unnamed acts, so few reach the map (M5 DJ rule, ES1 performers required). Vetting tab "Phase 2 batch 3"
  (52 rows). Phase 2 accepted total: 15. Next: Dice collector (group B, 36 venues); open defects list unchanged.
- **2026-12-12 ~05:20 ET (session 2) — decisions 11–14 done; Dice collector started.** Waverly: VS4 kept (sliced
  TicketWeb pulls later, rules.md); listening party ≠ album release; Five Spot home carousel read (v4; agrees with the
  shows page, no NYE yet); Basement and Rubulad moved up by hand (`diy.py` MANUAL_TOP). She will label the vetting sheet.
  Now: `dice_venue` collector (dice.fm/venue/<slug> __NEXT_DATA__ profile.sections[].events; event pages for lineup,
  doors, age, price) — first batch: Basement, Union Pool, Pianos, Sleepwalk, Alphaville, Saint Vitus, Cassette, Gold
  Sounds, The Delancey, Madame X (slugs from probes' dice.fm/venue links). Then two runs, one checker, integrate.
- **2026-12-12 ~11:30 ET (session 2) — Dice batch 1 built.** `plat/dice_venue.py` v3 (DICE venue page Next.js data;
  each event page's serialized store: lineup with DICE's headliner flag, doors when different, age, all-in price,
  DICE tags; list-cut guard when a venue's 30-event list ends before Dec 31). Stable over two runs
  (48962690560/48962881583): Union Pool 11, Pianos 13, Sleepwalk 19, Alphaville 28, Saint Vitus 9, Cassette 21, Gold
  Sounds 9, The Delancey 6, Madame X 3, Public Records 16. Basement deferred (DICE page empty; site is a JS app).
  Next: checker (ping Waverly first), accept, integrate, vetting tab "Dice batch 1"; then Rubulad (group C) and more
  Dice venues.
- **2026-12-13 ~00:30 ET (session 2) — DICE on hold; batch 4.** DICE robots.txt blocks ClaudeBot, so WebFetch checkers
  can't open dice.fm (pd1); Waverly: check DICE in the built-in browser once she can run the desktop app — on hold.
  dice_venue v4 fixed pd1's data defects (roles from playing order, $0 RSVP ≠ free, doors, fees label, DICE-tag
  filter). Held DICE configs: Union Pool, Pianos, Sleepwalk, Alphaville, Saint Vitus, Cassette, Gold Sounds, The
  Delancey, Madame X, Public Records, The Sultan Room, Rough Trade. Batch 4: The DL accepted (15/15, p2b4b; JSON-LD
  same-night events now kept apart); 3 Dollar Bill open (labeled description lineups, a contest prize, Gaytivity doors);
  Elsewhere deferred (build from elsewhere.club). Shared fixes: prizes not prices, Eventim links, overnight to 8 AM =
  one night, "video release party" ≠ album release. Integrated: map 1,691 performances, 156 venues with points, app
  1,689 events. Phase 2 accepted: 16. Next: 3 Dollar Bill lineup labels; Elsewhere (elsewhere.club); more group A.
- **2026-12-15 ~20:45 ET (session 2) — 3 Dollar Bill ready for re-check.** Squarespace v14: labeled lineups
  (`lineup_labels`: Hosts / Starring / Featuring / Shows by / Music by / Sounds by / DJs; a block stops at dates,
  ticket lines, the venue name or another label), 'show starts at 4pm'; prices: winners' prizes are not prices. Stable
  (49688712904/49689093479). Other Squarespace venues unchanged by the code (differences = site edits: a Jazz Gallery
  lineup, a past Superior Ingredients link). Still empty: irL word's lineup (label format unseen). Note: other sessions
  merged AEG, Tockify and WordPress side collectors into main (not through acceptance). Next: 3 Dollar Bill re-check
  (ping Waverly), Elsewhere from elsewhere.club, more group A; DICE checks wait for the desktop app.
- **2026-12-16 ~00:30 ET (session 2) — DICE accepted; scrapercheck reconciled.** Waverly at her desktop: DICE checked in
  the built-in browser (pd2 → pd3 → final). Accepted: Union Pool, Pianos, Sleepwalk, Saint Vitus, Cassette, Gold Sounds,
  The Delancey, Public Records, The Sultan Room, Alphaville, Rough Trade NYC (dice_venue v6), and 3 Dollar Bill
  (Squarespace v15 labeled lineups). Madame X held (no December music event). Scrapercheck reconcile
  (`scrapercheck-reconcile.md`): Vanguard nb-hyphen ranges fixed; rest = site changes / second sources / conventions.
  New rule VS9: emit keeps past December nights from earlier runs (same config) once sites drop them. Map 1,730
  performances, 158 venues with points; app 1,728 events. Phase 2 accepted: 28. Future work: `future-work.md`
  (also: vetting tabs for DL, 3 Dollar Bill and the DICE venues; conflicts rose 102 → 123 with VS9, review).
