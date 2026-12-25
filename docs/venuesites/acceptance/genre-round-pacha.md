# Acceptance check — Pacha New York (v_f9bd89c1d20c)

Checked 2026-12-24 (UTC) by checker agent genre round (Pacha). Window: Jan 1 – Feb 28, 2027.

## Verdict: REJECTED

- Recall is 9/11 = **81.8%** (the target is ≥98%).
- 1 field error (Eastenderz performers).
- No non-music events were kept.

## Sources
- DICE venue page https://dice.fm/venue/pacha-new-york-6dvb7, plus all 9 DICE event pages in the window. Read in the cloud browser.
- pacha-nyc.com/events (with "Show more" expanded), plus the Major Lazer event page. WebFetch was refused because a permission request timed out, so I read these in the cloud browser instead.

## Recall
My own list has 11 events. DICE lists 9 of them. pacha-nyc.com lists all 11.

The collector has the 9 DICE events. It misses:
1. **2027-02-20 Major Lazer Soundsystem**: 22:00–04:00, lineup Major Lazer, from $90. It is sold on pacha-nyc.com's own checkout and is not on DICE.
2. **2027-02-26 Dimitri Vegas & Like Mike**: 22:00–04:00, lineup Dimitri Vegas & Like Mike, from $90. It is on pacha-nyc.com only.

There are no extra or non-music rows. Jimi Jules on Dec 31 is correctly left out: it starts at 22:00 Dec 31, so it belongs to Dec 31.

## Field check (9 rows)
DICE gives no set times, only "Doors open". Start = doors is therefore correct under the rules. All ticket links resolve to the matching DICE event.

| Date | Title | Start/doors | Performers | price_min | Status | Result |
|---|---|---|---|---|---|---|
| 01-01 | Carl Craig & Moodymann | 22:00 | Carl Craig, Moodymann | 42.44 | scheduled | OK |
| 01-02 | SOSA | 22:00 | SOSA, FLETCH, Rooléh | 110.87 | sold out | OK (DICE: "From $110.87", only "Join wait list") |
| 01-09 | Shimza & Co | 22:00 | Shimza, Arodes, Darque | 79.57 | scheduled | OK |
| 01-15 | Âme DJ, Red Axes, Pachanga Boys | 22:00 | Âme, Red Axes, Pachanga Boys | 42.44 | scheduled | OK |
| 01-16 | Nicole Moudaber | 21:00 | Nicole Moudaber, Patrick Mason, Easttown, Idriss D | 42.44 | scheduled | OK (4th act is behind "Show more") |
| 01-23 | Korolova | 22:00 | Korolova | 105.03 | sold out | OK (only ticket: General Access Ninth Release $105.03, marked WAIT LIST) |
| 01-30 | Roger Sanchez | 22:00 | Roger Sanchez | 42.44 | scheduled | OK |
| 02-05 | A-Trak & Friends | 22:00 | A-Trak | 42.44 | scheduled | OK |
| 02-12 | Eastenderz | 22:00 | **CSV empty; DICE lineup: East End Dubs** | 53.05 | scheduled | **ERROR: performers missing** |

## Errors
1. Missed Major Lazer Soundsystem (2027-02-20). It is on the venue site only.
2. Missed Dimitri Vegas & Like Mike (2027-02-26). It is on the venue site only.
3. The Eastenderz (2027-02-12) row has empty performers. DICE lists East End Dubs.

## Notes
- **Address mismatch.** DICE and pacha-nyc.com both put the venue at 140 Stewart Avenue, Brooklyn ("Brooklyn Pacha"), not 618 W 46th St. The venue record's address and coordinates look out of date. This matters for the 30-minute walk radius.
- The CSV writes status as `sold_out`, while the sample format uses `sold out`. This is only a spelling convention; the values agree.
- The venue site shows its own prices without fees (e.g. $40). DICE shows all-in prices (e.g. $42.44). The collector correctly uses DICE's prices.
- To fix the misses, the collector needs to read pacha-nyc.com/events as well as DICE. That page loads more events with a "Show more" button.
# Re-check: Pacha New York collector v3 (v_f9bd89c1d20c)

Checked on 2026-12-25. I opened each event page in the cloud browser and compared it with `/home/claude/check/v_f9bd89c1d20c/collector_output_v3.csv`. The window is Jan 1 – Feb 28, 2027.

## Verdict: fields correct

- All 11 rows match the site on date, start, title, performers (in order), price_min, price_max, status and age.
- No event in the window is missing. The /events list, with "Show more" expanded, has exactly these 11 events between Jimi Jules (Dec 31, 2026) and MVSON (Mar 5, 2027).
- No ticket kind on any event shows as sold out or wait-list only, so all 11 rows are correctly `scheduled`. (On the site, only SOSA's banner says "SELLING FAST", and Korolova's VIP says "11 TICKETS LEFT".)

