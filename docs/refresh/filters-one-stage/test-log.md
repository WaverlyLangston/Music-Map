# Test log: one filter stage on freshly collected listings

Asked by Waverly, December 31, 2026 (overnight; resume when usage resets). Test branch `refresh-filters-test`, made from `filters-one-stage`; nothing here reaches `main`.
Sources: eventbrite_api, eventbrite, resident_advisor, dice, donyc, allevents, songkick, brooklynpaper_events, amny_events, ohmyrockness, partiful, humanitix_events,
clubfreetime, and the 118 accepted venue sites. Not JamBase (it refused our reader) and not TicketWeb (5 hours, only 62 filter drops); both keep their last rows.
Then the link and description check, and the local rebuild.

Old flow for comparison: the same new listings without the ones the old rules dropped (tags `dropped_before`, `location_unknown`, venue-reader and Eventbrite tags), through main's code.

- 2026-12-31 00:55 ET: old rows of the rerun sources removed on this branch (a rerun adds to them); event sources started. next: venue sites, then eventdisplay jobs, rebuild.
- 01:20 ET: merge rehearsal: `main` is an ancestor of `filters-one-stage` (fast-forward). With `refresh-reader-fixes-2026-12-30`: conflicts only in `config/venuesites/v_eb0c184e86fe.yaml`
  and `docs/usage-log.md`. App typecheck, build and 142 unit tests pass with the branch data. Venue sites run 52911399713 and events run 52911394557 going.
  next: when both are done, pull; trigger `run_eventdisplay.sh` (linkcheck shards + descscore) after a local dedupe; then new flow and old flow rebuilds.
- 01:55 ET: venue sites done (118 venues, all jobs passed; 579 of 3,992 upcoming listings tagged when first read, nearly all rightly). First passes found and fixed: Songkick copies
  bringing comedians and a fashion week past the venue's own "not music" (FT10), "LIVESTREAM" copies, party names read as acts, DoNYC pages counted as DJ links (FT11), an old
  slip that hid the "location unknown" note. next: when donyc, dice, ohmyrockness and eventbrite end, run both flows on one snapshot, compare, review every gain and loss.

- 03:28 ET: `main` has moved (now 1a554adf). Merged this branch into it on `filters-candidate`: 465 tests pass; FT10 here renamed FT12 there (the lost-shows branch has its own FT9 and FT10). Next: compare current main's code with the candidate on one snapshot, once eventbrite_api ends.
- 04:21 ET: this branch now holds current main's code and data too (merge of `filters-candidate`; trial merge with `refresh-lost-shows-2026-12-31` also clean in code, 478 tests pass). Compared current main's flow with ours on one snapshot
  (eventbrite_api still partial): 5,003 -> 5,074 displayable from Dec 31; 91 gained, 19 "lost" of which none is a concert (HR with Liza Banks x8, NightGowns, Beyond Vaudeville, Come & Sing, Battle of the Badges, John Kiriakou x2, Fashion Week; the rest
  are still shown under another listing). Fixed: party name glued to the first act. 46 gained shows have no link until the link check runs.
  next: linking of both copies; when eventbrite_api ends (~05:35 ET), dedupe, targets, linkcheck x12 + descscore on this branch, final passes, Playwright.
- 04:34 ET: linking of both copies done. App shows Dec 31-Feb 28: live 4,553; current main's flow on the new listings 4,736; ours 4,792 (63 gained, 14 lost, none a concert). Found in BOTH copies: ~45 shows at TV Eye, Geffen Hall, Jazzcultural lost in
  linking because the new listings' addresses had no coordinates (the geocode step had not been run). Running `ticketvenue geocode+summary` now, again after eventbrite_api. Also: my copy script had left out the flyer-read performers (*__img); fixed.
- 05:01 ET: full Playwright suite on our app data: 135 passed, 27 skipped, 3 failed. The two "first load 12-31 23:30" failures also fail with the live app file (few shows left that late, not ours); the load budget passes when run alone
  (it was sharing the machine). geocode + ticketvenue done for all but eventbrite_api (still going; GitHub stops a job at 6 h = 06:51 ET, partial rows are kept). Running pass m2 (both flows, coordinates in) and its linking.
