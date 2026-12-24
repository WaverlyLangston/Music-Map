# Roulette (v_ffde622f68be): acceptance check

**Verdict: NOT ACCEPTED.** Recall and filtering pass. Price and status fields fail.

Checked 2026-12-24 with the cloud browser. WebFetch's permission prompt timed out, and the bash proxy blocks roulette.org.
Sources: /calendar/ pages 1-3 (the site has 5 pages; page 3 already runs past Feb 28), /calendar-view/ (nothing on Jan 1-11), 9 event pages, 1 OvationTix page.

## Recall
- My list has 23 events in Jan 1 – Feb 28, 2027: 21 music, 2 non-music. The non-music are both workshops: Feb 4 "Workshop: Annea Lockwood & Nate Wooley's A Sound Map…" and Feb 10 "Workshop: Ashcan Orchestra's Composing with Machines".
- The CSV has all 21 music events, with matching date and title: **recall 21/21 = 100%**. No misses.
- No non-music rows kept. Both workshops were correctly dropped.

## Field checks
- **date, start, title**: all 21 match the calendar. The only start that isn't 8:00 pm is Jan 12 at 6:30 pm, and the CSV has it right.
- **ticket_url**: each one matches the event's Buy Tickets link. The OvationTix production link for Feb 28 (1295871) opens the 2027/02/28 8:00 pm Ursula Oppens performance. Jan 12, Jan 13 and Jan 19 are sold through Winter Jazzfest (VenuePilot or nycwjf links). That is correct, so the task's "OvationTix" assumption doesn't hold for these 3.

## Errors
1. **status: sold out is missed (2 rows).** Mary Prescott: Ancestral Table on Jan 15 and Jan 16. Both the calendar summary and the event pages say "Tickets to this performance are currently sold out". The CSV has `scheduled` for both.
2. **price_max is wrong whenever doors cost more than advance.** The collector reads the short calendar line ("Tickets $25"). The event page gives the full price line ("$X advance | $Y doors | …"). Verified mismatches:
   - Jan 12 Collective Radiance: page says "$45-50 advance | $55 doors". CSV max is 50; it should be 55.
   - Jan 19 Spirits of Coltrane: page says "$55-65 advance | $65-75 doors". CSV max is 65; it should be 75.
   - Jan 20 Michael Gordon: 8: page says "$30 advance | $35 doors". CSV max is 30; it should be 35.
   - Jan 28 Improv Nights Night 1: page says "$25 advance | $30 doors". CSV max is 25; it should be 30.
   - Feb 28 Ursula Oppens: page says "$25 advance | $30 doors". CSV max is 25; it should be 30.
   - Probably the same for the other $25 rows (Improv Nights 2/3, Lambkin, Lockwood/Wooley, Mixology nights, Modney, Robinson, Marcelo) and for Zorn ($35) and Parker ($55). I did not open those pages.
   - Matches: Mary Prescott, both nights ("$85 advance | $85 doors"; 85/85 is correct).
3. **Free event comes out as blank.** Jan 27 Randy Coleman Memorial Concert: page says "Free w/ RSVP | doors 7pm". The CSV has price_min/max blank, price_text blank and ticket_url blank. It should be 0/0, with the RSVP link https://ci.ovationtix.com/36368/production/1293544.

## Fixes for the collector
- Take the price line from each event page (the full advance/doors line). Set min to the lowest of advance/doors and max to the highest. Leave out student/senior concessions, or record them separately.
- Map "Free" / "Free w/ RSVP" to 0/0, and use the RSVP link as the ticket URL when there is no Purchase Tickets link.
- Set status to sold_out when the text says "currently sold out".
# Roulette (v_ffde622f68be): v4 field re-check

**Verdict: NOT "fields correct".** 18 of 21 rows match the event pages. 3 rows are wrong (Jan 19, Jan 27, Feb 12).

Checked 2026-12-24. I opened all 21 event pages (the event_url values) in the cloud browser. For each I read the ticket line under the date/time, the "currently sold out" text, and the Buy Tickets / RSVP link.
Rules used: min/max = lowest/highest general advance/doors price. Student, senior and member prices are left out. A free RSVP event = free true with blank prices. Status is sold_out only when the page says so.

## Mismatches
1. **Jan 19 Spirits of Coltrane: price_max.** The page says "$55-65 advance | $65-75 doors". The max should be **75**; the CSV has 65. The min (55) is right.
   Doors is blank, which is **correct**: this page's line has no doors time.
2. **Jan 27 Randy Coleman Memorial Concert: prices.** The page says "Free w/ RSVP | doors 7pm". The CSV has price_min/max = 0.0/0.0. The rule given is blank prices with free=True. free=True, doors 19:00 and the RSVP ticket_url are all right.
   (The earlier report suggested 0/0. If 0/0 is now the accepted convention, this row passes.)
