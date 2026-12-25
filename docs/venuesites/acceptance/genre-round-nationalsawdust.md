# Acceptance check: National Sawdust (v_461b3985c4c1)

Checked 2026-12-25 by checker agent genre round (National Sawdust). Window: Jan 1 - Feb 28, 2027.

## Verdict: NOT ACCEPTED

Recall is 10/11 = 90.9%, below the 98% target. Every field in the 10 kept rows matches the pages, and no non-music or other-place rows were kept. The only reason for rejection is one missed music event.

## Independent list (from /performances and each event page)
12 listings in the window. All 12 say "LIVE AT NATIONAL SAWDUST", so none is at another place.
- 11 are music.
- 1 is non-music: Jan 12, "Inside PROTOTYPE 2027—A Conversation with OperaWire". It is a moderated festival preview with conversations and excerpt performances, so it is talk-led. Dropping it is acceptable, although it is borderline.

## Recall
- Music events: 11. Matched in the CSV: 10. **Recall: 90.9%.**
- **Miss: 2027-02-03, "Emily Wells - Mirror Father - a workshop performance"** (/event/emily-wells-mirror-father-a-workshop-performance).
  - Page details: doors 6:30PM, 7:30 pm, OvationTix production/1280621.
  - This is a ticketed, seated performance of a song-cycle opera by a musician. It is not a class, but the title-keyword drop for "workshop" removed it.
  - Fix: treat "workshop performance", "work-in-development" and "workshop presentation" as performances. Only drop "workshop" when it names an actual class, or check the description for performance words.
- Non-music rows kept: 0. Other-place rows kept: 0.

## Field check (all 10 rows)
- Dates, start times, doors and titles match the event pages exactly.
  - Doors is 18:30 on all rows.
  - Start is 19:30 except Feb 27, which is 20:00 (correct).
- Each ticket_url is identical to the page's BUY TICKETS link.
  - Spot-opened BB Wisely (production/1295359): Sat Feb 6 2027, 7:30 pm.
  - Spot-opened Seen and Unseen night 2 (performance/11854369): Fri Jan 22 2027, 7:30 pm.
- Status is "scheduled" on every row. No page says sold out.

## Errors
1. Recall miss: Feb 3 Emily Wells (the "workshop" keyword is too broad).

## Notes (not errors)
- Prices are blank because the event pages don't show them. OvationTix does show them, for example BB Wisely is $30 base ($36.84 with fees) and Seen and Unseen is $45 base. Reading prices from OvationTix is an optional improvement.
