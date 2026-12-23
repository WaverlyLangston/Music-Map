# Night Club 101 (v_f0f0bb97feed) — re-check of collector_output_v3.csv

**Verdict: accepted.** Recall is 25/25 and no field errors were found. Checked by the checker agent (genre round) on 2026-12-22 in the cloud browser.

## Recall: 25/25
- **Pages read:** I read list pages 1 and 2 in full. Page 2 ends at Apr 23, and the list is sorted by date, so pages 3–4 hold only later shows.
- **Coverage:** every music show on the list in the window (Jan 2 – Feb 18) appears exactly once. That includes the 10 page-2 shows missing last time:
  - Boy Golden
  - better living.
  - Spirit Ghost
  - BRUVVY
  - CAPYAC nights 1–3
  - Ruby Plume
  - Morgan Garrett
  - Cleo Reed
- **Exclusion:** the Jan 29 film screening is left out, which is correct.

## Age and price_raw: 7 rows checked
- **Page 1 rows:** Supertall, 1-800-girlfriend and Corazón.
- **Page 2 rows:** Boy Golden, Spirit Ghost, Morgan Garrett and Cleo Reed.
- **Age:** every page shows "Age Limit 21+", and v3 has `21+` on all of them.
- **price_raw:** it now holds the price text only. On each checked page it equals the fee-inclusive total:
  - $23.10 = $17 + $6.10
  - $20.01 = $15 + $5.01
  - $27.22 = $20 + $7.22
  - $32.87 = $25 + $7.87
  - $14.86 = $10 + $4.86
  - $27.22 = $20 + $7.22

## Page-2 spot-check on every field
I checked Boy Golden, Spirit Ghost, Morgan Garrett and Cleo Reed on every field. All were correct:
- **Date and start:** 19:00, from the header "7:00 PM EST".
- **Doors:** 18:30, from "Doors open 6:30 PM".
- **Price, age, ticket link, name and status (scheduled):** match the page.
- **Performers:**
  - Spirit Ghost / Consumables / Wyyrrd and Morgan Garrett / $quib / Silk Fence match the header lineup order.
  - Boy Golden and Cleo Reed are blank. Their only lineup name is the show's own name, so this follows the collector's convention.

## Notes (not errors)
- **$0 RSVP shows** (Supertall, Risk Advisory, Beyond The Basement II): price and `free` are both blank. The page shows "GA RSVP $0" but never says "free", so blank is acceptable under SAMPLE_FORMAT. Showing these as free would be a separate decision.
- **Winter Jazzfest (1/15):** age is blank. Its link redirects to a VenuePilot multi-venue festival pass that says "21+" but has no TicketWeb Age Limit field.
- **Price convention:** prices are fee-inclusive, as TicketWeb's "Tickets starting at" shows them. The face price, without fees, is also on the page.

**Sample updated:** /home/claude/check/v_f0f0bb97feed/sample.yaml now includes Boy Golden, Spirit Ghost and Cleo Reed, all verified.
