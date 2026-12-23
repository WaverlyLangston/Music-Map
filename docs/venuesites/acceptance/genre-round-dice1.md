# DICE acceptance check, round 1 (genre round): checker agent

Pages read 2026-12-22/23 (UTC). Window: January 1 to February 28, 2027. I did not edit any repo code or configs. Samples are in `/home/claude/check/<venue_id>/sample.yaml`.

## 1. Cloud-browser finding (this decides how DICE venues get checked)

- **dice.fm venue pages and event pages open fully in the cloud browser.** There was no bot check, no block and no sign-in wall on about 45 page loads. One cookie banner appeared and I closed it with "Cookie settings → Deny all".
- The venue page lists events in a grid. A **"Load more"** button appears once a venue has more than about 30 upcoming events, and clicking it works.
- Event pages show: title, date (no time), ticket tiers with the all-in price ("The price you'll pay. No surprises later."), **"Doors open H:MM" only** (no separate start time), a Lineup list (long lists sit behind "Show more"), an age line ("This is a 21+ event"), and "Wait list" / "Join wait list" when an event is sold out. "On sale in N hours" appears for events not yet on sale.
- **WebFetch does not work for DICE** (`client_error`). **curl from the sandbox is refused by the proxy** (dice.fm is not an allowed host). So the cloud browser is the only route that works. One catch: every page load returns a full accessibility snapshot of about 8k tokens, so checks should open few event pages per venue.

## 2. Verdicts

Recall counts music events listed on the DICE venue page for January–February. Field checks are based on event pages I opened, plus venue-listing values (date, title, price, URL) for every row.

| Venue | id | Verdict | Recall | Event pages read (in collector) | Field errors |
|---|---|---|---|---|---|
| SILO Brooklyn | v_f58ae78c050f | **accepted*** | 21/21 | 6 | free ×3 (convention), "From" max ×2 (minor) |
| Knockdown Center | v_d342460d09d7 | **failed** (recall) | 13/14 (92.9%) | 4 | lineup order ×1 |
| Xanadu | v_90013d986e92 | **failed** (recall) | 12/44 (27%) | 0 (listing only) | none in the 12 rows' listing values |
| C'mon Everybody | v_32942cf30a23 | **accepted*** | 5/5 music (+1 non-music extra) | 2 | free ×1 (convention); start unverifiable ×1 |
| ArtSpace (Public Hotel) | v_95f8473d7612 | **accepted** | 16/16 | 2 | "From" max (minor) |
| Nebula | v_66134220e205 | **accepted** | 5/5 (+2 rows not on venue page) | 1 | none |
| Paramount Times Sq (Generator) | v_02b2a753826d | **accepted** | 2/2 | 2 | none |
| Paragon | v_6b9222332dac | **accepted** | 6/6 | 1 | none |
| Empire Stage | v_f4f7e49f9b90 | **accepted** | 1/1 | 1 | none |
| Marquee New York | v_7f8626e95542 | **accepted** | 16/16 | 1 | none |
| Somewhere Nowhere | v_f083a72427a5 | **failed** (recall) | 20/25 (80%) | 1 | lineup order ×1; free ×4 (convention, listing) |
| The Gin Mill (added) | v_fb1fe71d8058 | **accepted** | 4/4 | 1 | none |
| Desert 5 Spot (added) | v_eb9d9a2a05fc | **accepted (but flag: all non-music)** | 16/16 | 1 | none |

\* "Accepted" stands only if the coordinator keeps the existing **free-ticket convention** (§3, item C). If DICE's "Free" label must become `free=true`, these venues have field errors on free rows.

**Sample size caveat.** Every page load cost about 8k tokens, so for most venues I opened fewer than 6 event pages. Every row's date, title, price and ticket URL was still compared against the venue listing. The fields that only appear on event pages (doors, lineup, age, sold-out status) were read on 1–6 pages per venue, 26 pages in total. All of those fields matched except for the errors listed below.

## 3. Errors (page value vs collector value)

### Systemic (code-level; applies to all DICE venues)
- **A. 30-event cap on the venue list.** The collector reads only the first 30 events from the venue page's `__NEXT_DATA__`. It logs "list cut at 30" but does not follow "Load more". This causes both large recall failures:
  - **Xanadu**: the collector stops at Jan 10. The page lists 53 January–February events. 9 of them are "Skaterobics" instructional classes, which I counted as non-music, leaving 44. Examples of missing events: Sugarhill Records Reunion Tour ft. The Sugarhill Gang, Kool Moe Dee & The Furious Five (Feb 11, From $32.71), Vinyl Nights with Landmark (Jan 23), 90s Pajama Jam (Jan 16), MLK Sunday Skate w DJ Big Bob (Jan 17), and every Wednesday on Wheels / Day Disco / Afterglow after Jan 10. Two events inside Jan 1–10 are also missing, probably because of the DICE-tag filter: "Wednesday on Wheels ft DJ Arson" (Jan 6, $18.54) and "Adult Open Skate" (Jan 7, $18.54).
  - **Somewhere Nowhere**: the collector stops at Jan 27. Missing: TBA (Jan 29, From $39.84), Suave Saturdays (Jan 30), Haus of Joon: TBA (Jan 30), Loco Carnaval: TBA (Jan 31), Vidojean (Feb 13, From $39.84).