## Field comparison (ours = site unless marked)

| Date | Start (ours / site) | Title | Performers, in order (ours / site) | price_min (ours / site "BUY TICKETS FROM") | price_max (ours / site "BOOK BACKSTAGE FROM") | Status | Age | Result |
|---|---|---|---|---|---|---|---|---|
| 2027-01-01 | 22:00 / 22:00 | Carl Craig & Moodymann | Carl Craig, Moodymann / same | 40 / $40 | 100 / $100 | scheduled / available | 21+ / 21+ | OK |
| 2027-01-02 | 22:00 / 22:00 | SOSA | SOSA, FLETCH, Rooléh, Crewcutz, MASS / same | 100 / $100 | 250 / $250 | scheduled / available ("selling fast") | 21+ / 21+ | OK |
| 2027-01-09 | 22:00 / 22:00 | Shimza & Co | Shimza, ARODES, Darque / same | 75 / $75 | 300 / $300 | scheduled / available | 21+ / 21+ | OK |
| 2027-01-15 | 22:00 / 22:00 | Âme DJ, Red Axes, Pachanga Boys | Âme DJ, Red Axes, Pachanga Boys / same | 40 / $40 | 130 / $130 | scheduled / available | 21+ / 21+ | OK |
| 2027-01-16 | 21:00 / 21:00 | Nicole Moudaber | Nicole Moudaber, Patrick Mason, Easttown, Idriss D / same | 40 / $40 | 130 / $130 | scheduled / available | 21+ / 21+ | OK |
| 2027-01-23 | 22:00 / 22:00 | Korolova | Korolova / same | 95 / $95 | 245 / $245 | scheduled / available (VIP 11 left) | 21+ / 21+ | OK |
| 2027-01-30 | 22:00 / 22:00 | Roger Sanchez | Roger Sanchez / same | 40 / $40 | 130 / $130 | scheduled / available | 21+ / 21+ | OK |
| 2027-02-05 | 22:00 / 22:00 | A-Trak & Friends | A-Trak / same | 40 / $40 | 120 / $120 | scheduled / available | 21+ / 21+ | OK |
| 2027-02-12 | 22:00 / 22:00 | Eastenderz | East End Dubs / same | 50 / $50 | 150 / $150 | scheduled / available | 21+ / 21+ | OK |
| 2027-02-20 | 22:00 / 22:00 | Major Lazer Soundsystem | Major Lazer / same | 95 / $95 | 210 / $210 | scheduled / available | 21+ / 21+ | OK |
| 2027-02-26 | 22:00 / 22:00 | Dimitri Vegas & Like Mike | Dimitri Vegas & Like Mike / same | 95 / $95 | 225 / $225 | scheduled / available | 21+ / 21+ | OK |

Every event page shows the times as "22:00 - 04:00" (Nicole Moudaber shows "21:00 - 04:00"). Every page has the 21+ badge and the "No hidden fees" note.

## Missing events
None.

## Address
Yes, the address is 140 Stewart Ave, Brooklyn:
- The contact page says "140 Stewart Ave, Brooklyn, NY 11237, United States", and its FAQ says "140 Stewart Avenue, Brooklyn, NY 11237".
- Every event page shows the location as "Brooklyn Pacha".
- The site's map link points to 40.710525, -73.9263036.

The venue record still needs its address and coordinates changed from 618 W 46th St, as the earlier report noted.

## Notes (none affect the verdict)
- **Price kinds.** price_min is the cheapest ticket the site shows. On 4 events (Carl Craig, Âme, Nicole Moudaber, Eastenderz) that ticket is "Early Entry (Before 12AM)", and plain General Access costs $10 more. The CSV follows the site's "BUY TICKETS FROM" figure, which matches the rule.
- **Price_max kinds.** On Carl Craig the cheapest VIP ticket is the $100 Backstage Early Entry, and there is also a $150 Backstage ticket. price_max = $100 follows the site's "BOOK BACKSTAGE FROM" figure, which matches the rule.
- **Dimitri Vegas & Like Mike.** The flyer image also names 4YÚ and Pika Jenn, but the site's LINEUP list names only Dimitri Vegas & Like Mike. Under the rule (use the site's lineup), the CSV is correct.
- **Eastenderz page title.** The browser tab title says "12 Feb 26", which is a typo on the site. The page body and the list both say Fri, 12 Feb 2027.
- **ticket_url.** The ticket_url column points to fourvenues.com iframe links, while the site's own "BUY NOW" goes to pacha-nyc.com/checkout/…. I did not check ticket_url, because it was not one of the fields I was asked to compare.
