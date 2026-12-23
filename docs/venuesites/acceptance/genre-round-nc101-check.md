# Night Club 101 (v_f0f0bb97feed): acceptance check, Jan 1 – Feb 28, 2027

**Verdict: failed.**
- Recall is 15/25 (60%).
- Age is blank on every row, but every TicketWeb event page I opened shows "Age Limit 21+".

I judged collector_output_v2.csv, which reads the doors time from each event page. Apart from doors, every column is identical to v1. Checker: checker agent genre round, on 2026-12-22.

## Sources
- **Venue list:** the TicketWeb venue page https://www.ticketweb.com/venue/night-club-101-new-york-ny/686683, read in the cloud browser. It is split into 3 pages of 20 events each.
- **Address:** 101 Avenue A, New York, NY 10009. This is the address TicketWeb shows, not 13 Avenue A.
- **Event pages:** I opened Supertall, MUSIC! with 1-800-girlfriend, Corazón Cumbiambero and Winter Jazzfest in the cloud browser.
- **WebFetch was blocked:** a permission request for the TicketWeb event pages timed out, so those fetches did not go through.
- No sign-in was needed. No bot check appeared; the page carries only a reCAPTCHA badge.

## Recall: 15 of 25 music shows
**The 15 collected rows** cover all of list page 1 for the window (Jan 2 – Jan 24). Each title appears exactly once.

**Missed: everything on list page 2.** The collector does not follow TicketWeb's pagination. These 10 music shows in the window are missing:

| Date | Show |
|---|---|
| Jan 28 | Boy Golden |
| Jan 28 | better living., (T-T)b, Vivian (10 PM) |
| Jan 30 | Spirit Ghost, Consumables, Wyyrrd |
| Feb 2 | BRUVVY |
| Feb 3 | CAPYAC NYC Residency Night 1 |
| Feb 4 | Ruby Plume, Charm Pool |
| Feb 9 | Morgan Garrett, $quib, Silk Fence |
| Feb 10 | CAPYAC NYC Residency Night 2 |
| Feb 17 | CAPYAC NYC Residency Night 3 |
| Feb 18 | Cleo Reed |

**Correctly absent:** "I Miss You + Dirty Laundry Screening & Conversation" (Jan 29) is a film screening, not music.

## Field checks
I checked all 15 rows against the list. On 4 of them I also checked the event page.

**Date:** 15 of 15 correct.

**Start:** 15 of 15 correct.
- The list shows "7:00 PM (Doors 6:30 PM)", and the event header shows "10:00 PM EST" with a separate "Doors open 9:30 PM". So the header time is the start, not the doors, and the recorded starts are right.
- The 6:30PM and 9:30PM times in the page's meta description, which the collector copies into price_raw, are the door times. Nothing should read the start from that text.

**Doors (v2):** 15 of 15 correct.
- The 10 rows with a door time match the list exactly: 18:30 or 21:30.
- The 5 blank rows have no door time on the list: Supertall, ADMIN, Risk Advisory, Winter Jazzfest and Beyond The Basement II.

**Ticket link and name:** 15 of 15 correct.

**Status:** 15 of 15 `scheduled`, which is correct.

**Performers:** correct on every row checked.
- 1-800-girlfriend: the Line Up tab lists Marlowe, Henry's Turn, Veronica, Miss Woman The Woman (DJ). This matches the collector.
- Corazón Cumbiambero is blank on purpose (its only lineup name is the show's own name).
- The other bills match the comma-separated titles.

**Age: error on 4 of 4 rows checked.**
- Supertall, 1-800-girlfriend and Corazón show "Age Limit 21+" with 21-and-over terms. Winter Jazzfest's linked page says "This event is 21+".
- The collector's age is blank on all 15 rows.
- I expect every row has 21+, but I opened only these 4 pages.

**Price:**
- The numbers match TicketWeb's "Tickets starting at" figure, which includes fees. Examples:
  - 1-800-girlfriend: the collector's $14.86 is GA $10 + $4.86 fees.
  - Corazón: the collector's $27.22 is $20 + $7.22 fees.
  - Supertall: $0 is a free GA RSVP, so `free=True` is correct.
- **Convention question:** the face price is also shown ($10, $20). Decide whether to store the face price or the total with fees. I marked these as unsure, not as errors.
- **Defect:** price_raw holds the whole meta sentence ("Find tickets for … Tickets starting at $X") instead of the price text.
- **Winter Jazzfest (1/15):** the link goes to a VenuePilot festival-pass page: Manhattan Marathon, multiple venues, $95 including fees. The collector's price is blank. Keeping the row with no price is defensible, but it is a multi-venue festival pass.

## Fixes needed
1. Follow the venue list's pagination (`?page=2`, `?page=3`).
2. Read "Age Limit" from each event page.
3. Store only the price text in price_raw, and decide between face price and total with fees.

**Sample:** /home/claude/check/v_f0f0bb97feed/sample.yaml (6 shows: 3 found in the output, 3 missed).
