# See Tickets genre round: acceptance check (Jan 1 – Feb 28, 2027)

Checked 2026-12-23 ~13:30 UTC. I built the lists from the white-label list pages and read the event pages in the cloud browser plus WebFetch. Every sold-out or odd page was re-read live, because some WebFetch reads were stale stored copies.
Note: `wl.seetickets.us/<Key>` now 302-redirects to `wl.eventim.us/<Key>`. Paging is `wafform.aspx?...&_lfv=12,24,…`.

| Venue | Verdict | Recall (music) | Fields checked | Rows with errors |
|---|---|---|---|---|
| Baby's All Right (v_ec7b560dec02) | **NOT ACCEPTED** | 36/36 = 100% | 16 music rows (+HR) | 7 of 16 |
| TV Eye (v_37476141178c) | **NOT ACCEPTED** | 15/15 = 100% | 10 music rows (+Richie's) | 4 hard (age), 5 soft (performers) |
| Crown Hill Theatre (v_e67827c3d5df) | **NOT ACCEPTED** | n/a (0 music events in window) | 2 of 2 | both rows are non-music |

---

## Baby's All Right: NOT ACCEPTED

**List:** 67 events in total. 41 fall in the window. Winter Jazzfest (Jan 16) is skipped on purpose, which leaves 40, the same as the CSV (40 rows). There are no misses and no extra rows.

**Non-music rows included (4):** "HR with Liza Banks and Rachel Coster" on Jan 17, Jan 31, Feb 14 and Feb 28. The poster says "A Comedy residency by Lizabanks Campagna & Rachel Coster", so these are comedy. Music events = 36, all present.

**Matched on every checked field (9):** Kingsland 1/2, Chicha Libre 1/15, Them & I 1/19, Or Best Offer 1/23 (late), Joshua Idehen 1/28 (late), Autumn Drive 2/6 ($21.22–26.39), Ista + Evolfo 2/6 (late), BIG SIS 2/13 (late), Lydia Loveless 2/25.

**Errors (page vs collector):**
1. **Sold-out rows lose the lineup (systematic).** Sold-out pages still show the Talent block, but the collector writes empty performers.
   - josh conway 1/14: page `Josh Conway`, collector empty.
   - Ruth B. 1/20: page `Ruth B.; Syd Hudson`, collector empty.
   - Seb Lowe 1/30: page `Seb Lowe`, collector empty.
   - Westwood, pryme! 2/18: page `Westwood; pryme!` (Talent "Westwood / pryme!"), collector empty.
   - The other sold-out rows I did not check (Temachii, Bleech 9:3, Star Moles, Hot Freaks 2/3, Dan Campbell) are likely affected too.
2. **Age on sold-out pages:**
   - josh conway 1/14: page Details says `18+`, collector `21+`. The collector seems to read the meta description, which says 21+.
   - Westwood 2/18: page `All ages`, collector empty.
3. **Veggi 2/27:**
   - Page shows Talent `Veggi` and Details `21+`. Collector performers and age are both empty.
   - The page says "Tickets are not available." with **no** waitlist, and the header shows only "Doors: 10:00PM |". The collector has `scheduled` with no price. That is defensible, but the status is unsure (off-sale or not yet on sale).
4. **DICE-redirect rows (La Reezy 1/27, Quail 2/19).** These event links redirect to DICE.
   - La Reezy: DICE shows only "Doors open 6:30 PM". Collector has start 18:30 and doors empty; it should be **doors 18:30, start null**. Age: page `18+ event`, collector empty.
   - Quail: DICE shows "Doors open 6:30 PM" and the poster says "Show: 7:30PM". Collector has start 18:30 and doors empty; it should be **doors 18:30, start 19:30**. Performers: page lineup `Quail P`, collector empty. Age: page `21+ event`, collector empty.
   - Prices ($26.27, the DICE all-in price) match.

**Notes:**
- BIG SIS: the header says "Show: 10:00PM" but Details says "Show @1030PM". The collector used the header (22:00), so I did not count it as an error.
- "Them & I": collector `allages` against page "All Ages" is normalisation only.
- The collector drops the "Baby's Presents:" prefix from titles. That is fine, because titles match the list page.

**Shows not on See Tickets:** none found. babysallright.com's calendar link goes to See Tickets. The DICE venue page lists only La Reezy and Quail in the window, and both are also on the See Tickets list. The nav's "Baby's Presents" DICE promoter page would not load.

---

## TV Eye: NOT ACCEPTED

**List:** 34 events in total. 16 fall in the window (8 on page 1, 8 on page 2), the same as the CSV (16 rows). There are no misses.

**Non-music row included (1):** "Richie's Reality Competition Game Show" (Jan 14, 20:00). It is a game-show web-series premiere. Music events = 15, all present.

**Matched on every checked field (5):** THE UNDERWORLD DANCE PARTY 1/2 (free/$0; DJs are named only in Details), Krill, Clifford 2/5, Teenage Wrist 2/27, and C86'd #26 1/28 and BOWIEMAS 1/8 apart from the performer issue below.

**Hard errors: age missed when it is only in the Details line.**
- Tørsö… 1/3: page `All Ages` ("Jan 3 | $15 | 7PM Doors | 8PM Music | All Ages"), collector empty.
- VENUS X, MIKEQ 1/14 (late): page `21+ TO ENTER`, collector empty.
- Thangorodrim… 1/29: page `21+` ("Jan 29 | 7PM Doors | $25 DOS | 21+"), collector empty. I confirmed this live.
- PÚBLICA… 2/13: page `21+` ("Feb 13 | 7PM | $20 ADV | $25 DOS | 21+"), collector empty.

The parse is inconsistent: Teenage Wrist "…| 21+" and Krill "$20 | 18+ |…" were picked up.

**Soft errors: performers empty when the lineup is only in the title or Details (no Talent block).**
- VENUS X 1/14: lineup Venus X, MikeQ.
- C86'd 1/28: lineup Alyvia, Wellness, Silk, Elegy For Lenore.
- Surprise Headliner 1/30: lineup Josephine Network, Kurt Baker & The 3 A.M's, Magic Puff.
- PÚBLICA 2/13: lineup PÚBLICA, Kanal Nula, Saturnism.
- BOWIEMAS 1/8: Details names 7 live acts.

**Notes:** BOWIEMAS header says "Show 7:00PM" but Details says "8PM Show". The collector used the header, so I did not count it as an error.

**Shows not on See Tickets:** none. tveyenyc.com/calendar is a See Tickets feed, and every link goes to wl.seetickets.us.

---

## Crown Hill Theatre: NOT ACCEPTED

**List:** 8 events in total, 5 in the window:
- MLK Service Social, 1/17: community social. Dropped by the collector, correctly.
- The NYC GrandSLAM, 2/4: story slam. Dropped, correctly.
- Pre-Valentine's Day Comedy Show, 2/13: comedy. Dropped, correctly.
- Satellite Distro Mini Tour – Lucky Lu & Public Access, 2/19.
- Satellite Distro Mini Tour – Every Heavy Thing & Cramps!, 2/20.

**Both collector rows are non-music.** The Satellite Distro events are **film double-feature screenings** presented by Murmrr.
- The Details schedule reads: "Doors 6:30 PM | Lucky Lu 7:30 PM | Public Access 9:30 PM | Post Screening Festivities". The ticket types are "1 Day Double Feature Pass" and "Weekend Festival 4 Movie Pass".
- The poster adds "+ LIVE PERFORMANCES" but names no performers.
- The venue has **0 music events** in the window, so recall is not applicable and the collector should output 0 rows.

**Field values** (correct apart from genre):
- Date, doors and start match: 2/19 doors 18:30, start 19:30; 2/20 doors 17:00, start 18:00. Performers are empty and age is null, as on the page.
- Price $25.36–44.37 matches the page. However, price_max comes from the multi-day "Weekend Festival 4 Movie Pass". By analogy with the Jazzfest-pass convention, price_max arguably should be $25.36.

**Fix suggestion:** add a film/screening exclusion, for example "Double Feature", "Screening", "Movie Pass", "Satellite Distro".
