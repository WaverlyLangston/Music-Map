Previous verdict: 2026-12-08 checker-2 failed (performers 28/30: "Name – Instrument 12/4 & 12/5" lineup of Cindy Blackman Santana not parsed).

# Blue Note (v_64cc5ea0aaab) — re-check after fix, 2026-12-09, checker-2

Collector `v_64cc5ea0aaab` (bespoke `bluenote`). Verdict: **accepted** on the rows judged (Dec 9 onward), with one
open defect below.

## Stability (post-fix runs only)
Runs 48006195159 vs 48194122686: 64/64 future slots identical, no field changed.

## Recall (live rendered month calendar, built-in browser)
Dec 9–31: 62 sets. Captured 62/62 (dates and times identical).

## Field precision (30-row sample of run 48194122686, seed 7)
The sample is the same 30 slots as yesterday; 5 are Dec 2–8 (past) and are left out as instructed, so 25 were judged.
- date/time 25/25
- price 25/25 (no ticket price; $20 minimum in extras)
- performers 25/25 (Botti lineup with per-night qualifiers; Gospel Choir / Mach-Hommy have no lineup → empty)
- ticket 25/25 (per-set TicketWeb ids, unchanged since all 44 Botti sets were compared on the page yesterday)
- name 25/25

## Open defect: the v2 lineup fix does not reach the page it was written for
Cindy Blackman Santana (Dec 4–6, 6 rows) still has empty performers in the post-fix runs. The live event page is
still up and its description is one `<p>` per line:
`<p>Aurelien Budynek – Guitar</p><p>Marc Cary – Keyboards</p><p>Benny Rietveld- Bass</p><p>Emilio Modeste – Saxophone 12/4 & 12/5</p>…`
`lineup()` reads only the first `<p>` of `.event-description`, so the new `Name – Instrument` matcher only ever
sees one line (it needs ≥ 2). No Dec 9+ event uses this form, so the judged rows are unaffected. A future event laid
out like this will come out empty. Fix: collect lines across consecutive `<p>` elements (or the whole description),
not just the first paragraph.
