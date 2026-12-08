# Berlin (v_7e8fd644e2bf) — acceptance, 2026-12-08, checker-2

Collector `v_7e8fd644e2bf` (tw_wp, berlin.nyc/calendar). Verdict: **accepted**.

## Stability
Runs 48000371726 vs 48001603854: 18/18 future slots identical, no field changed.

## Recall (live rendered https://berlin.nyc/calendar/ month grid, built-in browser)
The grid shows Dec 8–31 (past days empty; Dec 1–7 not checkable). 19 events, one dialog each (title, "with" list,
doors, price). Captured 19/19 (Dec 12 has three: Holidaze matinee, Drew Eckmann, Rocky Horror).

## Field precision (all 20 latest-run rows incl. Dec 7; every event page read)
- date/time 20/20 (event page "Tue, Dec 8 @ 6:30 PM (Doors: 6:00 PM)" → start / doors)
- price 20/20 (e.g. "$25.93 - $42.71", NYE "$84.10"; Jaren "$0.00" → free, as shown)
- performers 20/20 (the plugin's "with …" artist list, in order; Mel and the Tall Boys lists 3 of the 4 acts in its
  title and ours mirrors the list)
- ticket 20/20 (TicketWeb id per event equals the page's Buy Tickets / Sales Ended link)
- name 20/20

Note (not counted): Jaren's "$0.00" may be a free RSVP ticket; nothing on the page says otherwise.
