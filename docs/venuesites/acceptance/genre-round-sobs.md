# SOB's (v_1931e292531e): acceptance check

**Verdict: ACCEPTED**

- **Recall:** 11 of 11 music events = **100%** (target ≥98%). Nothing missed.
- **Non-music kept:** none.
- **Field errors:** 0 of 11 rows. Date, start, end, title, price_min, age, ticket link and status all match the site.

## How the checklist was built
- Source: the site's WP JSON feed (`/wp-json/wp/v2/events`, pages 1–3, ACF fields).
  - Pages 1–2 cover Jul 2026 to Apr 2027. Every item on page 3 is dated on or before Sep 2026.
  - The Dec 2026 and Jan 2027 calendar grids were checked against the feed and match it.
- The window (Jan 1 – Feb 28, 2027) has 15 feed items:

| date | title | music? | in CSV |
|---|---|---|---|
| 01-01 01:30 | Caribbean New Year's Eve | (out of window: starts before 06:00, so it belongs to the night of Dec 31; it also duplicates the Dec 31 23:59 listing) | no ✓ |
| 01-01 | Salsa Groove: New Year's Dance Class & Happy Hour | no: dance class. The description lists dance lessons and dance performances, with no band or DJ | no ✓ |
| 01-01 | Sak Pasé: Haitian Independence + New Year's Party | yes (DJ party) | yes |
| 01-02 | Molly & June's Honky Tonk: Line Dancing & Country Swing | yes: live country band DAYBREAK, despite the line-dance classes | yes |
| 01-02 | Bangers & Mashups | yes | yes |
| 01-08 | 27¢: Recession Pop Party | yes (DJ night) | yes |
| 01-09 | R&B Karaoke | no: karaoke | no ✓ |
| 01-12 | CECE PENISTON: FINALLY 35 | yes | yes |
| 01-13 | Kodie Shane | yes | yes |
| 01-16 | Bag Fuel Live Podcast | no: podcast | no ✓ |
| 01-21 | The G Simone Experience: Birthday Celebration | yes (DJs) | yes |
| 01-22 | 2000 + What? With Last Nite! A Live Band Experience | yes | yes |
| 01-23 | ANNISOKAY | yes (only on feed page 2) | yes |
| 02-05 | Kenny Sharp | yes | yes |
| 02-27 | SHĀHERI \| ROYĀ Tour 2027 | yes | yes |

## Field check
All 11 rows match the feed: start/end times, lowest price, age, the exact `event_link` URLs (kyd.to, or ticketweb for 2000 + What?), and status = scheduled. The site shows no sold-out or cancelled markers.

## Notes (not errors)
- **27¢ Recession Pop Party:** the price text is "Tickets: 27¢", so the true lowest price is 0.27. The collector leaves price_min blank, which the brief allows for prices the parser can't read. A parser that reads ¢ would set it to 0.27.
- The calendar labels the start time "Doors". The collector uses the feed's start time, which is the same value.
- Access: plain HTTP to sobs.com is blocked by the session proxy (403), and WebFetch was refused on permission. The check was done in the cloud browser.
