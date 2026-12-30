# refresh-2026-12-28: run log (branch `refresh-2026-12-28`; nothing goes to `main` until Waverly has reviewed)

## Done
- **Stage 0:** lock, reservation, d-19; jobs write only to the branch they start from (`scripts/ci_git.sh`, `musicmap/gitbranch.py`),
  private store on a branch of the same name; snapshot `data/snapshots/live-2026-12-27/`; window Dec 27 – Feb 28.
- **Stage 1, part:** every venue source re-read except DICE shard 0 (see next); records merged with `collect/upsert.py`; draft venues fixed
  and checked by two agents (`venue-check-A.json`, `venue-check-B.json`); 13 moved to `config/venuesites/` as `building`.
- **Stage 2, part:** songkick, resident_advisor, nycjazzrecord, nycnoise, clubfreetime, salsavida, allevents, jambase, brooklynpaper, amny,
  classicalvoice, nyc_permitted_events, nycgovparks_events.
- **Stage 3 built and tested:** `eventdisplay/targets.py obs`, `linkstate.py`, LS1–LS3; `config/link_rules.json` on.
- **Stage 4 rules:** ED9 (dates must agree), ED10. **Stage 6 script:** `scripts/refresh_report.py <snapshot> <out>`.

## Running in Actions
52194347388 collect (DICE venues) · 52204140250 collect (venue_sites, 16 shards) · 52203929228 events (donyc, ohmyrockness) ·
the events run started last (eventbrite, eventbrite_api)

## Next, in order
1. When 52194347388 is done: `run_collect.sh "dice@0/3+dice_browse"` (shard 0 crashed on ZIP_RX, fixed). Never beside another dice.fm job.
2. When the crawl and DICE are done: put the earlier `dice*` and `venue_sites*` observation files (git `37f7607:data/collect/observations/`) in a
   folder and run `python -m musicmap.collect.upsert <folder>`; then Actions `geocode@0/2 geocode@1/2`, `geoapply+summary`.
3. `scripts/dedupe_all.sh 4`; `display targets`; `triggers/display.txt` sitecheck@0..7/8; `display build`; `core`; venuesite `registry`, `rank`,
   `discover`. Stop if a venue id in `config/venuesites/` or `data/curated/` disappears.
4. Events `dice`; then pass 2 `eventbrite eventbrite_api opendate humanitix_events posh partiful venuepilot ticketweb_events`; `ticketvenue geocode+summary`.
5. Venue sites: DICE drafts Xanadu, Somewhere Nowhere, Unveiled (side run, check, promote); `collect` every config twice (eventbrite and DICE
   venues not beside the event jobs); `accept stability`; `accept record`; `emit`.
6. `targets obs` → link check → `linkstate` → compare, score → `eventdedupe_all.sh 4` → `targets` → link check + descscore → `eventdisplay_all.sh`
   → `run_linking.sh` → performers → `run_linking.sh` → `scripts/refresh_report.py` → agent spot check.

## Draft venues: result so far
| Result | Venues |
|---|---|
| Checked, moved to accepted-candidates | The Stone (17/17 January nights match two other listings; its site opens only for our reader), Gramercy Theatre, Irving Plaza, Arthur's Tavern, H0l0, Common Ground, Kaufman (some reads come back short), Trinity Lutheran, Advent Lutheran, Black Spectrum, Christ and St. Stephen's, Smoky Mary's, Flairmaison |
| Nothing listed in the window | First Unitarian, Cabrini Shrine, Seeds, Apollo, Hostos, Symphony Space, St. Monica, Zürcher, Kvartira, Urbane Arts, The RAT, Irish Rep (plays only) |
| Not working or not complete | Ace Hotel (its calendar answers 403), Red Room at KGB (site not reachable), Brooklyn Society for Ethical Culture (only the first ~12 events load), Crown Hill (one of two shows missed), Moondog HiFi (no reliable times), Dream Downtown (one show, right; full list could not be checked) |
| Still to run | Xanadu, Somewhere Nowhere, Unveiled (DICE) |

## Findings for the final report
OpenStreetMap download now disallowed by Geofabrik's robots.txt: the December 2 records stay. The match on yesterday's data flags 28 date-conflict pairs.

## Finished, 2026-12-28
Stage 2: Eventbrite pages twice and API twice (stopped at its time limit with a few organizers left), venue readers twice, addresses looked up. Every blocked site was tried again once.
Stage 3: 22,646 links checked (runs 52304662338, 52327897495). Four listings are gone and left out of matching.
Stage 4: venue readers stable over two reads; 636 of 644 hand-checked shows found, 93% of core details right.
Stage 5: matching, display and linking rebuilt; app file on the branch.
Draft venues included in the end: 15 (the 12 above plus Xanadu, Somewhere Nowhere, Unveiled).

### Rules added in this run (all in docs/rules.md or docs/events/link-rules.md, each with a test)
VC1-VC4 keep confirmed venue details; LS1-LS3 listing link states; LK5 lost subdomains; ED9 dates must agree, runs of nights are not conflicts; CG1 comedians; L7 one wrong address; VS8b untimed listings the venue's own calendar does not show; Songkick entries at 2-7 am; genres never counted from two overlapping windows.

Performers: run 52360115488 (fetch, bios, MusicBrainz); 57 matches reviewed and accepted (batch r1228); linking and the app file rebuilt after. `mbretry` still to run for the rest.

2026-12-29: OpenStreetMap moved to its own AWS copy (run 52455690013, 8,763 places); TicketWeb venue-page reader (run 52457370879); Five Spot reader off; Kaufman reader bug fixed; collector review list started.

2026-12-29, 8 am check of TicketWeb: both passes finished (52457370879, 52465728110); the reader failed (recall 26%, [retest.md](retest.md)). Stopped there: no emit, matching, link check or rebuild, app file unchanged. The branch holds the new TicketWeb observations, so a rebuild from this branch would pick them up; `main` does not have them.

2026-12-30: TicketWeb passes 52695257726 and 52695292675 with later pages: passed ([retest.md](retest.md)). Older TicketWeb rows removed, geocode+summary (run 52757662948), emit, matching, display, linking and this report rebuilt on this branch; tests pass (419). App file 4,507 shows, 241 venues. Not live; no link check of TicketWeb pages (outside its hours).

2026-12-30, later: fixes L8, VS11b, CG3 and venue vf035; display, linking and report rebuilt on this branch. App file 4,576 shows, 242 venues; 422 tests pass. Not live.

2026-12-30: merged to `main` on Waverly's instruction and live. Before it: 422 pipeline tests, type check, 142 app unit tests and the build pass; 159 browser checks give 2 failures (New Year's Eve 11:30 pm fallback point) that the live data gives too; load time equal within noise (3.1–3.3 s, both over the 3 s goal). Way back: `git checkout 96ca949a -- app/public/data/app`, commit, push. Branch archived.
