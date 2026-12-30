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

### Fixes and second rebuild, 2026-12-30 (approved by Waverly; this branch only, NOT live)
| | Live | First rebuild | After the fixes |
|---|---|---|---|
| Shows, December 27 - February 28 | 4,511 | 4,507 | **4,576** |
| Venues | 242 | 241 | **242** |
| Shows with 2+ agreeing sources | 2,416 | 2,795 | 2,815 |
| Shows with a price | 2,418 | 2,402 | 2,436 |

- **Berlin:** the geocoder had guessed "2A Grove Street" for "The Lower-Level of 2A Bar". Such guesses are now ignored (rule L8). All 5 shows are back.
- **Birdland and Mezzrow:** correction to the note above. TicketWeb's wording was not the cause. Its copies of a venue's own calendar lowered the room's "mostly music" score (rule VS11b), and biographies on Birdland's site use words like "great comedy" (rule CG3). Kurt Elling, Max Pollak and 8 more Marilyn Maye sets are in, at the right times. The 16 "Vinyl After Hours" nights are back too: vinyl DJs are in under rule M5.
- **BrownstoneJAZZ** added to the venue list (vf035; 107 Macon St, from NYC Tourism, TicketWeb and Songkick): 35 shows. TicketWeb names no acts, so they all read "BrownstoneJAZZ FEST CONCERT SERIES".
- **Against the live map:** 76 shows new, 8 gone. Five of the 8 are not losses: Ryo Kamibayashi is cancelled, Bronwyn was listed twice, two Birdland Latin Jazz sets are still shown under the act's other name, and Smoke's December 27 set changed time.
- **Still lost (3), held for a missing performer:** the Phish after-party at (Le) Poisson Rouge (December 30), Lovesong at Drom (February 19), Motion Ward at Night Club 101 (January 13). Not fixed.
- No more repeated shows than on the live map. Tests: 422 pass.
