# The Wolfhound (v_15831daefe7d) — checker cfg-batch-bq, 2026-12-21

## Pages read
- https://www.wolfhoundnyc.com/calendar — WebFetch (Squarespace list, categories shown)
- Event pages via WebFetch: /calendar/2027/1/16/strangely-enough, /calendar/2027/02/06/believe-in-ghost, /calendar/2027/2/18/trad-week-thursday-stage, /calendar/2027/2/20/trad-week-saturday-stage-show-2; descriptions of Industry NYE, Golden Globes Watch Party, Split the G Tournament, Karaoke Fridays from the list.

## Own list (window)
Live Music category:
- Jan 16 Strangely Enough 9:00 PM
- Feb 6 Believe In Ghost! 9:00 PM
- Feb 15 Trad Week Monday Session 7:00 PM; Monday Late Night Session 11:00 PM
- Feb 16 Tuesday Session 7:00 PM; Tuesday Late Night Session 11:00 PM
- Feb 17 Wednesday Session 7:00 PM; Wednesday Late Night Session 11:00 PM
- Feb 18 Thursday Stage Show 8:00 PM; Thursday Late Night Session 11:00 PM
- Feb 19 Friday Afternoon Session 4:00 PM; Friday Stage Show 1 7:00 PM; Friday Stage Show 2 10:30 PM
- Feb 20 Saturday Brunch Session 2:00 PM; Saturday Stage Show 1 7:00 PM; Saturday Stage Show 2 10:30 PM (page: "to Sun Feb 21 2:00 PM" — site typo for 2:00 AM)
- Feb 21 Sunday Brunch Session 2:00 PM; Sunday Stage Show 1 6:00 PM; Sunday Stage Show 2 9:30 PM
(19 listings.) Umbrella "Wolfhound Trad Week 2027" (Feb 15–21) dropped by design — fine, its sessions are listed separately.
Not music: Industry NYE (Jan 3, DJ Jay Defiance + flash tattoos), Golden Globes Watch Party w/ Trivia, Split the G Tournament, Trivia Winter Season Begins, Karaoke Fridays (Feb 26).

## Recall
19/19

## Field precision
Over the 20 emitted rows:
- date_time 19/20 — DEFECT: extra row 2027-02-21 22:30 "Trad Week Saturday Stage Show 2" (event_url .../2027/2/20/trad-week-saturday-stage-show-2). The page lists this show once, Sat Feb 20 10:30 PM; the site's end time "Sun Feb 21 2:00 PM" (a typo for 2 AM) made the collector spread it onto a second night. On the map this would show a phantom Sunday 10:30 PM show next to the real Sunday Stage Show 2 at 9:30 PM.
- name 20/20 (titles match; the phantom row reuses the real title)
- performers 20/20 (empty; no lineup field — "Lineup to be announced")
- price 20/20 (blank; none stated)
- ticket 20/20 (blank; pages have only calendar links)
- Extra rows: 1 (above).
Suggested fix: don't spread a listing onto later nights when its end is less than 24 hours after its start (treat as one overnight show); keep spreading only for genuine multi-day runs.

## Stability
Runs 50740565056 and 50741237135 — identical.

## Verdict: failed (one phantom row: 2027-02-21 22:30 copy of Trad Week Saturday Stage Show 2)

## Re-check 2026-12-21 (runs 50788413213 / 50788952909)
Data: run 50788952909, in_window rows. Runs 50788413213 and 50788952909 compared by script — identical in every field (19 rows each).
Pages read (WebFetch): /calendar list; /calendar/2027/2/20/trad-week-saturday-stage-show-2.

Diff against the earlier checked run 50741237135: the phantom row 2027-02-21 22:30 "Trad Week Saturday Stage Show 2" is gone; the Feb 20 22:30 row's source_event_id lost its "@2027-02-20" suffix, "nights": 2 dropped from extras, and end_local is now 14:00. Nothing else changed.

Named defect:
- Phantom 2027-02-21 22:30 Saturday Stage Show 2 — GONE. FIXED.
- 2027-02-20 22:30 Trad Week Saturday Stage Show 2 — present (page: Sat Feb 20 10:30 PM).
- 2027-02-21 21:30 Trad Week Sunday Stage Show 2 — present (page: Sun Feb 21 9:30 PM – Mon 1:00 AM).
- Calendar list shows no listing starting Sun Feb 21 10:30 PM.
Row count: 19.

Spot-checks: 2027-01-16 Strangely Enough 21:00 (page 9:00 PM), 2027-02-19 Friday Stage Show 2 22:30 (page 10:30 PM), 2027-02-21 Sunday Stage Show 1 18:00 (page 6:00 PM) — all right; performers, price and ticket blank as on the pages.
Minor note (end time isn't scored): Saturday Stage Show 2 end_local 14:00 copies the site's typo ("Sun Feb 21 2:00 PM", read as 2 AM). Harmless unless something later shows end times.

## Recall
19/19

## Field precision
- date_time 19/19; name 19/19; performers 19/19; price 19/19; ticket 19/19
- Extra rows: none

Verdict: accepted
