# The Django (v_de0cae92a0f8) — acceptance, 2026-12-08, checker-2

Collector `v_de0cae92a0f8` (bespoke `django`: /events/ list + event pages). Verdict: **failed**
(ticket 0/30 — Resy reservation links stored as ticket links; performers 29/30). Config status unchanged.

## Stability
Runs 48000371726 vs 48001603854: 73/73 future slots identical, no field changed.

## Recall (live rendered /events/, built-in browser)
The list runs from today to month end (Dec 1–7 not listed, not checkable; the two Dec 7 April Varner rows from the
run are outside what the page shows now). "8:45PM|10:15PM / 11:30PM" = one slot per time. "Closed for a private
event" / "Closed for Christmas (Eve)" cards are not events. December slots Dec 8–31: 73. Captured 73/73 (titles,
dates and times identical; 12:15 AM sets are dated to the night, e.g. Freddy DeBoe Fri Dec 11 → 2026-12-11 00:15).

## Field precision (30 random latest-run rows, seed 7; 26 event pages read in the browser)
- date/time 30/30
- price 30/30 (no price on the site)
- performers **29/30**
- ticket **0/30**
- name 30/30

### Ticket (all 30)
Every row's `ticket_url` is the Resy table-reservation link (`resy.com/cities/ny/the-django?date=…&seats=2`, the
page's "Reserve" button). The Django sells no tickets for these sets; a reservation link is not a ticket link (same
rule as Five Spot's "RESV."), so ticket should be empty. Fix: move the Resy link to extras (e.g. `reservation_url`)
and leave ticket_url empty; keep a link only where it sells a ticket (the two NYE rows point to Resy *event* pages
`/events/nye-2027-…`, which look like prepaid tickets — not in the sample, not judged).

### Performers miss
| date | show | live lineup | ours |
|---|---|---|---|
| 2026-12-16 20:45 | Brent Canter Quartet | Brent Canter - Guitar / Christian Li - Keyboards / Noah Garabedian - Bass / **Ross Pederson -Drums** | first three only |

The "Name - Instrument" split needs a space after the hyphen; "Ross Pederson -Drums" is dropped (both Brent Canter
rows). Fix: allow `\s*-\s*`.

Correctly empty: The New York Flamenco All-Stars (names only in prose), June Cavlan, A.C.E., Mike DiRubbo,
Hacha y Machete, Itai Kriss, Fima Ephron (no Lineup block). "Johnny King" (Jonny King Trio) is as the lineup spells it.
