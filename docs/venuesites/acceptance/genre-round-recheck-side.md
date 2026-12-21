# Re-check of side-draft fixes (collector_output_v2.csv), Jan 1 – Feb 28, 2027

- **Checker:** checker agent genre round. I did not build these fixes.
- **Standard:** the same as the first check (report_side.md).
- **Sources:** the 2026-12-20 rendered snapshots, plus live reads on 2026-12-21:
  - cloud browser: Iridium event pages;
  - WebFetch: the ISSUE list and event pages, and the Bronx Music Hall home page.
  - Sunny's Tockify agenda: read live in the browser during the first check.
- **Sign-ins and bot checks:** none.

| Venue | Verdict | Recall (music) | Extras | Field errors |
|---|---|---|---|---|
| Racket | accepted | 12/12 | 0 | 0 |
| Webster Hall | accepted | 15/15 | 0 | 0 (1 note) |
| The Iridium | accepted | 17/17 nights | 0 | 0 |
| ISSUE Project Room | accepted | 4/4 at ISSUE | 0 | 0 (1 unsure) |
| Bronx Music Hall | accepted (fewer than 3 shows) | 2/2 | 0 | 0 |
| Sunny's | accepted | 11/11 | 0 | 0 |

## Racket — accepted
- **Strings from Paris (2/18):** now `Strings from Paris (headliner); Aaron Paris (support)`, which matches the page.
- **Chuck Palahniuk author talk:** removed.
- **Other rows:** I compared all 12 rows with v1 on date, start, doors, ticket link, event link, age and status. They are identical, and the v1 values had already been verified against the venue's AEG file.
- **Columns:** v2 no longer has the `event_type` and `room` columns. Both were blank for this venue.

## Webster Hall — accepted
- **Flatspot (2/6):** all six acts are now listed in page order: Trapped Under Ice, Breakdown, End It, Raw Brigade, Iron Mind, Fröthing Mad.
  - Note: the page shows "Breakdown (Blacklisted Line-up)". I accept "Breakdown" as the act name.
  - Note: all six acts are tagged `support` and none `headliner`. The page does not rank them either.
- **Fashion runway rows:** the three TITUS runway rows are removed.
- **Other rows:** the remaining 15 rows match v1 on every field. Rows checked again on event pages: DakhaBrakha, Greensky Bluegrass, WONHO and Fanday (start and doors); Body Ball and Womack Sisters (start).

## The Iridium — accepted
- **Multi-night runs:** each night now has its own row. Mark Lettieri 1/7 and 1/8, Albert Lee 1/22 and 1/23, Steve Forbert 1/29 and 1/30, Jeff Lorber 2/12 and 2/13.
- **Second-night times:** each of these event pages has a flyer that reads "… at 8:30PM" for both nights. All four second-night rows are 20:30, which matches.
- **Ticket and event links:** they match the event pages. Some are TicketWeb search URLs, which is the link the site itself gives.
- **Other rows:** the other 9 rows are unchanged from v1.

## ISSUE Project Room — accepted
- **Live list:** the live page lists 5 events. Living Sound Lab (2/26, at Brooklyn Music School Playhouse) is now left out, so 4 rows at 22 Boerum Pl remain. Recall is 4/4.
- **Ticket links:** the TicketSpice links on all 4 rows match the event pages.
- **Prices:**
  - Evidence, Butch Morris and Sunken Cheek: the event pages say "($22 - 14)", and the rows have `$22 - 14`, min 14, max 22. This matches.
  - L'Rain: the row has `$27`, min 27, max 27. The page reads "($27 - 0)", which may mean $0 for members (who can RSVP free). I recorded this as unsure, not as an error.
- **Dates and times:** all match.
- **Note:** event_url is still blank. It is not one of the scored fields.

## Bronx Music Hall — accepted (fewer than 3 shows)
- **Live list:** the live home page lists 3 January events and none in February. The Word on 163rd (spoken word) is left out, so 2 rows remain.
- **Ticket links:** both OvationTix links match: production 1298877 and production 1299441.
- **Doors:** blank on both rows. Neither event says "Doors open", so blank is correct.
  - The "Doors open at" fix could not be tested here: the only event on the page with a door time is The Word on 163rd, and it is now excluded.
- **Coverage:** every field of both shows is right.

## Sunny's — accepted
- **Age:** all 9 Tone's Bluegrass Jam rows now have `21+`, from "All welcome, 21 and older."
- **Gospel jam:** both Edith's Agnostic Gospel Jam rows have a blank age, which is correct because their text gives none.
- **Other fields:** dates and start times match the agenda for all 11 rows.

## Samples updated
- **v_7b73dadffc5e:** added the times for Albert Lee 1/23 and Jeff Lorber 2/13, and added Steve Forbert 1/30.
- **v_3753665df3fe:** added Evidence 2/6.
