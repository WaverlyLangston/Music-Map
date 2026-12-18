# January–February 2027 run

Run on 2026-12-16 for shows from 2027-01-01 to 2027-02-28. "Earlier" is December, frozen in `data/archive/december-2026/`.

**On the map: 2,175 shows at 108 venues** (December: 1,728 at 158). The app also keeps the remaining December nights until
January 1, 3,903 shows in all. Seven collectors were checked against the live sites (below); the rest by script only.

## Why January is fuller than February
Many venues publish four to six weeks ahead, so the run on December 16 reaches mid or late January for them. A re-run in early
January is queue item jf-3.

- **No 2027 show listed yet:** Bar Bayeux, Cellar Dog, Starr Bar, Lowlands, Kato Sake Works, St. Mazie, Bar Milagro, The DL.
  One Flight Up and B Scene list one each.
- **January only:** Smoke, Village Vanguard, Terra Blues, The Django (to January 25).
- **Sources with nothing:** NYC Jazz Record (989 rows in December; its January issue is not out), JamBase, Humanitix pages,
  NYC Parks, Partiful, Salsa Vida. The Django and Barbès get most performer names from NYC Jazz Record, so they are thinner.
- **Sources that stop early:** Club Free Time (January 31), NYC Noise (February 19), TicketWeb (answers 403 after 38 pages),
  amNY and Brooklyn Paper (both read only the first days of any month; queue jf-5).
- **Eventbrite organizers:** the full list was read (2,821 rows); this build uses all of it. Most of the gain is at Groove and Chelsea Table & Stage.

## What broke under the new dates, and the fix
| What broke | Fix |
|---|---|
| Dizzy's / Jazz at Lincoln Center and The Pocket read only the month on screen | They now ask the site's calendar for every month in the window |
| Smoke, Village Vanguard: the leader was lost in new title shapes. Wonderville: the slash in a date split a bill | Leader read from the title's structure; a date's slash is not a separator |
| Bowery Ballroom lineups | Collector fixed and run again |
| AllEvents spent its pages on December | It pages past dates before the window |
| TicketWeb list showed acts from other shows | The page's acts must agree with the list's bill |
| The pair classifier and the confirmed performers forgot December when the dates changed | Both now carry earlier windows forward (`data/performers/confirmed/<window>/`) |
| Accepted venues lost their "music venue" evidence in a window with few listings | Venue history is carried over; rule VS11 |
| New billing text read as acts ("Plus Special Guests", "The Music of Charles Mingus", "Cloverdale Records: Low Gap") | Rules with tests in `tests/test_janfeb_rules.py` |
| Two collector runs could overlap and overwrite each other | `run_venuesites.sh` refuses to start a second one |

## Checks by script
- December's 1,728 shows in the app are unchanged, and the December build reproduces from its archive.
- Links: 10,234 tested; 389 dead ones are not shown. 19 ticket links added in the last rebuild have not been tested.
- Possible duplicates: no pair left on the map; 37 of 37 borderline pairs were decided correctly (Claude read them).
- Performers: 79 newly confirmed for these months. Claude read all 81 proposals (79 accepted, 2 unsure and left out) and all
  99 event links. 174 performers have a card on the map.
- Left the map in rebuilds: Randy Coleman at Roulette, January 27 (no source names its performers); Danz CM at Mercury Lounge, January 29 (cancelled);
  Nicole Zuraitis at JazzCultural, January 16 (sources disagree on the lineup); Luke Waldron at Williamsburg Music Center, January 22 (venue name).
- Same result in two runs: Jazz at Lincoln Center, The Pocket, Smoke, Village Vanguard, Wonderville.

## Checks on the live sites
Two checker agents, neither of which built the collectors. The first checked seven collectors; the second re-checked the fixes.

| Collector | Result |
|---|---|
| Smoke | Pass, first check |
| The Pocket, Village Vanguard, Wonderville, Bowery Ballroom (recall 13/13), Jazz at Lincoln Center / Dizzy's | Failed first, fixed, pass on re-check |
| Mercury Lounge (recall 16/16) | Two defects on re-check (a cancelled show, a lineup cut short); both fixed and confirmed in the collected data, not yet seen by a checker |

All seven give the same result in two runs. Known gaps: Domo Branch's leader (Dizzy's, February 3), Wonderville's "Growl ARCADE" (January 2),
no ticket links yet for Village Vanguard in February.

