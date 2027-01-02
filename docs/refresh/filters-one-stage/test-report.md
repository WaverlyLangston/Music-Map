# One filter stage: overnight test on a real collection (2026-12-31)

**The code went live on 2026-12-31 (Waverly); the listings collected overnight are not live.** 13 event sources and 118 venue sites were collected again with the new code on `refresh-filters-test`. JamBase and TicketWeb kept their old rows. Addresses, links and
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
- **`filters-ready`** = `main` of December 31, 10:00 ET (lost shows live) plus this work, code only, no listings. 480 tests pass. Full rebuild on the live listings: 4,585 -> 4,597 shows, 6 gained at venues and nights
  the live map lacks, **0 lost**.
- The new listings with lost-shows added: 4,839 shows, nothing lost against this branch alone.
- App on the new data: type check, unit tests and build pass. Playwright: 135 passed, 27 skipped, 3 failed. Two fail with the live data as well; the load test passes when run alone.
- Merges without conflict with `coverage-collectors`; with `repeat-nights` only in two list files.

## Before these listings go live
- `eventbrite_api` needs its second pass (about 5 h, free). A normal refresh does two; the test did one. Without it 38 live shows at Brooklyn Music Kitchen would go.
- Then geocode, link check, rebuild, and the lost-shows comparison (PB1) with the live map.

# Step 2: the overnight listings, completed and live (2027-01-01, Waverly's yes)
**Went live with 4,853 shows at 257 venues from January 1** after the corrections in "Before going live" below; the numbers up to there are the comparison she decided on.

Eventbrite's second and third pass finished (all organizers read, 0 errors); coordinates, 1,051 unopened links and descriptions checked; rebuilt on `refresh-filters-test` and compared with `main` (rule PB1).

| From January 1 to February 28 | Live | New |
|---|---|---|
| Shows | 4,542 | 4,848 |
| Gained / lost | | 343 / 38 |
| Venues with a show | 247 | 255 |
| Brooklyn Music Kitchen | 57 | 57 |

Gained and lost count venue, night and start time, so a show that moved counts in both.

## Lost (38), all traced; list in `docs/quality/lost-shows.csv`
- **Not music (14):** Liza Banks and Rachel Coster at Baby's All Right (8), Sasha Velour's NightGowns, Beyond Vaudeville, Battle of the Badges, New York Fashion Week, Come & Sing, Scaries (live karaoke).
- **Cancelled (1):** Ninajirachi, Terminal 5, January 18.
- **Moved or listed twice (7):** On Your Radar (now February 16), Jacob & Joe (January 29), William Hill III (sets now 5 and 7), Wendy Eisenberg (now Nublu, 8 pm), Nappy Roots and Irreversible Entanglements (one copy left each),
  Jessie's Girl (now February 12 at Brooklyn Bowl, **not shown there yet**: our stored page readings still have the old date).
- **No longer on the venue's calendar (4):** The Sonic Bullet (2 sets), Abe Fogle's late set, The Bodega Cats (DoNYC still lists it).
- **Concerts still listed but held back (4):** Composed in New York and 100 Years of Tom Jobim (Bloomingdale School of Music, January 22 and February 26), 21st Century Piano (St. John's in the Village, February 19): only Eventbrite's API
  returned them this time, without performers. Regina Belle (Harbor NYC, February 12): three spellings of the venue, none sure enough.
- **DJ and club nights still listed but held back (8):** House of Yes anniversary (January 16; two spellings of the title), TYLERFROMWHERE (renamed), Machine Thirst (new lineup), SAUNA (lineup withdrawn), DC's NYFW (RA now says venue TBA), Dune at ArtSpace
  (Eventbrite page not found again), Futch, Safaera (party wording).

## Gained (343), all read: music, mostly jazz
St. Mazie (53, a venue the live map lacks), Bar Bayeux (20, mostly second sets now listed on their own), Sunny's (19), The Django (17), Gabriela, Barbès, Jupiter Disco (11 each).
- **Not music:** Mutts Gone Nuts and The Color Purple (St. George Theatre, February 20 and 25), an exhibition opening (The Jazz Gallery, January 8). **Unclear:** Hot Girls Take Over the Music Industry (Berlin, February 17).
- **Wrong morning times from the venues' own pages:** Crazy and the Brains (Berlin, February 20, 7:00 AM; doors are 6:30 PM), ICU (The Broadway, January 10, 10:30 AM; three other sources say 7 PM).
- **Probably listed twice:** WayV (Madison Square Garden, February 11, 7:30 and 8:00).

## Faults found and fixed on this branch (tests: `tests/test_recollected_listings.py`)
- Acts read from flyers stayed behind when a listing was collected again (500 listings).
- "LIVESTREAM" copies took six 54 Below concerts off the map; listings set aside still lent their name and time (**also on `main`**).
- TicketWeb's page titles ("Tickets for ... | TicketWeb - ...") made the show's own name look doubtful (BrownstoneJAZZ second sets, Lucinda's bluegrass jam).
- "Improv Spaces", a concert presenter, read as comedy.

## Open
- About 400 listings with named performers are held back only because their title is uncertain, on the live map as well (for example Shelley Hirsch Trio, The Stone, January 7). Worth its own look.
- `compare_map.py` counts a show as kept when its id survives, even if its time changed; the 9 such shows left were listed by hand: 6 have another
  start time, 2 gained one, 1 went from 7:00 AM to 7:00 PM. No late set was lost. The new times were not checked against the venues' pages.

Checks: 485 pipeline tests, app typecheck, unit tests and build pass. Playwright was not run again.

## Before going live (Waverly: "publish and fix")
Written in `data/curated/events.csv` (c004-c032) with the evidence. New action `show`: puts back an event a rule held, once it was checked; it needs a name, performers, date and venue.
- Taken off: Mutts Gone Nuts, The Color Purple (a film screening), the exhibition opening, the second WayV listing.
- Times: WayV 8:00 PM, Crazy and the Brains 7:00 PM, ICU 7:00 PM.
- Back on the map (9): Jessie's Girl (rescheduled to February 12), Regina Belle, Composed in New York, 100 Years of Tom Jobim, 21st Century Piano, House of Yes anniversary, Gruv Theory (TYLERFROMWHERE), Machine Thirst, Dune at ArtSpace.
- Left off: Futch and Safaera (dance parties with no acts named), SAUNA (lineup withdrawn), DC's NYFW (Resident Advisor says venue TBA, 3 Dollar Bill still lists it).
- Live shows gone in the end: 29, none a concert that is still on as listed.

## For a later decision: shows held only for an uncertain title
402 upcoming listings have named performers, date and venue, and miss only a title we trust: [held-uncertain-title.csv](../../quality/held-uncertain-title.csv), queue row `w-titles`. 307 come from Songkick alone.
About 40 name an act that is on the map that night anyway (maybe a second listing). They include real concerts (Shelley Hirsch Trio at The Stone, The Knights at Zankel Hall) and some that are not.
