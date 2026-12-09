Previous verdicts: 2026-12-08 checker-1 failed all three rooms (no-cover not free; "TBA" kept); 2026-12-09 checker-2: Smalls failed (price 28/30: afternoon jams), Mezzrow accepted, Jazzcultural accepted; checker-3: Smalls failed (price 27/30: ticketed Fri/Sat 11:55 PM sets stored as free).

# SmallsLIVE collector (v_1e5d1aaec4a2) — Smalls room re-check, checker-4

Only the Smalls room (v_1e5d1aaec4a2) was judged; Mezzrow (v_d4aa008dacfb) and Jazzcultural (v_6f7aaaaff6e6) were
already accepted. Verdict: **Smalls accepted** — all three rooms are now accepted, config `status: accepted`.

Nothing under /search/ was fetched: recall used the rendered homepage, field checks used /events/<id>-<slug>/ pages.

## Stability
Runs 48203903676 vs 48205716916: 330/330 future slots identical, no field changed. Stable.

## Recall (homepage "UPCOMING SHOWS", rendered)
Smalls slots shown Dec 8–22 ("A & B" = two slots): 79. The Dec 8 6:00/7:30 PM sets had already started when the run
fetched (20:44 ET) and are correctly out of window. Remaining 77: captured 77/77, titles identical. Wilson (0.952, 1).

## Field precision (30 random latest-run Smalls rows dated Dec 8+, seed 7; 27 event pages read)
date/time 30/30, price 30/30, performers 30/30 (names and order), ticket 30/30 (each id equals that set's
TicketWeb button), name 30/30. Wilson (0.886, 1).

Previously failing rows, now right: Anthony Wonsey Dec 11, Chris Beck Dec 18, Saul Rubin Dec 25 (23:55, ticketed,
"open jam … following the 12am set … no cover" subtitle) have price empty; the event page shows no price. In the run
the Dec 12, 19, 26 ticketed 23:55 sets are empty too. Afternoon jam (David Sandman Dec 12) stays "No cover"/free;
"NO COVER CHARGE FOR MUSICIANS." late jams (Kyle Colina Dec 15/29, Carlos Abadie Dec 9/23, Jason Clotter Dec 8)
stay empty.

Not counted: Sunday 23:55 jams without tickets (Andrew Kushnir Dec 13, Jeff McGregor Dec 20, Panas Athanatos Dec 27)
are free — no ticket sold, defensible. "TBA / Tenor Sax" still dropped for George Burton (correct).
