# Re-check of fixes (Groove v2, Young Ethel's v2)

Checked by: checker agent, genre round. Pages read 2026-12-21, from about 01:45 to 02:05 UTC, in the cloud browser. No sign-in, no bot checks, no checkout. On Eventbrite I only opened the date and time picker.
I did not edit any code or config.

| Venue | Verdict | Fixes confirmed | Spot rows | Errors |
|---|---|---|---|---|
| Groove `v_e4dbe1c630bb` (collector_output_v2.csv) | **accepted** | 3/3 | 4/4 rows correct on every field | 0 |
| Young Ethel's `v_bc6ca0a06ebf` (collector_output_v2.csv) | **accepted** | 2/2 | 7/7 rows correct on every field; recall 7/7 | 0 |

## Groove

**Fixes**

1. **Sunday Black Soul Experience rows.** All 10 rows (Jan 3, 10, 17, 24, 31 at 21:00 and 23:00) now have price_raw, min, max and free all blank.
   - Earlier live check of this series (series 1424871532109): the ticket price shows "Free", and the $10 music charge applies only on "Fridays, Saturdays, and holiday Sundays".
   - Blank is acceptable here; it is no longer the wrong value of 10.
   - Jan 17 is also blank, as intended. That is the ambiguous holiday Sunday, so blank is the safe value.
   - Dates and times are unchanged and still match the picker.
2. **Seven Teller (Phish at MSG Pre-Party), Jan 2.** Performer is now `Seven Teller (headliner)`, which matches the page's Lineup section.
3. **1 Hit Summer, Jan 3.** Performer is now `1 Hit Summer (headliner)`. The act is named on its page ("1 Hit Summer Live at Groove").

**Spot rows** (every field: date, start, doors, price, performers, ticket URL, event URL, name, age, status)

- **Black Soul Experience, Friday Jan 1, 21:30.**
  - Picker shows Fri Jan 1 with sets at 9:30 pm and 11:30 pm.
  - Page price $13.40; the row has "From $13.40" with 13.4/13.4.
  - Event URL is the child URL. Doors and age are blank, which is fine. Correct.
- **Sonic Bullet, Jan 9, 21:30 and 23:30.**
  - Picker for Sat Jan 9 shows "9:30 pm - 11:00 pm" and "11:30 pm - 1:00 am". This also settles the set times that were unconfirmed in the first report.
  - Price "$10 cover charge at the door" matches the description. Correct.
- **Siibii, Jan 14** (single show).
  - 19:00 start, doors 18:00, From $19.67, performer Siibii, Eventbrite URL. Correct; values from the page read during the first check, and the row is unchanged in v2.
- **Michael Williams, Feb 13, 21:30 and 23:30.**
  - Picker shows Sat, Feb 13 only, with 9:30 pm and 11:30 pm sets.
  - Page price "Free" with no cover text; the price fields are blank, which is acceptable (a blank beats a wrong value).
  - Performer and URLs correct.

**UNLTD series**

- Picker dates: Fri Jan 22, Fri Feb 26, Fri Mar 12, Fri Mar 26.
- Jan 22 sets are 9:30 pm and 11:30 pm.
- v2 has Jan 22 and Feb 26 at 21:30 and 23:30, which matches. Nothing is missing or extra in the window.
- With this, every Groove series has now been checked against its picker.

## Young Ethel's

**Live page:** https://youngethels.com/events. It lists days through Mon 1/4. These are the in-window "(Music)" lines:

| Page (date, time, title) | Collector | Result |
|---|---|---|
| FRI 1/1 9pm 'til late, THE RESIDENCY | 2027-01-01 21:00, no performers | correct (single show title) |
| SAT 1/2 3-6pm, NINJAMAN PRESENTS MUSIC MATINEE SHOW | 15:00, no performers | correct ("presents" title, not split) |
| SAT 1/2 6:30pm, THE QUE LINDAS// KAREN HUDSON RIVER BAND | 18:30, both acts | correct |
| SAT 1/2 9pm 'til late, RAYMOND BALLY// GREEN CITY TREES// THE MAJESTIES | 21:00, three acts in order | correct |
| SUN 1/3 1-4pm, THE JAMES ROCKET// POPPY | 13:00, both acts | correct |
| SUN 1/3 5pm, A COSMIC WINGSPAN// LEAD IN BONE | 17:00, both acts | correct |
| MON 1/4 4:30pm, TRL: TODDLER REQUEST LIVE! … SING-ALONG | 16:30, no performers | correct (family sing-along, no act named) |

- **Recall:** 7/7, with no extras. The 1/3 9pm Draglesque and 1/4 Open mic lines are correctly left out.
- **Other fields:** the page shows no price, ticket link, event link, doors or age, and the collector leaves all of these blank. That is correct (7/7 each).
- **Event names:** the "(Music)" tag is stripped and titles are kept as shown.
- **Roles:** "//" acts are all marked headliner. The page gives no billing order, so a co-bill reading is acceptable.
- **Year:** 2027 is inferred, and 1/2/2027 is a Saturday, so it is consistent.
- **Watch:** the live page also lists 12/30 "WE HAVE FUN STANDUP … (Music)", which is a comedy show mislabelled as Music. It is outside the window, so it was not scored, but it will pass the "(Music)" filter if it recurs.