## Still to check (queue jf-2)
Mercury Lounge's two fixed shows, and one or two events from each other platform with new title shapes.

## Evening rebuild: 79 more shows
| Change | Shows |
|---|---|
| Dizzy's shows DoNYC files under "Jazz at Lincoln Center" (same address); the venue's own site now decides (VS3) | 50 |
| A weak wording no longer hides a listed act (ES9) | 19 |
| No separate event name: the performers are the name (ES10) | 8 |
| Act in the title found in our performer records (ES12) | 2 |
| Genre-only title (ES11): "Surf Rock Show!" and "Latin Wednesdays" qualify but list no price | 0 |

Still held for a missing name: 114, of which 111 list no price and 92 come from one source. Titles for manual review: 127 (197 shows), in
`data/eventdisplay/review/title_review.csv` and Waverly's [sheet](https://claude.ai/artifact/Vp8UVpF6aPRR2Mf89NGa6t).

## Rebuild of 2026-12-18: 48 more shows
Waverly's first notes on the title sheet and her price decision (details: `docs/venuesites/decisions-log.md`). No show lost, December unchanged.
A missing price no longer holds an event back; Blue Note, Wonderville, Freddy's Bar and Barbès read acts from their descriptions; a second set
follows the first (ES14); two musicians with the same instrument on one bill are no longer merged into one person.
Titles still to review: 112 (179 shows).

## Tables
### Sources

| Source | Earlier window | This window | Furthest date |
|---|---|---|---|
| venue_site | 1676 | 1922 | 2027-02-28 |
| donyc | 2292 | 1873 | 2027-02-28 |
| songkick | 1287 | 1428 | 2027-02-28 |
| eventbrite_api | 944 | 2821 | 2027-02-28 |
| allevents | 1427 | 933 | 2027-02-28 |
| ohmyrockness | 535 | 560 | 2027-02-28 |
| dice | 820 | 503 | 2027-02-28 |
| eventbrite | 634 | 448 | 2027-02-28 |
| resident_advisor | 509 | 276 | 2027-02-28 |
| clubfreetime | 206 | 71 | 2027-01-31 |
| nycnoise | 233 | 70 | 2027-02-19 |
| ticketweb_events | 107 | 38 | 2027-02-22 |
| amny_events | 13 | 13 | 2027-01-01 |
| brooklynpaper_events | 16 | 9 | 2027-01-02 |
| classicalvoice | 3 | 5 | 2027-02-19 |
| nyc_permitted_events | 13 | 4 | 2027-01-14 |
| humanitix_events | 9 | 1 | 2027-01-21 |
| jambase | 36 | 0 | – |
| humanitix | 2 | 0 | – |
| nycjazzrecord | 989 | 0 | – |
| nycgovparks_events | 5 | 0 | – |
| partiful | 7 | 0 | – |
| salsavida | 19 | 0 | – |

### Venue sites

