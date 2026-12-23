# Sony Hall (v_44e9b91c0aae) — recheck of collector v2

Checked 2026-12-23 ~10:45Z against my own list and sample: /home/claude/check/v_44e9b91c0aae/sample.yaml (22 checked events, 28 music nights). Collector output: collector_output_v2.csv (36 rows).

## Verdict: ACCEPTED

Recall is 100%, and every checked field matches, including price_min and age.

## Recall (per performance)
- My list has 36 music performances, Jan 1 – Feb 28, 2027.
- All 36 are in v2, matched on date + start + title: **100%**. v2 has no extra rows.
- The four items v1 missed are all present now:
  - New York Voices, Feb 19
  - The Jazz Room, Jan 24 at 21:00
  - Covers for Lovers, Jan 31 at 21:30
  - Sergio Mendes, Feb 3 at 21:30
- Non-music shows are gone: Candace Bushnell (Jan 14) and The Glam Awards (Feb 8) were dropped, which is correct.

## Field check
**Pages:** 12 of my 14 opened show pages are music shows, now in v2. I also checked four more pages for prices: Tributes (Jan 17), Late Development (Jan 12), R&B Sundays (Feb 7) and All You Need Is John (Feb 15). That makes 16 pages and 18 rows. On all of them, date, start, doors, title, status and ticket link match.
- Jane Eugene (Jan 29) is correctly `postponed`.
- Fever ticket links are now present on all 6 Candlelight rows and both Jazz Room rows.
- Event links are all full addresses (`https://sonyhall.com/shows/?eid=…`).

**Lowest price and age:**

| Show | Lowest price on page | v2 | Age on page | v2 |
|---|---|---|---|---|
| Elton Vs. Billy 1/2 | 29.50 (SRO) | 29.5 | All Ages | allages |
| Late Development Live 1/12 | 65 (GA/SRO) | 65 | All Ages | allages |
| Tributes… 1/17 | 20 (SRO advance) | 20 | All Ages | allages |
| Harlem Gospel Choir 1/18 | 28 (GA) | 28 | All Ages | allages |
| Kinda Kinks 1/26 | 25 (SRO) | 25 | All Ages | allages |
| Jane Eugene 1/29 | 45 (GA/SRO advance) | 45 | All Ages | allages |
| Covers for Lovers 1/31 ×2 | 65 (VIP Wing advance, only tier) | 65 | All Ages | allages |
| Sergio Mendes 2/3 ×2 | 39.50 (SRO) | 39.5 | All Ages | allages |
| Bob Marley Tribute 2/5 | 38 (SRO advance) | 38 | 18+ | 18+ |
| R&B Sundays 2/7 | 50 (SRO advance) | 50 | All Ages | allages |
| All You Need Is John 2/15 | 57 (SRO) | 57 | All Ages | allages |
| New York Voices 2/18, 2/19 | 39.50 (SRO) | 39.5 | All Ages | allages |
| I Love R&B Party 2/27 | 10 (SRO early bird) | 10 | 21+ | 21+ |
| Candlelight / Jazz Room (Fever) | none stated | blank | none stated | blank |

- **Tributes, Jan 17:** v2's price is 20. That is the real Standing Room Only advance price, not the "$20 Minimum Per Person at Tables" line. No row uses the table minimum as its price.

## Notes (not errors)
- **Age format:** the collector writes `allages`, `18+` and `21+`, while the page says "All Ages for Entry". The meaning is the same.
- **Performers:** some lineups hold a presenter or show name instead of an artist. Covers for Lovers gives "Slow Jamz", which is the presenter. Bob Marley gives "CCB Reggae All-Stars", which is the artist block on the page, so that one is fine. These weren't in scope.
- **Prices for two-show nights:** Covers for Lovers and Sergio Mendes list one set of prices for both shows, so v2 gives both rows the same price. That is correct for what the page says.
- **Cached pages:** some show pages came back as cached copies from Nov–Dec 2026. I read the Bob Marley page live in the cloud browser. I didn't open any Ticketmaster pages.
