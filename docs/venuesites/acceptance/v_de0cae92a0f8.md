Previous verdict: 2026-12-08 checker-2 failed (ticket 0/30: Resy reservation links as ticket_url; performers 29/30: "Ross Pederson -Drums").

# The Django (v_de0cae92a0f8) — re-check after fix, 2026-12-09, checker-2

Collector `v_de0cae92a0f8` (bespoke `django`, contract v1.1). Verdict: **accepted**.

## Stability (post-fix runs only)
Runs 48005258543 vs 48194122686: 73/73 future slots identical. Changed: Veronica Leahy Quartet Dec 21 19:00/20:45
performers (Anna Abondolo / David Rourke → Devon Gates / Emmanuel Michael); the event page now lists
"Devon Gates - Bass / Emmanuel Michael - Guitar" — site edit. Stable.

## Recall (live rendered /events/, built-in browser)
Dec 9–31 on the list: 75 times, of which 5 belong to "Closed for a private event" / "Closed for Christmas (Eve)"
cards → 70 slots. Captured 70/70 (Dec 9+ rows of the latest run).

## Field precision (fresh 30-row sample of run 48194122686, seed 7; 25 event pages read)
- date/time 30/30 (12:15 AM sets dated to the night)
- price 30/30 (no price on the site)
- performers 30/30 (Lineup blocks in order; Flamenco All-Stars, June Cavlan, Mike DiRubbo, Fima Ephron have no
  Lineup → empty)
- ticket 30/30 — ticket_url empty on every row; the only purchase-type link on the pages is Resy "Reserve" (table
  reservation), now kept as extras.reservation_url (contract v1.1)
- name 30/30

Previously failed fields: ticket fixed (0 rows with a ticket_url in the run); Brent Canter Dec 16 now has Ross
Pederson ("-Drums" without a space).

Not counted (outside the sample): NYE Dec 31 22:00 lineup lists 7 names; ours has 6 — "Michael Maliakel (Aladdin,
The Great Gatsby) - Vocals" is missing and "Olivia Donalson (Aladdin, SIX)" keeps the credit parenthesis in the name.
Strip "(…)" credits from names and keep reading to the end of the block.