3. **Feb 12 Traxman + Kikù Hibino: doors.** The page's line ends "| doors 7", with no "pm". The CSV has doors blank; it should be **19:00**. The parser seems to require am/pm.

## Table (ours vs page)
| date | event | ours min/max | page price line (general) | ours doors | page doors | ours status | page | ticket_url | result |
|---|---|---|---|---|---|---|---|---|---|
| 01-12 | Collective Radiance | 45/55 | $45-50 adv, $55 doors | 18:00 | 6:00pm | scheduled | — | venuepilot …8b26d7 ✓ | OK |
| 01-13 | William Parker 75th | 55/65 | $55 adv, $65 doors | 19:00 | 7pm | scheduled | — | nycwjf.com/uuJNU ✓ | OK |
| 01-15 | Mary Prescott N1 | 85/85 | $85 adv, $85 doors | 19:00 | 7pm | sold_out | "currently sold out" | ovationtix perf 11888832 ✓ | OK |
| 01-16 | Mary Prescott N2 | 85/85 | $85 adv, $85 doors | 19:00 | 7pm | sold_out | "currently sold out" | ovationtix perf 11888835 ✓ | OK |
| 01-19 | Spirits of Coltrane | 55/**65** | $55-65 adv, $65-**75** doors | (blank) | none given | scheduled | — | venuepilot …0b5046 ✓ | **max wrong (75)** |
| 01-20 | Michael Gordon: 8 | 30/35 | $30 adv, $35 doors ($25 stu/sr excl.) | 19:00 | 7pm | scheduled | — | 1295147 ✓ | OK |
| 01-27 | Randy Coleman Memorial | **0/0**, free=True | Free w/ RSVP | 19:00 | 7pm | scheduled | — | RSVP 1293544 ✓ | **prices should be blank** |
| 01-28 | Improv Nights N1 | 25/30 | $25 adv, $30 doors | 19:00 | 7pm | scheduled | — | 1292976 ✓ | OK |
| 01-29 | Improv Nights N2 | 25/30 | $25 adv, $30 doors | 19:00 | 7pm | scheduled | — | 1292987 ✓ | OK |
| 01-30 | Improv Nights N3 | 25/30 | $25 adv, $30 doors | 19:00 | 7pm | scheduled | — | 1292988 ✓ | OK |
| 02-03 | Lambkin | 25/30 | $25 adv, $30 doors (members free, excl.) | 19:00 | 7pm | scheduled | — | 1294406 ✓ | OK |
| 02-05 | Lockwood/Wooley N1 | 25/30 | $25 adv, $30 doors | 19:00 | 7pm | scheduled | — | 1292998 ✓ | OK |
| 02-06 | Lockwood/Wooley N2 | 25/30 | $25 adv, $30 doors | 19:00 | 7pm | scheduled | — | 1293000 ✓ | OK |
| 02-07 | Zorn FLATLANDS | 35/40 | $35 adv, $40 doors ($30 stu/sr excl.) | 19:00 | 7pm | scheduled | — | 1295155 ✓ | OK |
| 02-11 | Ashcan / Ivana Dama | 25/30 | $25 adv, $30 doors | 19:00 | 7pm | scheduled | — | 1295209 ✓ | OK |
| 02-12 | Traxman + Kikù Hibino | 25/30 | $25 adv, $30 doors | **(blank)** | "doors 7" | scheduled | — | 1295211 ✓ | **doors should be 19:00** |
| 02-13 | dj blackpower et al. | 25/30 | $25 adv, $30 doors | 19:00 | 7pm | scheduled | — | 1295212 ✓ | OK |
| 02-16 | Modney: Nighthawks | 25/30 | $25 adv, $30 doors | 19:00 | 7pm | scheduled | — | 1296175 ✓ | OK |
| 02-18 | Jason Robinson Janus | 25/30 | $25 adv, $30 doors | 19:00 | 7pm | scheduled | — | 1296111 ✓ | OK |
| 02-24 | Alexis Marcelo | 25/30 | $25 adv, $30 doors | 19:00 | 7pm | scheduled | — | 1295542 ✓ | OK |
| 02-28 | Ursula Oppens / Hemphill | 25/30 | $25 adv, $30 doors | 19:00 | 7pm | scheduled | — | 1295871 ✓ | OK |

(OvationTix links are https://ci.ovationtix.com/36368/production/<id> unless shown as "perf"; each one matches the page's Buy Tickets / RSVP href exactly.)

## Suggested fixes
- Price ranges: parse every number in an "a-b" range, for both advance and doors. The max is currently taken from the advance range or from the first doors number, so Jan 19 lost the 75.
- Free events: emit blank price_min/max when free=True, or confirm that 0/0 is the convention.
- Doors: accept "doors 7" with no am/pm. For an evening venue, a bare hour of 1–11 means pm.
