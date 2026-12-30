# refresh-2026-12-28: collector health

Counts are January–February listings read (the live map's reads had no December in this window).

## Sources

| source | state | archive | new | status | note |
|---|---|---|---|---|---|
| eventbrite_api | limited | 2821 | 5529 | partial | all but the last few of about 950 organizers read before the job's time limit |
| jambase | limited | 0 | 0 | done | only the first page of each list is served (?page=2 -> 404): NYC-area + NY-state lists, 40 shows each |
| opendate | no shows listed | 0 | 0 | done |  |
| posh | no shows listed | 0 | 0 | done |  |
| venuepilot | no shows listed | 0 | 0 | done |  |
| allevents | working | 933 | 1412 | done |  |
| amny_events | working | 13 | 33 | done |  |
| brooklynpaper_events | working | 9 | 99 | done |  |
| classicalvoice | working | 5 | 5 | done |  |
| clubfreetime | working | 71 | 91 | done |  |
| dice | working | 503 | 544 | done |  |
| donyc | working | 1873 | 2263 | done |  |
| eventbrite | working | 448 | 1996 | done | 378 new organizers queued for the next run |
| humanitix_events | working | 1 | 5 | done |  |
| nyc_permitted_events | working | 4 | 6 | done |  |
| nycgovparks_events | working | 0 | 2 | done |  |
| nycjazzrecord | working | 0 | 1170 | done |  |
| nycnoise | working | 70 | 142 | done |  |
| ohmyrockness | working | 560 | 626 | done |  |
| partiful | working | 0 | 1 | done |  |
| resident_advisor | working | 276 | 426 | done |  |
| salsavida | working | 0 | 2 | done |  |
| songkick | working | 1428 | 1752 | done |  |
| ticketweb_events | working | 38 | 1263 | done |  |

## Sites not collected

Every listing site was asked again once on 2026-12-28 (run 52375561776). Still refused: AXS, Bachtrack, Bandsintown, See Tickets' main site, Tixr, OvationTix, Shotgun, Jazz Near You, Music of Our Desire, two Substack newsletters, Eventbrite's search page (organizer pages work) and Resident Advisor's web pages (its public endpoint works). BrooklynVegan's show list did not answer.

**Newly open:** TicketWeb's search and venue pages answered normally with show data (on December 3 they returned an error). There is no reader for them yet; single TicketWeb event pages are still refused after a while.

## TicketWeb reader: quality check, 2026-12-29 — FAILED, not used
**It misses most shows at the busy venues.** Nothing was fixed or rebuilt. TicketWeb is not on the live map.

| Check | Result |
|---|---|
| Runs | Pass 1 (52457370879) and pass 2 (52465728110) both finished, one after the other, inside 09:00-13:00 UTC |
| Shows kept | 424, then 417. Before: 38 in the archive, 47 in this refresh (the stored file also holds 56 rows from the first refresh read, 25 of them repeats) |
| Venue pages | 2,004 of 2,004 read in each pass; 38 list shows |
| **Recall** | Our other sources link to 1,170 separate TicketWeb shows for Dec 29 - Feb 28. The reader has **308 (26%)**; the bar is 98% |
| Cut off | 14 venue pages stop at 20 shows. Birdland ends Jan 5, Birdland Theater Jan 7, Mezzrow Jan 2, BrownstoneJAZZ Jan 22 |
| Stability | Same on every venue-page show. 7 event-page shows are only in pass 1 (6 at Smalls, one already past): event pages answered 403 after 113 and 106 pages |
| Same show id in other sources (308) | Date agrees on 307 (Lez Zeppelin, Gramercy: Jan 16 here, Jan 27 there). Time agrees on 276 of the 293 that have one; the rest are partly doors against show time |
| Price | 98 of 417 have one: venue pages carry none, only event pages do |
| Wrong city, repeats | None in the wrong city. 3 pairs share a venue and start time; 2 look like two ticket types for one night |
| Not music | 32 rows are from Brooklyn Improv (comedy); the music filter would have to hold them |

**Independent agent** (random 25, Brooklyn Improv left out of the draw; [rows](ticketweb-check.json)): 15 right, 2 partly right, 0 wrong, 8 unknown.
Right / checked: date 18/18, time 16/17, performer 18/18, address 19/19, price 2/4.
- John Dorney, Bowery Palace, January 2: we have 19:30 and no price; the venue says doors 7, show 8, $12.44.
- Marilyn Maye, Birdland Theater, January 3: price blank; the venue shows $45.76-$66.36.
- Confirmed missed: Bill Charlap Quartet and the Birdland Big Band (Birdland, January 6-8), David Kikoski Trio (Mezzrow, January 27).
- Seven pages needed a web permission nobody was there to answer, among them brownstonejazz.org and nightclub101.com.

**Likely cause:** the reader follows only a "next page" link, and these pages have none it can see. TicketWeb does serve later pages at `?page=2`
(answered normally for Night Club 101 in run 52455231777). **Fix, approved by Waverly and made after this check (2026-12-29):** the reader asks for `?page=2`, `3`, ... until a page adds nothing new
or is past the window, and reports any page it could not read. Not yet run on the live site: two passes and this check again.

**What it would add as it stands:** about 150 of its 414 upcoming rows were not matched to a show on the map (a rough count by name). Most are comedy, BrownstoneJAZZ (20),
Lucinda's (17), Berlin (13), Hill Country (10), Wild Horses (9) and Birdland Theater nights our music filter holds.

## TicketWeb reader: second check, 2026-12-30 — PASSED
The reader now asks for each venue's later pages. **Nothing from this is live:** the rebuilt map is only on this branch.

| Check | Result |
|---|---|
| Runs | Pass 1 (52695257726), pass 2 (52695292675), one after the other, inside 09:00-13:00 UTC. No refusals, no unread pages; 71 later pages read in each |
| Shows kept | **1,369 in each pass** (yesterday 424 and 417) |
| Recall | **1,145 of 1,148** TicketWeb shows our other sources link to (99.7%; bar 98%). Not found: Nappy Roots, Blue Note, January 13 and 14 (no longer on the venue's own list); Been Catcher, Night Club 101, December 31 (venue page could not be opened) |
| Stability | The same shows in both passes, with the same title, time, price, venue and address |
| Independent agent | Random 25 (Brooklyn Improv left out of the draw): **16 right, 0 wrong, 9 unknown**; date, time, performer 16/16, address 19/19. Twelve more picked because their time or date looked doubtful: 8 right, 0 wrong, 4 unknown. All 20 shows it read on venue calendars are in our data. [Rows](ticketweb-check-2.json) |
| Other sources | Date agrees on 1,144 of 1,145 (Lez Zeppelin, Gramercy, still open). Time agrees on 991 of 1,032; most others print doors or a rounded time |
| Not covered | No agent-checked show at BrownstoneJAZZ, Berlin, Lucinda's, Night Club 101, Iridium or Wild Horses: those pages could not be opened or were not tried. Prices: venue pages carry none |

### What it does to the map (rebuilt on this branch)
| | Before (live) | With TicketWeb |
|---|---|---|
| Shows, December 27 - February 28 | 4,511 | 4,507 |
| Venues | 242 | 241 |
| Shows with 2+ agreeing sources | 2,416 | 2,795 |
| Shows with a price | 2,418 | 2,402 |

Matched by venue, date, time and name, 35 shows go and 34 come. **Why the 35 go:**
- 16 "Vinyl After Hours" at Mezzrow: the music filter now scores them as not music. They are record nights, so probably right.
- 5 at Berlin (January 3, 17, 26, 27, 31): **wrongly lost.** TicketWeb writes the address as "The Lower-Level of 2A Bar 25 Avenue A" and linking reads that as another venue.
- Several at Birdland: **wrongly lost.** The music filter takes TicketWeb's wording for theatre or comedy (Kurt Elling January 15 and 16 at 8:30, Max Pollak February 1, Marilyn Maye).
- Marilyn Maye, January 1 and 2, late set: the map would show Songkick's 9:00 instead of the right 9:30.
- Ryo Kamibayashi, Birdland, January 25: TicketWeb marks it cancelled, so this one is a correction.
- Motion Ward, Night Club 101, January 13, is held for a missing performer. The other few were not traced one by one.

New: Lucinda's 15 (open mics and a bluegrass jam), Smoke 5, Night Club 101 4, others 10. **BrownstoneJAZZ (36 shows ready) is not on the map** because our venue list does not have it.
Link check: the 797 unopened links are all TicketWeb pages and were left alone, outside its hours. Every other link had been checked.

| Site | State | Why |
|---|---|---|
| axs | blocked | HTTP 403 on home, venue and event pages |
| bachtrack | blocked | HTTP 403 |
| bandsintown | blocked | HTTP 403 on city page (same as venue stage) |
| bandsintown_rest | blocked | 403 without an app_id; robots.txt disallows; artist-scoped only (no city search), so a key would not give a city listing |
| brooklynvegan | blocked | Show-listing pages 403 (Cloudflare); homepage and RSS feed reachable but carry news posts, not listings |
| etix | blocked | HTTP 202 with an empty body (bot challenge) on venue search and venue pages |
| eventbrite_search | blocked | HTTP 405 (human verification) on search pages; organizer and event pages are reachable and collected by `eventbrite` |
| jazznearyou | blocked | Cloudflare challenge (403) |
| mood_musicofourdesire | blocked | Cloudflare challenge (403) |
| night_after_night | blocked | Substack Cloudflare challenge (403) on posts and feed |
| odea | blocked | Substack Cloudflare challenge (403) |
| omr_shows_api | blocked | 401; the HTML venue pages carry the same shows as JSON-LD (collected as `ohmyrockness`) |
| ovationtix | blocked | Cloudflare challenge; robots.txt disallows |
| resident_advisor_pages | blocked | Event, club and listing pages 403; the site's GraphQL endpoint answers and is collected as `resident_advisor` |
| seetickets_eventim | blocked | seetickets.us 403; white-label pages (now wl.eventim.us) serve a queue/challenge page |
| shotgun | blocked | HTTP 429 (Vercel security checkpoint) on city and event pages |
| ticketleap | blocked | captcha on organizer pages |
| ticketweb | blocked | HTTP 530 (Cloudflare origin error) on search and venue pages; event pages linked from other sources are collected by the `ticketweb_events` platform-page collector (2026-12-07) |
| tixr | blocked | HTTP 403; robots.txt disallows |
| hothousejazz | empty | Calendar rendered client-side; no listings or feeds in the HTML |
| nonsensenyc | empty | 3 KB signup page; listings only in the email newsletter, no public archive |
| nycgo | empty | Domain unreachable (redirects to nyctourism.com); nyctourism.com events page has 10 editorial links |
| overlookmaps | empty | Client-rendered; no events in HTML |
| timeout_ny | empty | Events calendar page has no event JSON-LD or event links (editorial articles only) |
| universe | empty | 3 KB JS shell for explore and event pages; API needs a user or ticket-type id |
| wbgo | empty | Calendar rendered client-side; no event JSON-LD |
| bkmag | skipped | Editorial round-ups; no structured event records |
| bushwickdaily | skipped | Now reachable (was 403); client-rendered cards (dates/times load in JS), listings are mostly non-music and Long Island; parser not built in this run |
| fever | skipped | Candlelight concert pages reachable; plan data in an untyped JSON blob, parser not built in this run |
| gothamist_wnyc | skipped | Editorial (Nuxt); no event records |
| hypebot_concerts | skipped | A handful of genre-page highlights; no full listing |
| livenation | skipped | Venue pages render client-side (React server components); events are Ticketmaster's, covered by the Discovery API once a key exists |
| newyorkclassicalreview | skipped | Free-text calendar posts; parser not built in this run |
| nylatinculture | skipped | Editorial features; no structured listings |
| partiful_discover | skipped | Discover page shows ~15 trending events nationwide; public event pages linked from other sources are collected by `partiful` |
| posh_explore | skipped | Explore page shows a few national events; event pages linked from other sources are collected by `posh` |
| prekindle | skipped | No public directory; no NYC organizer links found |
| secretnyc | skipped | Editorial lists; probe URL 404 |
| showclix | skipped | Marketing homepage, no public directory; 3 NYC event links in the venue crawl |
| smallslive | skipped | A venue's own calendar (Smalls/Mezzrow): out of scope for this stage |
| theskint | skipped | WordPress posts API works, but listings are free text (daily round-ups, one paragraph per item) with no structured venue or performer fields; parser not built in this run |
| tickettailor | skipped | No public directory; no NYC box offices found in ticket links |
| villagevoice | skipped | Reviews and features only; no event listings |
| withfriends | skipped | Discover page has no event links in HTML; no NYC organizer links found |

## Readers

| reader | venues | working | limited | not_working | nothing_listed | archive | new |
|---|---|---|---|---|---|---|---|
| smallslive | 1 | 1 | 0 | 0 | 0 | 921 | 1114 |
| smallslive_json | 1 | 1 | 0 | 0 | 0 | 921 | 1114 |
| squarespace_events | 28 | 22 | 0 | 1 | 5 | 233 | 405 |
| dice_venue | 30 | 24 | 4 | 0 | 2 | 314 | 346 |
| tw_wp | 3 | 3 | 0 | 0 | 0 | 305 | 330 |
| eventbrite_org | 10 | 7 | 0 | 0 | 3 | 267 | 279 |
| viewcy | 3 | 3 | 0 | 0 | 0 | 203 | 238 |
| tockify | 2 | 2 | 0 | 0 | 0 | 206 | 213 |
| jalc | 1 | 1 | 0 | 0 | 0 | 131 | 133 |
| html | 4 | 4 | 0 | 0 | 0 | 50 | 127 |
| bluenote | 1 | 1 | 0 | 0 | 0 | 120 | 120 |
| wp_cards_pages | 1 | 1 | 0 | 0 | 0 | 115 | 115 |
| vanguard | 1 | 1 | 0 | 0 | 0 | 96 | 104 |
| pocket | 1 | 1 | 0 | 0 | 0 | 53 | 93 |
| turntable | 1 | 1 | 0 | 0 | 0 | 56 | 92 |
| tw_list | 2 | 2 | 0 | 0 | 0 | 82 | 91 |
| django | 1 | 1 | 0 | 0 | 0 | 74 | 90 |
| petes_calendar | 1 | 1 | 0 | 0 | 0 | 88 | 90 |
| venuepilot | 6 | 4 | 0 | 2 | 0 | 58 | 83 |
| shrine_calendar | 1 | 1 | 0 | 0 | 0 | 79 | 79 |
| aeg | 5 | 5 | 0 | 0 | 0 | 63 | 63 |
| ical | 3 | 3 | 0 | 0 | 0 | 39 | 54 |
| seetickets_wl | 2 | 2 | 0 | 0 | 0 | 51 | 52 |
| citywinery_events | 1 | 1 | 0 | 0 | 0 | 51 | 51 |
| inffuse | 1 | 1 | 0 | 0 | 0 | 47 | 48 |
| jsonld | 2 | 2 | 0 | 0 | 0 | 0 | 47 |
| kyd_org | 3 | 3 | 0 | 0 | 0 | 39 | 39 |
| p13_shows | 1 | 1 | 0 | 0 | 0 | 36 | 36 |
| lpr_events | 1 | 1 | 0 | 0 | 0 | 36 | 36 |
| stone_calendar | 1 | 1 | 0 | 0 | 0 | 0 | 34 |
| livenation | 2 | 2 | 0 | 0 | 0 | 0 | 29 |
| roulette_events | 1 | 1 | 0 | 0 | 0 | 21 | 21 |
| wix_warmup | 2 | 1 | 0 | 0 | 1 | 17 | 17 |
| arena_events | 1 | 1 | 0 | 0 | 0 | 11 | 11 |
| wp_rest | 1 | 1 | 0 | 0 | 0 | 11 | 11 |
| wp_cards | 1 | 1 | 0 | 0 | 0 | 7 | 11 |
| pacha_nyc | 1 | 1 | 0 | 0 | 0 | 11 | 11 |
| nationalsawdust | 1 | 1 | 0 | 0 | 0 | 0 | 11 |
| date_lines | 4 | 4 | 0 | 0 | 0 | 6 | 8 |
| text_lines | 4 | 4 | 0 | 0 | 0 | 3 | 8 |
| tribe | 2 | 1 | 0 | 1 | 0 | 3 | 3 |
| eventbrite_music | 2 | 1 | 0 | 0 | 1 | 0 | 2 |
| fivespot | 1 | 0 | 0 | 1 | 0 | 14 | 0 |
| next_data | 1 | 0 | 0 | 0 | 1 | 0 | 0 |
| month_grid | 1 | 0 | 0 | 1 | 0 | 0 | 0 |
| zincbar | 1 | 0 | 0 | 1 | 0 | 0 | 0 |

## Venues

working: 117, no shows listed: 13, not working: 7, limited: 4

| Venue | Reader | State | Archive | New | Note |
|---|---|---|---|---|---|
| Alphaville | dice_venue | limited | 10 | 10 | dice_venue: list cut at 30 events before the window ends (2027-01-19) |
| Cassette | dice_venue | limited | 6 | 7 | dice_venue: list cut at 30 events before the window ends (2027-02-10) |
| Public Records | dice_venue | limited | 25 | 27 | dice_venue: list cut at 30 events before the window ends (2027-02-10) |
| Xanadu | dice_venue | limited | 0 | 10 | dice_venue: list cut at 30 events before the window ends (2027-01-17) |
| Bar Milagro | eventbrite_org | no shows listed | 0 | 0 |  |
| Basement | dice_venue | no shows listed | 0 | 0 |  |
| Cellar Dog | squarespace_events | no shows listed | 0 | 0 |  |
| Common Ground Bar | wix_warmup | no shows listed | 0 | 0 |  |
| Flower Cat | squarespace_events | no shows listed | 0 | 0 |  |
| H0l0 | next_data | no shows listed | 0 | 0 |  |
| Kato Sake Works | squarespace_events | no shows listed | 0 | 0 |  |
| Madame X | dice_venue | no shows listed | 0 | 0 |  |
| Purgatory | eventbrite_org | no shows listed | 0 | 0 |  |
| Sanger Hall | squarespace_events | no shows listed | 0 | 0 |  |
| St. Mazie | eventbrite_org | no shows listed | 0 | 0 |  |
| Starr Bar | squarespace_events | no shows listed | 0 | 0 |  |
| Union Hall | eventbrite_music | no shows listed | 0 | 0 |  |
| Five Spot Jazz | fivespot | not working | 14 | 0 | 404 https://www.fivespotjazz.com/upcomingshows |
| Good Room | venuepilot | not working | 0 | 0 | venuepilot: no accountIds on the page |
| Gottscheer Hall | tribe | not working | 0 | 0 | 404 https://www.gottscheerhall.com/wp-json/tribe/events/v1/events?per_page=50&page=1&start_date=2026-12-27+00%3A00%3A00&end_ |
| Kaufman Music Center | month_grid | not working | 0 | 0 | verification page (bot check) https://www.kaufmanmusiccenter.org/kc/calendar/2026/12/; verification page (bot check) https://www.kaufmanmusiccenter.org/kc/calendar/2027/01/; verification page (bot che |
| Roulette | venuepilot | not working | 0 | 0 | venuepilot: no accountIds on the page |
| Talon Bar | squarespace_events | not working | 4 | 0 |  |
| Zinc Bar | zincbar | not working | 0 | 0 | 403 https://www.zincbar.com/wp-json/tribe/events/v1/events?per_page=50&page=1&start_date=2026-12-27+00%3A00%3A00&end_date=20; zincbar: no JSON page 1 |
| (Le) Poisson Rouge | lpr_events | working | 36 | 36 |  |
| 11th St. Bar | html | working | 23 | 24 |  |
| 3 Dollar Bill | squarespace_events | working | 11 | 18 |  |
| 54 Below | wp_cards_pages | working | 115 | 115 |  |
| 99 Scott | dice_venue | working | 7 | 7 |  |
| Advent Lutheran Church | text_lines | working | 0 | 2 |  |
| An Beal Bocht Cafe | squarespace_events | working | 10 | 16 |  |
| ArtSpace | dice_venue | working | 16 | 16 |  |
| Arthur's Tavern | html | working | 0 | 67 |  |
| B Scene | squarespace_events | working | 1 | 2 |  |
| Baby's All Right | seetickets_wl | working | 36 | 37 |  |
| Bar Bayeux | squarespace_events | working | 0 | 3 |  |
| Bar LunAtico | squarespace_events | working | 0 | 46 |  |
| Barbès | viewcy | working | 109 | 115 |  |
| Barclays Center | arena_events | working | 11 | 11 |  |
| Berlin | tw_wp | working | 19 | 37 |  |
| Birdland (Jazz Club + Theater) | tw_wp | working | 251 | 256 |  |
| Black Spectrum Theater Co. | date_lines | working | 0 | 1 |  |
| Blue Note | bluenote | working | 120 | 120 |  |
| Bowery Ballroom | tw_list | working | 31 | 33 |  |
| Bowery Palace | tw_wp | working | 35 | 37 |  |
| Branded Saloon | ical | working | 2 | 2 |  |
| Bronx Music Hall | date_lines | working | 2 | 2 |  |
| Brooklyn Art Haus | eventbrite_music | working | 0 | 2 |  |
| Brooklyn Steel | aeg | working | 16 | 16 |  |
| C'mon Everybody | dice_venue | working | 6 | 9 |  |
| Cafe Wha? | eventbrite_org | working | 91 | 96 |  |
| Chelsea Table & Stage | eventbrite_org | working | 32 | 32 |  |
| Christ and St. Stephen's Church | date_lines | working | 0 | 1 |  |
| City Winery | citywinery_events | working | 51 | 51 |  |
| Close Up | viewcy | working | 65 | 75 |  |
| Drom | dice_venue | working | 25 | 25 |  |
| Elsewhere | eventbrite_org | working | 46 | 49 |  |
| Empire Stage | dice_venue | working | 1 | 1 |  |
| Flairmaison Bar and Lounge | html | working | 0 | 9 |  |
| Freddy's Bar | squarespace_events | working | 34 | 42 |  |
| Friends and Lovers | squarespace_events | working | 3 | 5 |  |
| Gold Sounds | dice_venue | working | 9 | 9 |  |
| Gramercy Theatre | livenation | working | 0 | 11 |  |
| Groove | eventbrite_org | working | 77 | 77 |  |
| Hart Bar | ical | working | 29 | 41 |  |
| IBeam Brooklyn | squarespace_events | working | 5 | 5 |  |
| ISSUE Project Room | date_lines | working | 4 | 4 |  |
| Irving Plaza | livenation | working | 0 | 18 |  |
| Jalopy Tavern | viewcy | working | 29 | 48 |  |
| Jazz at Lincoln Center (+ Dizzy's Club) | jalc | working | 131 | 133 |  |
| Judson Memorial Church | squarespace_events | working | 0 | 33 |  |
| Knockdown Center | dice_venue | working | 14 | 14 |  |
| Lincoln Center Presents | html | working | 27 | 27 |  |
| Lowlands Bar | squarespace_events | working | 0 | 2 |  |
| Lucky 13 Saloon | eventbrite_org | working | 7 | 10 |  |
| Mama Tried | squarespace_events | working | 0 | 6 |  |
| Market Hotel | venuepilot | working | 1 | 5 |  |
| Marquee New York | dice_venue | working | 16 | 16 |  |
| Melrose Ballroom | squarespace_events | working | 5 | 5 |  |
| Mercury Lounge | tw_list | working | 51 | 58 |  |
| National Sawdust | nationalsawdust | working | 0 | 11 |  |
| Nebula | dice_venue | working | 7 | 7 |  |
| New York Irish Center | squarespace_events | working | 2 | 2 |  |
| Night Club 101 | jsonld | working | 0 | 27 |  |
| One Flight Up | squarespace_events | working | 1 | 46 |  |
| Pacha New York | pacha_nyc | working | 11 | 11 |  |
| Paragon | dice_venue | working | 6 | 6 |  |
| Paramount Times Square in Generator Hotel | dice_venue | working | 3 | 3 |  |
| Peck Slip Social | squarespace_events | working | 12 | 13 |  |
| Pete's Candy Store | petes_calendar | working | 88 | 90 |  |
| Pianos | dice_venue | working | 11 | 11 |  |
| Racket | aeg | working | 12 | 12 |  |
| Rough Trade NYC | dice_venue | working | 6 | 6 |  |
| Roulette | roulette_events | working | 21 | 21 | 404 https://roulette.org/calendar/page/6/ |
| SILO Brooklyn | dice_venue | working | 22 | 22 |  |
| SOB's | wp_rest | working | 11 | 11 |  |
| Saint Vitus | dice_venue | working | 19 | 19 |  |
| Shrine | shrine_calendar | working | 79 | 79 |  |
| Sleepwalk | dice_venue | working | 19 | 19 |  |
| SmallsLIVE (Smalls, Mezzrow, Jazzcultural) | smallslive, smallslive_json | working | 921 | 1114 |  |
| Smoke | turntable | working | 56 | 92 |  |
| Soho Live | venuepilot | working | 0 | 8 |  |
| Somewhere Nowhere | dice_venue | working | 0 | 12 |  |
| Sony Hall | p13_shows | working | 36 | 36 |  |
| Soup and Sound | squarespace_events | working | 1 | 1 |  |
| Sour Mouse | inffuse | working | 47 | 48 | 404 https://www.eventbrite.com/e/nyc-underground-live-art-battle-tickets-816502499957?aff=cal |
| Stone Circle Theatre | ical | working | 8 | 11 |  |
| Sunny's | tockify | working | 11 | 18 |  |
| Superior Ingredients | squarespace_events | working | 5 | 5 |  |
| TV Eye | seetickets_wl | working | 15 | 15 |  |
| Terminal 5 | aeg | working | 10 | 10 |  |
| Terra Blues | squarespace_events | working | 61 | 61 |  |
| The Bitter End | venuepilot | working | 48 | 59 |  |
| The Broadway | squarespace_events | working | 4 | 8 |  |
| The Brooklyn Monarch | dice_venue, kyd_org | working | 11 | 12 |  |
| The Church of Saint Mary the Virgin | text_lines | working | 0 | 2 |  |
| The DL | jsonld | working | 0 | 20 |  |
| The Delancey | dice_venue | working | 9 | 9 |  |
| The DiMenna Center for Classical Music | tribe | working | 3 | 3 |  |
| The Django | django | working | 74 | 90 |  |
| The Gin Mill | dice_venue | working | 4 | 5 |  |
| The Iridium | wix_warmup | working | 17 | 17 |  |
| The Jazz Gallery | squarespace_events | working | 40 | 45 |  |
| The Meadows | aeg, kyd_org | working | 10 | 10 |  |
| The Pocket Jazz Club | pocket | working | 53 | 93 |  |
| The Record Shop | text_lines | working | 3 | 3 |  |
| The Red Lion | tockify | working | 195 | 195 |  |
| The Stone | stone_calendar | working | 0 | 34 |  |
| The Sultan Room | dice_venue | working | 19 | 18 |  |
| The Wolfhound | squarespace_events | working | 19 | 19 |  |
| The Wood Shop | dice_venue, kyd_org | working | 18 | 17 |  |
| Trans-Pecos | venuepilot | working | 9 | 11 |  |
| Trinity Lutheran Church | text_lines | working | 0 | 1 |  |
| Union Pool | dice_venue | working | 25 | 25 |  |
| Unveiled | dice_venue | working | 0 | 4 |  |
| Village Vanguard | vanguard | working | 96 | 104 |  |
| Webster Hall | aeg | working | 15 | 15 |  |
| Williamsburg Music Center | eventbrite_org | working | 14 | 14 |  |
| Wonderville | squarespace_events | working | 15 | 22 |  |
| Young Ethel's | wp_cards | working | 7 | 11 |  |
| pinkFROG cafe | eventbrite_org | working | 0 | 1 |  |
