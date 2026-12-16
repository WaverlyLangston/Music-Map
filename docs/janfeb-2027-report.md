# January–February 2027 run

Run on 2026-12-16 for shows from 2027-01-01 to 2027-02-28. "Earlier" is December, frozen in `data/archive/december-2026/`.

**On the map: 1,920 shows at 101 venues** (December: 1,728 at 158). The app also keeps the remaining December nights until
January 1, 3,648 shows in all. No checker agent has looked at these months yet: what is below was checked by script only.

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
- **Eventbrite organizers:** 1,400 rows used in this build. GitHub's 6-hour limit ends this job before all of about 700 organizers are read. The
  job saves as it goes, and the next run resumes there (queue jf-6).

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
- Links: 10,234 tested; 389 dead ones are not shown.
- Possible duplicates: no pair left on the map; 37 of 37 borderline pairs were decided correctly (Claude read them).
- Performers: 79 newly confirmed for these months. Claude read all 81 proposals (79 accepted, 2 unsure and left out) and all
  99 event links. 175 performers have a card on the map.
- One show left the map in the last rebuild because no source names its performers: Randy Coleman at Roulette, January 27.
- Same result in two runs: Jazz at Lincoln Center, The Pocket, Smoke, Village Vanguard, Wonderville.

## Still to check on the live sites (queue jf-2)
Collectors whose code changed: Jazz at Lincoln Center / Dizzy's, The Pocket, Smoke, Village Vanguard, Wonderville, Bowery Ballroom,
Mercury Lounge. Plus one or two events from each other platform with new title shapes.

## Tables
### Sources

| Source | Earlier window | This window | Furthest date |
|---|---|---|---|
| venue_site | 1676 | 1922 | 2027-02-28 |
| donyc | 2292 | 1873 | 2027-02-28 |
| songkick | 1287 | 1428 | 2027-02-28 |
| eventbrite_api | 944 | 1400 | 2027-02-28 |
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

### Shows on the map, 2027-01_2027-02: 1920 at 101 venues (earlier window: 1730 at 158)

