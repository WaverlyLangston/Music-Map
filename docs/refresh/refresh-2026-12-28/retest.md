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