- **B. Lineup order is not the order the page shows.** When DICE flags headliners, the collector lists the other acts in reverse.
  - Knockdown, AKUMANDRA Jan 29: page shows Colyn (Headliner), Sainte Vie (Headliner), **Mateo, Eli**. Collector has Colyn; Sainte Vie; **Eli; Mateo**.
  - Somewhere Nowhere, Gotham Jazz Jan 6 (and the same weekly series): page shows **The Hot Toddies, Swing DJ**. Collector has **Swing DJ (headliner); The Hot Toddies (support)**. "Swing DJ" is also a generic, unlinked placeholder, not a named act.
  - DVS1 Friday and DJ Slugo (Paragon) matched the page order exactly.
- **C. Free tickets (a convention decision, not a bug).** The page shows "Free w/ RSVP — Free" or "RSVP — Free". The collector leaves `free` and the price empty, which is a deliberate v6 rule (checker pd1). Affected rows:
  - SILO: Lounge Sessions Jan 7, Techno Thursday Jan 14, SILO Four Year Anniversary Feb 5 (listing shows "Free").
  - C'mon: KISS KISS Jan 1 (listing shows "Free").
  - Somewhere Nowhere: Gotham Jazz Jan 6/13/20/27.
  - "From free" rows (SILO VHS Jan 8, CYNQ Jan 15) are ambiguous; leaving them empty seems right.
  - My samples record `free: true` where the page says "Free", following SAMPLE_FORMAT. The coordinator needs to decide which rule wins.
- **D. Start time.** DICE pages show only "Doors open". The collector puts the same time in both `start` and `doors`. My samples leave out `starts`, so it is not scored, and record `doors`. Every DICE row would fail if `start` must be blank when no start time is shown. Exception: C'mon HEADFIRST has start 20:00 and doors 19:30. The 20:00 presumably comes from the description behind "Read more", which I did not expand, so I marked it unsure.
- **E. "From $X" prices** are stored as min = max = X. The page gives only the lowest tier, so max should be empty. This is minor. Examples: SILO The Drop ($12.47), YDG ($43.78), ArtSpace Satin Jackets ($30).

### Venue-specific
- **Knockdown**: missing "Horse Meat Disco New York February" (Feb 13, $49.44, doors 22:00, 21+, event 6b2532b52e76d8000145918a). The page says it is "On sale in 16 hours (Wed Dec 23, 5:00 PM UTC)". The collector's fetch (17:07Z Dec 22) saw 26 events; the page now shows 27. Most likely it was not listed yet when the collector ran. **Re-run, and recheck only this event.** Every other Knockdown field matched (Anna Von Hausswolff 18+, OMAR+ sold out, DVS1 lineup of 9).
- **Nebula**: the collector has Rich DietZ (Jan 22) and Gianni Blu (Jan 29), but the venue page does not list them (page shows 10 events; the run saw 12). Rich DietZ's event page is live and on sale (GA Tier 1 $27.56, doors 23:00, lineup Rich Dietz, 21+), so that row is correct. I did not open Gianni Blu. Not counted as errors.
- **C'mon Everybody**: the 10 events left out are drag, burlesque, games, awards or comedy nights, consistent with the DICE-tag non-music filter: FANG CLUB, FREAK OF THE WEEK ×5, The Anne Awards, Crystal Sword Games: SWORDPLAY, Frolic Burlesque, and Indoctrination Tour 2 (I judged that one non-music, but it is unsure). The collector does include HEADFIRST SLIDE INTO A DRAG SHOW (a drag tribute performing a Fall Out Boy album); I marked it non-music/unsure and did not count it as an error.
- **Somewhere Nowhere**: the comedy nights "SOMEWHERE FUNNY, NOWHERE SERIOUS!" (Jan 14/15/21/22/28) are correctly left out as non-music.
- **Desert 5 Spot**: all 16 rows (BUCKAROO "Line Dancing Basics", BUCK WILD line dancing, every Sunday Jan 3 – Feb 21) match the page, but they are line-dance lessons/socials, not music events. Decide whether to keep this venue.
- **SILO**: "New Year's Afters: Melé" is dated Fri Jan 1, but doors are 4:00 AM, so it belongs to the night of Dec 31. Leaving it out is correct.

## 4. Quick test: DICE pages where the collector found no events
- **Le Bain** (dice.fm/venue/le-bain-39d8, v_d8b5ed86cf7a): the page shows no events, only "Follow this venue to find out when they have events on DICE." The collector's zero is **correct**.
- **Nexo** (dice.fm/venue/nexo-yo3xv, v_9df225e3bf19, titled "NEXO", Long Island City): same empty state. **Correct.**

## 5. Recommended fixes (for the collector owner; I changed nothing)
1. Paginate the DICE venue list until the last event is past the window end, so the "list cut at 30" error triggers a fetch instead of just a log line. This fixes Xanadu and Somewhere Nowhere.
2. Keep the lineup in the order the page displays it, with flagged headliners first. Do not reverse the rest. Consider dropping generic placeholders such as "Swing DJ".
3. Decide the free-RSVP and start=doors conventions centrally, then align the scorer or the collector.
4. Store max as empty when the page price is "From $X".
5. Re-run Knockdown, then recheck Horse Meat Disco only.