| Venue | Earlier rows | This window | Furthest date | Flags |
|---|---|---|---|---|
| 3 Dollar Bill | 20 | 11 | 2027-02-27 | thin 4.5->1.3 a week |
| Alphaville | 13 | 4 | 2027-01-09 | new title shapes 1/4: with |
| B Scene | 9 | 1 | 2027-01-22 | thin 2.7->0.3 a week |
| Bar Bayeux | 44 | 0 | – | no events |
| Bar Milagro | 5 | 0 | – | no events |
| Barbès | 60 | 104 | 2027-02-28 | – |
| Berlin | 22 | 19 | 2027-02-24 | thin 5.0->2.4 a week |
| Birdland (Jazz Club + Theater) | 113 | 251 | 2027-02-28 | – |
| Blue Note | 80 | 120 | 2027-02-28 | new title shapes 8/28: colon, with+colon+amp, with+colon |
| Bowery Ballroom | 12 | 30 | 2027-02-27 | new title shapes 7/26: dash, colon+presents, amp; changed between runs: price_raw 2, price_min 2, performers 2 |
| Cafe Wha? | 38 | 91 | 2027-02-28 | – |
| Cassette | 8 | 2 | 2027-01-14 | – |
| Cellar Dog | 35 | 0 | – | no events |
| Close Up | 50 | 65 | 2027-02-14 | – |
| Five Spot Jazz | 17 | 14 | 2027-02-22 | thin 4.2->1.8 a week |
| Freddy's Bar | 19 | 33 | 2027-02-28 | new title shapes 8/32: amp, presents, dash+amp |
| Friends and Lovers | 16 | 3 | 2027-01-07 | – |
| Gold Sounds | 9 | 9 | 2027-01-24 | new title shapes 3/9: comma |
| IBeam Brooklyn | 7 | 5 | 2027-02-12 | thin 2.6->0.8 a week; new title shapes 2/5: amp+paren, with+colon |
| Jazz at Lincoln Center (+ Dizzy's Club) | 54 | 106 | 2027-02-28 | new title shapes 10/40: colon+amp, colon+presents, with+colon+comma; changed between runs: price_raw 1, price_min 1 |
| Kato Sake Works | 12 | 0 | – | no events |
| Lowlands Bar | 7 | 0 | – | no events |
| Mercury Lounge | 20 | 46 | 2027-02-26 | changed between runs: price_raw 1, price_min 1, performers 1 |
| One Flight Up | 50 | 1 | 2027-01-08 | thin 11.7->0.9 a week |
| Peck Slip Social | 13 | 12 | 2027-01-30 | – |
| Pianos | 9 | 6 | 2027-01-15 | new title shapes 2/6: dash, quote |
| Public Records | 16 | 17 | 2027-01-22 | new title shapes 8/17: colon+comma, colon+comma+paren, with+colon |
| Rough Trade NYC | 2 | 4 | 2027-02-26 | – |
| Saint Vitus | 9 | 17 | 2027-02-18 | – |
| Sleepwalk | 20 | 15 | 2027-02-27 | thin 4.7->1.8 a week |
| SmallsLIVE (Smalls, Mezzrow, Jazzcultural) | 167 | 253 | 2027-02-27 | – |
| SmallsLIVE (Smalls, Mezzrow, Jazzcultural) | 129 | 153 | 2027-02-25 | doors 63%->29% |
| SmallsLIVE (Smalls, Mezzrow, Jazzcultural) | 153 | 160 | 2027-02-27 | – |
| Smoke | 49 | 56 | 2027-01-31 | new title shapes 3/5: with+dash, with, plain; changed between runs: performers 12 |
| St. Mazie | 38 | 0 | – | no events |
| Starr Bar | 16 | 0 | – | no events |
| Stone Circle Theatre | 6 | 8 | 2027-02-20 | new title shapes 5/8: amp, quote, with |
| Superior Ingredients | 5 | 5 | 2027-02-28 | – |
| Terra Blues | 62 | 61 | 2027-01-31 | – |
| The DL | 8 | 0 | – | no events |
| The Delancey | 6 | 9 | 2027-01-30 | – |
| The Django | 77 | 74 | 2027-01-25 | – |
| The Jazz Gallery | 30 | 40 | 2027-02-27 | ticket 100%->78% |
| The Pocket Jazz Club | 65 | 53 | 2027-02-23 | thin 14.7->6.9 a week |
| The Sultan Room | 6 | 16 | 2027-02-25 | new title shapes 11/16: comma, colon+paren+presents, colon |
| Union Pool | 11 | 20 | 2027-02-22 | – |
| Village Vanguard | 16 | 21 | 2027-01-31 | new title shapes 1/4: amp; changed between runs: performers 6 |
| Wonderville | 18 | 16 | 2027-02-25 | thin 4.3->2.0 a week; new title shapes 5/16: colon+comma+amp, presents, time+date+dash |

### Shows on the map, 2027-01_2027-02: 2175 at 108 venues (earlier window: 1730 at 158)

| Venue | Earlier window | 2027-01 | 2027-02 | Furthest date |
|---|---|---|---|---|
| Smalls Jazz Club | 139 | 161 | 92 | 2027-02-27 |
| Birdland | 105 | 129 | 111 | 2027-02-28 |
| JazzCultural | 98 | 126 | 27 | 2027-02-25 |
| Mezzrow | 147 | 134 | 10 | 2027-02-27 |
| Blue Note | 75 | 68 | 49 | 2027-02-28 |
| Village Vanguard | 28 | 48 | 48 | 2027-02-28 |
| Dizzy's Club | 24 | 51 | 43 | 2027-02-28 |
| Cafe Wha? | 41 | 49 | 42 | 2027-02-28 |
| Close Up | 40 | 59 | 6 | 2027-02-14 |
| Terra Blues | 50 | 61 | 0 | 2027-01-31 |
| Smoke | 29 | 56 | 0 | 2027-01-31 |
| The Pocket Jazz Club | 43 | 31 | 22 | 2027-02-23 |
| Mercury Lounge | 32 | 32 | 17 | 2027-02-26 |
| Groove | 1 | 30 | 15 | 2027-02-27 |
| The Django | 57 | 42 | 0 | 2027-01-25 |
| Barbès | 29 | 26 | 15 | 2027-02-26 |
| Baby's All Right | 20 | 14 | 20 | 2027-02-27 |
| The Jazz Gallery | 21 | 19 | 13 | 2027-02-27 |
| Elsewhere | 16 | 16 | 14 | 2027-02-27 |
| Bowery Ballroom | 18 | 11 | 15 | 2027-02-27 |
| Union Pool | 18 | 14 | 6 | 2027-02-22 |
| Berlin | 6 | 14 | 3 | 2027-02-24 |
| The Iridium | 3 | 12 | 5 | 2027-02-27 |
| Saint Vitus | 15 | 11 | 5 | 2027-02-18 |
| Irving Plaza | 7 | 4 | 11 | 2027-02-28 |
| Brooklyn Steel | 4 | 4 | 11 | 2027-02-27 |
| Five Spot Jazz | 26 | 10 | 4 | 2027-02-22 |
| Roulette | 9 | 5 | 9 | 2027-02-28 |
| (Le) Poisson Rouge | 12 | 4 | 9 | 2027-02-28 |
| Brooklyn Bowl | 14 | 6 | 6 | 2027-02-28 |
| Night Club 101 | 13 | 6 | 6 | 2027-02-18 |
| Public Records | 11 | 5 | 7 | 2027-02-24 |
| TV Eye | 9 | 6 | 6 | 2027-02-27 |
| Alphaville | 11 | 5 | 6 | 2027-02-25 |
| The Sultan Room | 8 | 5 | 6 | 2027-02-25 |
| Peck Slip Social | 12 | 10 | 0 | 2027-01-30 |
| Racket | 9 | 6 | 4 | 2027-02-27 |
| Brooklyn Paramount | 7 | 6 | 4 | 2027-02-25 |
| Sleepwalk | 14 | 8 | 1 | 2027-02-07 |
| Gold Sounds | 14 | 9 | 0 | 2027-01-24 |
| Webster Hall | 9 | 2 | 7 | 2027-02-27 |
| Gramercy Theatre | 7 | 5 | 4 | 2027-02-23 |
| The Juilliard School | 7 | 6 | 3 | 2027-02-25 |
| Sony Hall | 5 | 5 | 4 | 2027-02-18 |
| Bowery Palace | 8 | 7 | 0 | 2027-01-31 |
| Drom | 3 | 4 | 3 | 2027-02-16 |
| Knockdown Center | 8 | 1 | 5 | 2027-02-26 |
| The Bitter End | 5 | 4 | 2 | 2027-02-10 |
| Carnegie Hall | 3 | 1 | 5 | 2027-02-28 |
| Metropolitan Museum of Art | 2 | 4 | 2 | 2027-02-20 |
| Radio City Music Hall | 0 | 0 | 6 | 2027-02-27 |
| Brooklyn Music Kitchen | 4 | 3 | 2 | 2027-02-10 |
| Pianos | 9 | 4 | 0 | 2027-01-15 |
| Beacon Theatre | 8 | 1 | 3 | 2027-02-20 |
| Rough Trade NYC | 4 | 3 | 1 | 2027-02-26 |
| The Meadows | 4 | 3 | 1 | 2027-02-19 |
| Madison Square Garden | 4 | 2 | 2 | 2027-02-08 |
| Somewhere Nowhere | 3 | 4 | 0 | 2027-01-27 |
| Terminal 5 | 1 | 2 | 2 | 2027-02-21 |
| Chelsea Table & Stage | 1 | 4 | 0 | 2027-01-23 |
| Littlefield | 0 | 3 | 1 | 2027-02-06 |
| Wonderville | 0 | 3 | 1 | 2027-02-01 |
| Purgatory | 10 | 2 | 1 | 2027-02-06 |
| Warsaw | 8 | 1 | 2 | 2027-02-20 |
| Marquee New York | 4 | 2 | 1 | 2027-02-26 |
| The Town Hall | 3 | 1 | 2 | 2027-02-27 |
| The Broadway | 1 | 2 | 1 | 2027-02-05 |
| Superior Ingredients | 0 | 2 | 1 | 2027-02-28 |
| Kings Theatre | 0 | 0 | 3 | 2027-02-27 |
| City Winery | 0 | 2 | 1 | 2027-02-22 |
| National Sawdust | 4 | 1 | 1 | 2027-02-06 |
| Market Hotel | 3 | 1 | 1 | 2027-02-12 |
| David Geffen Hall | 2 | 1 | 1 | 2027-02-12 |
| Trans-Pecos | 1 | 1 | 1 | 2027-02-06 |
| Palladium Times Square | 1 | 1 | 1 | 2027-02-13 |
| The Brooklyn Monarch | 0 | 1 | 1 | 2027-02-27 |
| The Gutter | 0 | 1 | 1 | 2027-02-06 |
| One Flight Up | 29 | 1 | 0 | 2027-01-08 |
| SOB's | 3 | 1 | 0 | 2027-01-22 |
| Stone Circle Theatre | 3 | 0 | 1 | 2027-02-13 |
| Lucinda's | 3 | 0 | 1 | 2027-02-24 |
| Kaufman Music Center | 2 | 0 | 1 | 2027-02-18 |
| Pioneer Works | 2 | 0 | 1 | 2027-02-06 |
| The Stone | 2 | 0 | 1 | 2027-02-04 |
| 99 Scott | 2 | 0 | 1 | 2027-02-06 |
| The Delancey | 1 | 1 | 0 | 2027-01-02 |
| IBeam Brooklyn | 1 | 1 | 0 | 2027-01-22 |
| Peoples' Symphony Concerts | 1 | 1 | 0 | 2027-01-30 |
| St. Ann & the Holy Trinity Church | 1 | 0 | 1 | 2027-02-24 |
| Freddy's Bar | 1 | 1 | 0 | 2027-01-09 |
| Good Room | 1 | 0 | 1 | 2027-02-09 |
| Holy Trinity Lutheran Church | 0 | 0 | 1 | 2027-02-24 |
| Eden | 0 | 0 | 1 | 2027-02-05 |
| The Milton Resnick and Pat Passlof Foundation | 0 | 1 | 0 | 2027-01-07 |
| Brooklyn Roots Collective | 0 | 0 | 1 | 2027-02-13 |
| B Scene | 0 | 1 | 0 | 2027-01-22 |
| Joe's Pub | 0 | 0 | 1 | 2027-02-24 |
| Jolene Sound Room | 0 | 1 | 0 | 2027-01-16 |
| Nublu | 0 | 1 | 0 | 2027-01-27 |
| Ivory on Park | 0 | 1 | 0 | 2027-01-16 |
| Soapbox Gallery | 0 | 0 | 1 | 2027-02-14 |
| Xanadu | 0 | 0 | 1 | 2027-02-25 |
| Michiko Studios | 0 | 1 | 0 | 2027-01-17 |
| BRIC | 0 | 1 | 0 | 2027-01-23 |
| National Arts Club | 0 | 1 | 0 | 2027-01-19 |
| The Rockaway Hotel | 0 | 1 | 0 | 2027-01-23 |
| Wildcard Bar | 0 | 0 | 1 | 2027-02-18 |
| SILO Brooklyn | 0 | 1 | 0 | 2027-01-29 |
| Cellar Dog | 37 | 0 | 0 | – |
| Zinc Bar | 28 | 0 | 0 | – |
| Bar Bayeux | 23 | 0 | 0 | – |
| Bar LunAtico | 18 | 0 | 0 | – |
| Mad Bar & Lounge | 13 | 0 | 0 | – |
| The Red Pavilion | 12 | 0 | 0 | – |
| Kato Sake Works | 12 | 0 | 0 | – |
| St. Mazie | 8 | 0 | 0 | – |
| Knickerbocker Bar & Grill | 7 | 0 | 0 | – |
| Birds | 6 | 0 | 0 | – |
| The Bell House | 6 | 0 | 0 | – |
| Barclays Center | 6 | 0 | 0 | – |
| Joyce Theater | 6 | 0 | 0 | – |
| Music Hall of Williamsburg | 5 | 0 | 0 | – |
| Sour Mouse | 5 | 0 | 0 | – |
| ShapeShifter Lab | 5 | 0 | 0 | – |
| Red Rooster Harlem | 5 | 0 | 0 | – |
| Spiga Ristorante & Cocktail Bar | 5 | 0 | 0 | – |
| Shrine | 5 | 0 | 0 | – |
| C'mon Everybody | 4 | 0 | 0 | – |
| The Ear Inn | 4 | 0 | 0 | – |
| Ornithology Jazz Club | 4 | 0 | 0 | – |
| Row House | 4 | 0 | 0 | – |
| Plowshares Coffee Roasters | 4 | 0 | 0 | – |
| Winnie's Jazz Bar | 4 | 0 | 0 | – |
| St. George Theatre | 4 | 0 | 0 | – |
| Albert's Bar | 3 | 0 | 0 | – |
| Cork Wine Bar | 3 | 0 | 0 | – |
| Alamo Drafthouse Cinema Lower Manhattan | 3 | 0 | 0 | – |
| Lowlands Bar | 3 | 0 | 0 | – |
| First Unitarian Congregational Society | 3 | 0 | 0 | – |
| Andrew Freedman Home | 3 | 0 | 0 | – |
| Pangea | 3 | 0 | 0 | – |
| Hammerstein Ballroom | 3 | 0 | 0 | – |
| Threes Brewing | 2 | 0 | 0 | – |
| Arlene's Grocery | 2 | 0 | 0 | – |
| 54 Below | 2 | 0 | 0 | – |
| OPERA America | 2 | 0 | 0 | – |
| Sisters | 2 | 0 | 0 | – |
| Arthur's Tavern | 2 | 0 | 0 | – |
| 92nd St Y | 1 | 0 | 0 | – |
| All Saints Episcopal Church | 1 | 0 | 0 | – |
| Outer Heaven | 1 | 0 | 0 | – |
| Central Presbyterian Church | 1 | 0 | 0 | – |
| Middle Collegiate Church | 1 | 0 | 0 | – |
| Symphony Space | 1 | 0 | 0 | – |
| Rubulad | 1 | 0 | 0 | – |
| High School of Fashion Industries | 1 | 0 | 0 | – |
| Boyfriend Coop | 1 | 0 | 0 | – |
| Ace Hotel | 1 | 0 | 0 | – |
| The Robert Blackburn Printmaking Workshop (RBPMW) | 1 | 0 | 0 | – |
| Skinny Dennis | 1 | 0 | 0 | – |
| United Palace | 1 | 0 | 0 | – |
| 3 Dollar Bill | 1 | 0 | 0 | – |
| Club Cumming | 1 | 0 | 0 | – |
| The Billie Holiday Theatre | 1 | 0 | 0 | – |
| Bar Milagro | 1 | 0 | 0 | – |
| Main Drag Music | 1 | 0 | 0 | – |
| Scholes Street Studio | 1 | 0 | 0 | – |
| The New School | 1 | 0 | 0 | – |
| Baryshnikov Arts Center | 1 | 0 | 0 | – |
| Bar Freda | 1 | 0 | 0 | – |
| Barrow's Intense Ginger | 1 | 0 | 0 | – |
| Museum at Eldridge Street | 1 | 0 | 0 | – |
| Rocking the Boat | 1 | 0 | 0 | – |
| Crown Hill Theatre | 1 | 0 | 0 | – |
| Starr Bar | 1 | 0 | 0 | – |
| Zürcher Gallery | 1 | 0 | 0 | – |
| Christ and St. Stephen's Church | 1 | 0 | 0 | – |
| Desert 5 Spot | 1 | 0 | 0 | – |
| Soho Live | 1 | 0 | 0 | – |
| The Church of St Luke & St Matthew | 1 | 0 | 0 | – |
| The New York Public Library for the Performing Arts | 1 | 0 | 0 | – |
| Pisticci | 1 | 0 | 0 | – |
| The DiMenna Center for Classical Music | 1 | 0 | 0 | – |
| Williamsburg Music Center | 0 | 0 | 0 | – |
