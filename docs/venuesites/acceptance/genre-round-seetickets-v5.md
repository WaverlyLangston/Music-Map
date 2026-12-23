# See Tickets collectors — v5 re-check (genre round)

Re-checked 2026-12-23 ~14:20Z against my earlier See Tickets list builds and field samples (pages read 13:00–13:45Z). One page was re-read live: TV Eye 1/30. Conventions supplied by the coordinator for v5:
- Venue-owner rule: when a DICE page shows only doors, start = doors.
- The 4 "HR with Liza Banks and Rachel Coster" rows are comedy. The See Tickets page doesn't state a genre; this is the coordinator's classification, not something I verified.
- Lineups that appear only as free text in the Details block are a known gap, not an error.

## Baby's All Right — v_ec7b560dec02 (collector_output_v5.csv, 36 rows) — ACCEPTED
- **Recall: 36/36 music events = 100%.** That is 41 listed in the window, minus Winter Jazzfest (skipped by convention) and the 4 HR comedy rows. Every v5 row matches a listed event; the only rows removed since v1 are the 4 HR rows. La Reezy and Quail now point to their DICE event URLs.
- Re-scored the 16 music rows from my sample (the 17th, HR 1/17, is now non-music and correctly absent). **16/16 match on every field** (date, title, start, doors, performers, price_min/max, age, status).
  - Fixed since v1: lineups on sold-out and no-sale rows (josh conway, Ruth B.; Syd Hudson, Hot Freaks, Westwood; pryme!, Veggi). Age: josh conway 18+, Westwood all ages, Veggi 21+. DICE rows: La Reezy 18:30/18:30, 18+; Quail 18:30/18:30, 21+, Quail P.
- Remaining errors: none.
- Unsure (unchanged, not scored): BIG SIS header says show 10:00 PM, Details say 10:30 PM; collector 22:00 follows the header.

## TV Eye — v_37476141178c (collector_output_v5.csv, 15 rows) — ACCEPTED
- **Recall: 15/15 music events = 100%.** The game show (1/14, Richie's Reality Competition Game Show) is now dropped. No other changes to the row set.
- Re-scored the 11 music rows from my sample: **11/11 match on all scored fields.**
  - Fixed since v1: age on Tørsö (all ages), VENUS X (21+), Thangorodrim (21+), PÚBLICA (21+). Lineups: VENUS X; MIKEQ, C86'd #26 (Alyvia; Wellness; Silk; Elegy For Lenore), PÚBLICA; KANAL NULA; SATURNISM, Surprise Headliner (Josephine Network; Kurt Baker & The 3).
- **1/30 "Surprise Headliner…" title:** the live page's own title and header read "Surprise Headliner + Josephine Network + Kurt Baker & The 3". See Tickets itself truncates the name. The collector's title is exactly what the page shows, so it is not an error. The full band name "Kurt Baker & The 3 A.M's" and the 4th act "Magic Puff" appear only in the Details text, and the page has no Talent section. That puts it in the known details-only gap. Side effect: the performer is stored as "Kurt Baker & The 3".
- Gaps (details-only lineups, not scored): Underworld DJs (Sean Templar, Matt V-Christ, Erik Aengel); BOWIEMAS lineup (Michael T, Leah Hennessy, Scout Gillett, Oceanator, Girl Puppy, Frankie Sunswept, 12090 AD + DJs); 1/30 "The 3 A.M's" and Magic Puff.
- Unsure (not scored): BOWIEMAS header says show 7 PM, Details say 8 PM (collector 19:00). Underworld GA is $0.00, but Details say $5 after midnight.
- Remaining errors: none.

## Crown Hill Theatre — v_e67827c3d5df — ACCEPTED (per coordinator, v5 outputs 0 rows)
- The window has no music events on See Tickets (social, story slam, comedy, 2 film double features). 0 rows is correct. I did not receive a v5 output file to inspect.

## Sample files
The two `sample.yaml` files no longer hold what I wrote at 13:26–13:40Z. Someone replaced them with a different version: it lists events I never checked (Chicha Libre, Seb Lowe, Ista + Evolfo), cites tveyenyc.com, and gives Quail start 19:30 and La Reezy start null, which contradicts the owner rule. Since I don't know who wrote it, I left it untouched (copies at /tmp/babys_sample_found.yaml and /tmp/tveye_sample_found.yaml). My updated v5 samples are in `sample_checker_v5.yaml` in each venue folder.