- 05:45 ET: pass m2 with coordinates: 5,010 -> 5,086 displayable, 92 gained, 18 "lost", again none a concert. Linking of m2 running. next: when eventbrite_api ends (latest 06:51 ET), geocode again, dedupe, targets, linkcheck x12 + descscore, final pass m3 + linking, report.
- 06:05 ET: m2 linked: 4,761 -> 4,825 shows in the app, 65 gained, 13 lost (none a concert); TV Eye and Geffen Hall are back. 95 shows of the live map are missing in BOTH flows, most because the new listings' links and descriptions have not been checked yet
  (Olivia Rodrigo at Barclays reads as borderline without them) or eventbrite_api is not complete. Link check of the unopened links (not Eventbrite's, that site is still being read) and descscore started.
- 06:37 ET: eventbrite_api finished (3,763 kept; 1,010 organizers). Found and fixed a fault that is also on `main`: an empty link-check part file (part_13_of_14, left by the last refresh) made every later link check stop with an error.
  Links opened: 3,245. Running geocode for eventbrite_api, the last 1,597 links (Eventbrite) and descscore; done about 07:45 ET. next: pass m3 + linking, read results, report.
- 06:45 ET: geocode done; pass m3 dedupe running in both copies; display + linking follow when the Eventbrite link check ends.
- 07:44 ET: all link checks done. Display + linking of m3 running in both copies, then a third copy with the lost-shows branch added.
- 07:58 ET: m3 display (complete data, links and descriptions checked): 5,011 -> 5,078 displayable, 83 gained, 16 "lost" (all read: no concert among the lost; 82 of the gains are music). Fixed: "5 Hour Premium Open Bar" read as an act (Sony Hall NYE party);
  John Kiriakou's two talks at Gramercy ruled out (the live map shows one). Linking of both, then a copy with lost-shows added; then report.
- 08:48 ET: final linking: 4,759 -> 4,813 shows Dec 31-Feb 28, 60 gained, 13 lost (none a concert). Built `filters-ready`: current main + this branch's code, rules and tests only (no listings). Found there: a rebuild before any new collection would have crashed
  (listings collected before the tags have no tag column); fixed. 38 live shows (Brooklyn Music Kitchen) are missing from the test because eventbrite_api needs two 5 h passes and the test ran one: run the second before these listings go live.
- 09:58 ET: FINISHED. `filters-ready` rebuilds on main's present listings (20 gained, 0 lost after the DJ Tara fix); with lost-shows added 4,839 shows, 0 lost. Report: test-report.md.
- 10:40 ET: main moved (lost shows live); `filters-ready` brought up to it and rebuilt in full on the live listings: 4,585 -> 4,597, 0 lost.

## Step 2: the overnight listings (Waverly said yes, 2026-12-31 17:25 ET)
- 17:33 ET: code live on main (e9659c93, 4,597 shows). This branch = main + the overnight listings. eventbrite_api continuing from its checkpoint (442 of 1,010 organizers done): run 53048286517, ends about 23:15 ET at the latest.
  next: if organizers are left in data/events/checkpoints/eventbrite_api.json, run `scripts/run_events.sh eventbrite_api` again; then `geocode+summary`; targets of unopened links, linkcheck, descscore; take lock-rebuild; emit, eventdedupe_all.sh 4,
  eventdisplay_all.sh, run_linking.sh; python scripts/compare_map.py origin/main (PB1), read every loss and gain; app tests. Push only to this branch. Show Waverly the comparison; nothing goes live without her yes.
- 23:30 ET: a scheduled session took over these steps (Waverly's one-time task). Run 53048286517 ended by itself (status partial): 918 of 1,010 organizers done. Started the one further eventbrite_api pass for the other 92.
  next: geocode+summary, then as listed above.
- 2027-01-01 00:03 ET: eventbrite_api complete (run 53088453714, status done, 992 organizers listed this pass, 0 errors). Running geocode+summary.
- 00:10 ET: geocode+summary done (run 53091880420). `main` has not moved. 1,051 upcoming links never opened, all Eventbrite; link check (one job) and descscore started. next: lock, rebuild.
- 02:10 ET (2027-01-01): links opened (1,051, all live), descscore done, lock-rebuild taken, first rebuild done: 4,542 live -> 4,825 new from Jan 1, 64 live shows gone, 344 gained. All 64 traced. Three faults in our data/code, fixed with tests
  (`tests/test_recollected_listings.py`): acts read from flyers stayed behind with the old listing ids (FL1, `images.carry_over`); six 54 Below concerts taken off by their "LIVESTREAM" copies (`filters.online_copy`);
  TicketWeb page titles ("Tickets for X | TicketWeb - ...") competing with the show's own name. Second rebuild running.
- 03:45 ET: last rebuild done (five in all; one was cut off by a restart and resumed from its genre step). Also fixed: "Improv Spaces" read as comedy (Rock City Falls Trio is back); listings set aside still lent their name and start
  (four 54 Below shows read 9:00 instead of 9:30, one was titled "LIVESTREAM"; the ordering fault is on `main` too). Result: 4,542 live -> 4,848 new from January 1, 38 live shows gone, 343 gained, Brooklyn Music Kitchen 57 -> 57.
- 03:55 ET: FINISHED, not live. 485 pipeline tests, app typecheck, unit tests and build pass. Report: test-report.md, last section. Waits on Waverly: publish or not.
- 19:45 ET: Waverly said yes ("publish and fix"). Corrections c004-c032 applied, linking rebuilt: 4,853 shows from January 1, 29 live shows gone. Merged to `main`; branch archived as `archive/refresh-filters-test`.