| Venue | Earlier window | 2027-01 | 2027-02 | Furthest date |
|---|---|---|---|---|
| Smalls Jazz Club | 139 | 160 | 92 | 2027-02-27 |
| Birdland | 105 | 127 | 110 | 2027-02-28 |
| JazzCultural | 98 | 126 | 27 | 2027-02-25 |
| Mezzrow | 147 | 134 | 10 | 2027-02-27 |
| Blue Note | 75 | 59 | 48 | 2027-02-28 |
| Cafe Wha? | 41 | 49 | 42 | 2027-02-28 |
| Close Up | 40 | 58 | 6 | 2027-02-14 |
| Terra Blues | 50 | 57 | 0 | 2027-01-31 |
| The Pocket Jazz Club | 43 | 29 | 22 | 2027-02-23 |
| Smoke | 29 | 51 | 0 | 2027-01-31 |
| Mercury Lounge | 32 | 31 | 15 | 2027-02-26 |
| The Django | 57 | 40 | 0 | 2027-01-25 |
| Dizzy's Club | 24 | 21 | 19 | 2027-02-28 |
| Baby's All Right | 20 | 14 | 19 | 2027-02-27 |
| The Jazz Gallery | 21 | 17 | 13 | 2027-02-27 |
| Elsewhere | 16 | 15 | 14 | 2027-02-27 |
| Barbès | 29 | 19 | 9 | 2027-02-26 |
| Bowery Ballroom | 18 | 11 | 14 | 2027-02-27 |
| Village Vanguard | 28 | 21 | 0 | 2027-01-31 |
| Union Pool | 18 | 13 | 6 | 2027-02-22 |
| Berlin | 6 | 14 | 3 | 2027-02-24 |
| Saint Vitus | 15 | 11 | 5 | 2027-02-18 |
| The Iridium | 3 | 11 | 5 | 2027-02-27 |
| Irving Plaza | 7 | 4 | 11 | 2027-02-28 |
| Brooklyn Steel | 4 | 4 | 11 | 2027-02-27 |
| Five Spot Jazz | 26 | 10 | 4 | 2027-02-22 |
| (Le) Poisson Rouge | 12 | 4 | 9 | 2027-02-28 |
| Night Club 101 | 13 | 6 | 6 | 2027-02-18 |
| TV Eye | 9 | 6 | 6 | 2027-02-27 |
| Roulette | 9 | 2 | 9 | 2027-02-28 |
| The Sultan Room | 8 | 5 | 6 | 2027-02-25 |
| Brooklyn Bowl | 14 | 5 | 5 | 2027-02-28 |
| Peck Slip Social | 12 | 10 | 0 | 2027-01-30 |
| Public Records | 11 | 4 | 6 | 2027-02-24 |
| Brooklyn Paramount | 7 | 6 | 4 | 2027-02-25 |
| Gold Sounds | 14 | 9 | 0 | 2027-01-24 |
| Sleepwalk | 14 | 8 | 1 | 2027-02-07 |
| Alphaville | 11 | 4 | 5 | 2027-02-25 |
| Webster Hall | 9 | 2 | 7 | 2027-02-27 |
| Racket | 9 | 6 | 3 | 2027-02-27 |
| The Juilliard School | 7 | 6 | 3 | 2027-02-25 |
| Gramercy Theatre | 7 | 5 | 3 | 2027-02-23 |
| Sony Hall | 5 | 3 | 4 | 2027-02-18 |
| Drom | 3 | 4 | 3 | 2027-02-16 |
| Bowery Palace | 8 | 6 | 0 | 2027-01-31 |
| Knockdown Center | 8 | 1 | 5 | 2027-02-26 |
| The Bitter End | 5 | 4 | 2 | 2027-02-10 |
| Brooklyn Music Kitchen | 4 | 3 | 2 | 2027-02-10 |
| Carnegie Hall | 3 | 0 | 5 | 2027-02-28 |
| Metropolitan Museum of Art | 2 | 4 | 1 | 2027-02-20 |
| Pianos | 9 | 4 | 0 | 2027-01-15 |
| Beacon Theatre | 8 | 1 | 3 | 2027-02-20 |
| The Meadows | 4 | 3 | 1 | 2027-02-19 |
| Madison Square Garden | 4 | 2 | 2 | 2027-02-08 |
| Rough Trade NYC | 4 | 3 | 1 | 2027-02-26 |
| Somewhere Nowhere | 3 | 4 | 0 | 2027-01-27 |
| Terminal 5 | 1 | 2 | 2 | 2027-02-21 |
| Radio City Music Hall | 0 | 0 | 4 | 2027-02-20 |
| Purgatory | 10 | 2 | 1 | 2027-02-06 |
| Warsaw | 8 | 1 | 2 | 2027-02-20 |
| Marquee New York | 4 | 2 | 1 | 2027-02-26 |
| The Town Hall | 3 | 1 | 2 | 2027-02-27 |
| Groove | 1 | 2 | 1 | 2027-02-27 |
| City Winery | 0 | 2 | 1 | 2027-02-22 |
| Littlefield | 0 | 2 | 1 | 2027-02-06 |
| Superior Ingredients | 0 | 2 | 1 | 2027-02-28 |
| Kings Theatre | 0 | 0 | 3 | 2027-02-27 |
| National Sawdust | 4 | 1 | 1 | 2027-02-06 |
| David Geffen Hall | 2 | 1 | 1 | 2027-02-12 |
| Palladium Times Square | 1 | 1 | 1 | 2027-02-13 |
| The Broadway | 1 | 1 | 1 | 2027-02-05 |
| Trans-Pecos | 1 | 1 | 1 | 2027-02-06 |
| The Gutter | 0 | 1 | 1 | 2027-02-06 |
| The Brooklyn Monarch | 0 | 1 | 1 | 2027-02-27 |
| Wonderville | 0 | 2 | 0 | 2027-01-22 |
| One Flight Up | 29 | 1 | 0 | 2027-01-08 |
| Market Hotel | 3 | 1 | 0 | 2027-01-09 |
| SOB's | 3 | 1 | 0 | 2027-01-22 |
| Stone Circle Theatre | 3 | 0 | 1 | 2027-02-13 |
| Lucinda's | 3 | 0 | 1 | 2027-02-24 |
| Kaufman Music Center | 2 | 0 | 1 | 2027-02-18 |
| Pioneer Works | 2 | 0 | 1 | 2027-02-06 |
| 99 Scott | 2 | 0 | 1 | 2027-02-06 |
| The Stone | 2 | 0 | 1 | 2027-02-04 |
| IBeam Brooklyn | 1 | 1 | 0 | 2027-01-22 |
| Good Room | 1 | 0 | 1 | 2027-02-09 |
| The Delancey | 1 | 1 | 0 | 2027-01-02 |
| Peoples' Symphony Concerts | 1 | 1 | 0 | 2027-01-30 |
| Brooklyn Roots Collective | 0 | 0 | 1 | 2027-02-13 |
| Jolene Sound Room | 0 | 1 | 0 | 2027-01-16 |
| Eden | 0 | 0 | 1 | 2027-02-05 |
| Wildcard Bar | 0 | 0 | 1 | 2027-02-18 |
| Michiko Studios | 0 | 1 | 0 | 2027-01-17 |
| Xanadu | 0 | 0 | 1 | 2027-02-25 |
| The Milton Resnick and Pat Passlof Foundation | 0 | 1 | 0 | 2027-01-07 |
| Joe's Pub | 0 | 0 | 1 | 2027-02-24 |
| Holy Trinity Lutheran Church | 0 | 0 | 1 | 2027-02-24 |
| The Rockaway Hotel | 0 | 1 | 0 | 2027-01-23 |
| Williamsburg Music Center | 0 | 1 | 0 | 2027-01-22 |
| SILO Brooklyn | 0 | 1 | 0 | 2027-01-29 |
| Soapbox Gallery | 0 | 0 | 1 | 2027-02-14 |
| Cellar Dog | 37 | 0 | 0 | – |
| Zinc Bar | 28 | 0 | 0 | – |
| Bar Bayeux | 23 | 0 | 0 | – |
| Bar LunAtico | 18 | 0 | 0 | – |
| Mad Bar & Lounge | 13 | 0 | 0 | – |
| The Red Pavilion | 12 | 0 | 0 | – |
| Kato Sake Works | 12 | 0 | 0 | – |
| St. Mazie | 8 | 0 | 0 | – |
| Knickerbocker Bar & Grill | 7 | 0 | 0 | – |
| The Bell House | 6 | 0 | 0 | – |
| Barclays Center | 6 | 0 | 0 | – |
| Joyce Theater | 6 | 0 | 0 | – |
| Birds | 6 | 0 | 0 | – |
| Spiga Ristorante & Cocktail Bar | 5 | 0 | 0 | – |
| Sour Mouse | 5 | 0 | 0 | – |
| Red Rooster Harlem | 5 | 0 | 0 | – |
| ShapeShifter Lab | 5 | 0 | 0 | – |
| Music Hall of Williamsburg | 5 | 0 | 0 | – |
| Shrine | 5 | 0 | 0 | – |
| Winnie's Jazz Bar | 4 | 0 | 0 | – |
| C'mon Everybody | 4 | 0 | 0 | – |
| St. George Theatre | 4 | 0 | 0 | – |
| The Ear Inn | 4 | 0 | 0 | – |
| Ornithology Jazz Club | 4 | 0 | 0 | – |
| Plowshares Coffee Roasters | 4 | 0 | 0 | – |
| Row House | 4 | 0 | 0 | – |
| Albert's Bar | 3 | 0 | 0 | – |
| Lowlands Bar | 3 | 0 | 0 | – |
| Pangea | 3 | 0 | 0 | – |
| First Unitarian Congregational Society | 3 | 0 | 0 | – |
| Hammerstein Ballroom | 3 | 0 | 0 | – |
| Alamo Drafthouse Cinema Lower Manhattan | 3 | 0 | 0 | – |
| Cork Wine Bar | 3 | 0 | 0 | – |
| Andrew Freedman Home | 3 | 0 | 0 | – |
| OPERA America | 2 | 0 | 0 | – |
| Arthur's Tavern | 2 | 0 | 0 | – |
| Sisters | 2 | 0 | 0 | – |
| Threes Brewing | 2 | 0 | 0 | – |
| 54 Below | 2 | 0 | 0 | – |
| Arlene's Grocery | 2 | 0 | 0 | – |
| The DiMenna Center for Classical Music | 1 | 0 | 0 | – |
| Bar Freda | 1 | 0 | 0 | – |
| Central Presbyterian Church | 1 | 0 | 0 | – |
| St. Ann & the Holy Trinity Church | 1 | 0 | 0 | – |
| Symphony Space | 1 | 0 | 0 | – |
| High School of Fashion Industries | 1 | 0 | 0 | – |
| Bar Milagro | 1 | 0 | 0 | – |
| Chelsea Table & Stage | 1 | 0 | 0 | – |
| Pisticci | 1 | 0 | 0 | – |
| United Palace | 1 | 0 | 0 | – |
| Rubulad | 1 | 0 | 0 | – |
| Soho Live | 1 | 0 | 0 | – |
| Starr Bar | 1 | 0 | 0 | – |
| Baryshnikov Arts Center | 1 | 0 | 0 | – |
| Barrow's Intense Ginger | 1 | 0 | 0 | – |
| Museum at Eldridge Street | 1 | 0 | 0 | – |
| The Robert Blackburn Printmaking Workshop (RBPMW) | 1 | 0 | 0 | – |
| Main Drag Music | 1 | 0 | 0 | – |
| The New York Public Library for the Performing Arts | 1 | 0 | 0 | – |
| 92nd St Y | 1 | 0 | 0 | – |
| The New School | 1 | 0 | 0 | – |
| Rocking the Boat | 1 | 0 | 0 | – |
| Boyfriend Coop | 1 | 0 | 0 | – |
| The Billie Holiday Theatre | 1 | 0 | 0 | – |
| Skinny Dennis | 1 | 0 | 0 | – |
| The Church of St Luke & St Matthew | 1 | 0 | 0 | – |
| Scholes Street Studio | 1 | 0 | 0 | – |
| Middle Collegiate Church | 1 | 0 | 0 | – |
| Club Cumming | 1 | 0 | 0 | – |
| Outer Heaven | 1 | 0 | 0 | – |
| Crown Hill Theatre | 1 | 0 | 0 | – |
| Desert 5 Spot | 1 | 0 | 0 | – |
| All Saints Episcopal Church | 1 | 0 | 0 | – |
| Freddy's Bar | 1 | 0 | 0 | – |
| Christ and St. Stephen's Church | 1 | 0 | 0 | – |
| 3 Dollar Bill | 1 | 0 | 0 | – |
| Ace Hotel | 1 | 0 | 0 | – |
| Zürcher Gallery | 1 | 0 | 0 | – |


