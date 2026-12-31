# Acceptance check, round 2 (2026-12-31, after fixes)

Waverly: "Fix and recheck all fields". Fixes in commits 51d2ea0 and the KEYED UP!/Kissa follow-up. Runs 9-11
(52990762014, 52990799752, 52991998648): every source identical between runs (slots and titles). Fresh checkers,
new random samples (seed 11), every field checked, one browser user at a time. No bot checks or sign-ins.
Standard: recall >= 98%, every field >= 97%.

| Source | Verdict | Recall | Field that fails | What is wrong |
|---|---|---|---|---|
| Radegast Hall | failed by one | 32/32 | performers 26/27 | NYE DJs named only in the popup text |
| Kissa Kissa | failed by one | 30/30 | ticket 28/30 | sold-out NYE seatings lack their Toast links |
| The Green Room 42 | failed | 47/47 | performers 26/30 | act named in the header line or as the title |
| KEYED UP! | failed | 17/17 | performers 14/17 | sidemen named in page prose (Ben Freidkin, Linda Lorenzo Duo, Trample Man trio) |
| Folk Music Society | failed | 59/61 | performers 24/30, venue 26/30, title 28/30, price 29/30 | leaders in titles, venue names left blank, a p.1 misprint duplicate, $12 low donation, winter Gowanus jam (Jan 20) dropped |
| jazz.report | failed | 37/37 (round-1 blind list, re-matched) | performers 16/30, price 26/30 | source lacks sidemen for Smalls, Mezzrow, Birdland Theater and others; Smoke tiers; one Viewcy 404 |

Everything passes on dates, times, titles and rooms. Performers is the field that fails almost everywhere.
Round 1 for comparison: ../README.md. Barzakh (accepted in round 1) was not rechecked.
