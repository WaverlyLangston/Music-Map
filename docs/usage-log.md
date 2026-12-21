# Usage log

One line per session, added at the end: what was done, checker agents used, fetch prompts Waverly approved (roughly).
Read it before planning checks, and pick the cheaper route that worked.

| Date | Session | Done | Checker agents | Fetch prompts |
|---|---|---|---|---|
| 2026-12-16 | cloud | Organized the docs; gathered and published Jan–Feb 2027; fixed what broke; read 81 performer proposals, 99 event links, 37 pairs; seven collectors checked live and fixed | 2 | 9 (3 worked, 6 timed out unanswered) |
| 2026-12-16 | cloud, evening | Rules for missing names and performers (ES9–ES13), genre and composer lists, Dizzy's early sets; 79 more shows | 0 | 0 |
| 2026-12-18 | cloud, night | Waverly's 8 sheet answers, price rule, repairs to 4 venue collectors and the Eventbrite reader; 48 more shows | 0 | 0 |
| 2026-12-18 | cloud, evening | Rules page checked against the code; date control on the map | 0 | 0 |
| 2026-12-20 | cloud | Runs of nights (ED8, ES15-ES17), sold-out evidence (ES19), open mics (ES18), slot duplicates (ES20), genre step GN1-GN6 (not shown); 5,841 links opened again in Actions; December rebuilt; genre check sheet | 0 | 0 |
| 2026-12-20 | cloud, genre round (evening) | Step 0; Bowery Palace, The Broadway, Groove (series dates), Young Ethel's accepted; Purgatory rejected; Live Nation module; 11 genre drafts checked (none pass yet); genre_rank.py; rebuild | 3 (defects, side drafts, re-check; one 5-hour usage stop mid-check) | ~6 (cloud browser for JS pages, Eventbrite; WebFetch fails on eventbrite.com) |
| 2026-12-21 | cloud, vet-venue-map-work thread | Sour Mouse: full Jan–Feb browser read, v6/v7 fixes, accepted, emitted; list of collectors on private or script-only feeds | 0 | 1 (cloud browser, Inffuse widget) |
| 2026-12-21 | cloud, vet-venue-map-work thread | Union Hall and Brooklyn Art Haus: eventbrite_music adapter (description/category/tag music filter), series expansion for BAH; both accepted with 0 music nights Jan–Feb; not emitted (nothing in window), no rebuild | 1 (first check failed BAH recall on series; re-check of the defect only) | ~3 (cloud browser for Eventbrite JSON; eventbrite.com blocked in the session's network) |
| 2026-12-21 | cloud, vet-venue-map-work thread | 17 Brooklyn/Queens venues: queue reservations and vet-drafts release; 13 configs, 6 accepted and emitted (Branded Saloon, NY Irish Center, Soup and Sound, Jalopy, The Wolfhound, Melrose Ballroom), WMC failed (VenuePilot listing), 4 built waiting for January listings, 5 rejected, Scholes to new code; ical UNTIL fix, squarespace_events v17/v18, viewcy v6; no rebuild | 2 (first check 4 failed; re-check of 3) | 2 (cloud browser: Pine Box, Branded, Sanger) |
| 2026-12-21 | cloud, vet-venue-map-work thread | 26 vet-drafts side collectors: two side runs each; 11th St. Bar, The Record Shop ("+" split) and The Red Lion accepted and moved to config/venuesites; Kaufman v3 (filters, event-page price and ticket link; opt-in detail jsonld_keys) still fails on 3 prices and 2 ages; 23 queue rows released with defects and next steps; two 5-hour usage stops | 4 (three batch checkers, one re-check) | 0 (checkers used a cloud browser for Tockify, Red Room, Irish Rep, Lincoln Center) |
| 2026-12-21 | cloud, vet-venue-map-work thread | The Bitter End (venuepilot v5 support lines, title act; config v2) and JALC Main Stage (jalc v4 lineups; blank seat-map price per Waverly, w-5) accepted; emitted; no rebuild | 3 (Bitter End check and re-check; JALC check and lineup re-check) | 2 (cloud browser: Bitter End widget, jazz.org calendar) |
| 2026-12-21 | cloud, vet-venue-map-work thread (evening) | Run-summary alarm for zero or below-half show counts (QUEUE c-alarm), test, one live run | 0 | 0 |
