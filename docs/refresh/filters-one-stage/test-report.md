# One filter stage: overnight test on a real collection (2026-12-31)

**Not live.** 13 event sources and 118 venue sites were collected again with the new code on `refresh-filters-test`. JamBase and TicketWeb kept their old rows. Addresses, links and
descriptions were then checked as in a normal refresh. Current `main`'s code ("old") and the new code were run on the same listings; "old" was given only what its rules would have kept.

| Dec 31 to Feb 28 | Old code | New code |
|---|---|---|
| Shows in the app | 4,759 | 4,813 |
| Gained / lost | | 60 / 13 |
| Venues with a show | 250 | 255 |
| Listings the old rules dropped at collection | 1,522 left out | kept, tagged |
| Event sources' listings set aside at the filter stage | | 1,815 |

**Lost (13), none a concert:** HR with Liza Banks and Rachel Coster (4 nights, listed twice each), Sasha Velour's NightGowns, Beyond Vaudeville, Battle of the Badges, New York Fashion Week,
John Kiriakou (talk). All are on the live map now.

**Gained:** mostly named DJ nights from Resident Advisor (Gabriela, Bossa Nova Civic Club, Basement, Mood Ring, Outer Heaven) and concerts (Birdland, 54 Below, Paragon, The Broadway, Smoke).
All were read. Doubtful: Konpa En Rose (HK Hall), Gbedu Galore (LilliStar), NYE at Grey Lady, Everything But The Girl listening night (Silence Please).

**Details of the 4,901 shows both have at the same time and venue:** 15 names and 50 lineups differ, mostly fuller lineups; 6 more sold-out marks. Three lineups got slightly worse
("Special Guest & More" at H0L0 January 23, "with DJ's ~" at Alphaville January 8, a cut act name at H0L0 February 5).

## Faults found and fixed
- Comedy, talks and a fashion show came back through Songkick and DoNYC copies when the venue itself says "not music" (FT12).
- An empty link-check file stopped every later link check. **Also on `main`.**
- A rebuild before any new collection would have crashed: older listings have no tag column.
- Party names and package wording read as acts ("5 Hour Premium Open Bar").
- DoNYC artist pages of resident bar DJs counted as music links (FT11).

## Checks
- `filters-ready` (current `main` plus this work, no listings): 467 tests pass; emit, event matching and the display step ran to the end on `main`'s present listings: 4,797 -> 4,817 displayable shows, 20 gained,
  0 lost (DJ Tara at Winter Jazzfest was lost at first; the DJ rule now counts the NYC Jazz Record).
- With `refresh-lost-shows-2026-12-31` added: 479 tests pass, full rebuild runs, 4,839 shows, nothing lost against this branch alone.
- App on the new data: type check, unit tests and build pass. Playwright: 135 passed, 27 skipped, 3 failed. Two fail with the live data as well; the load test passes when run alone.
- Merges without conflict with `refresh-lost-shows-2026-12-31` and `coverage-collectors`; with `repeat-nights` only in two list files.

## Before these listings go live
- `eventbrite_api` needs its second pass (about 5 h, free). A normal refresh does two; the test did one. Without it 38 live shows at Brooklyn Music Kitchen would go.
- Then geocode, link check, rebuild, and the lost-shows comparison (PB1) with the live map.
