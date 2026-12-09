Previous verdicts: 2026-12-08 checker-1 failed all three rooms (no-cover not free; "TBA" kept); 2026-12-09 checker-2: Smalls failed (price 28/30: afternoon jams), Mezzrow accepted, Jazzcultural accepted.

# SmallsLIVE collector (v_1e5d1aaec4a2) — Smalls room re-check after fix 0b2f05b, checker-3

Only the Smalls room (v_1e5d1aaec4a2) was judged; Mezzrow (v_d4aa008dacfb) and Jazzcultural (v_6f7aaaaff6e6) stay
accepted — no Mezzrow/Jazzcultural price changed between 48194122686 and 48200185274. Verdict: **Smalls failed**
(price 27/30). Config status unchanged.

Nothing under /search/ was fetched: recall used the rendered homepage, field checks used /events/<id>-<slug>/ pages.

## Stability
Runs 48198315226 vs 48200185274: 330/330 future slots identical, no field changed. Stable.

## Recall (homepage "UPCOMING SHOWS", rendered)
The page renders Dec 8–22 before "Click for more". Smalls slots Dec 9–22 ("A & B" = two slots): 74, same per-day
counts and titles as the latest run. Captured 74/74.

## Field precision (30 random latest-run Smalls rows dated Dec 9+, seed 7; 27 event pages read)
- date/time 30/30, performers 30/30 ("TBA / Tenor Sax" still dropped for George Burton), ticket 30/30 (each id equals
  that set's TicketWeb button), name 30/30
- price **27/30**

### Fixed
Afternoon jams "NO COVER CHARGE. ALL MUSICIANS WELCOME TO PLAY." are now "No cover"/free: David Sandman Dec 12 14:00,
Ryo Sasaki Dec 20 14:00 (all afternoon jams in the run changed). "NO COVER CHARGE FOR MUSICIANS." late jams (Carlos
Abadie Dec 9/23, Kyle Colina Dec 15/29) correctly stay empty.

### New defect (regression from the same fix)
The Friday/Saturday 11:55 PM ticketed sets carry the subtitle "OPEN JAM SESSION FOLLOWING THE 12AM SET. ALL MUSICIANS
ARE WELCOME TO PLAY. NO COVER CHARGE." and have an "11:55 PM TICKETS" button; the TicketWeb page for Anthony Wonsey
Dec 11 sells the set at $40 (+$3.70 fees). We now store price_raw "No cover", price 0 (free). Wrong in the sample:
Anthony Wonsey Dec 11, Chris Beck Dec 18, Saul Rubin Dec 25 (23:55). Same in the run for Dec 12, 19, 26, Jan 1/2
(Ken Fowser) and past Dec 4/5, Nov 28. Before the fix these were empty (correct, since the event page shows no price).
Fix: the no-cover there is for the jam *following* the set — ignore "no cover" when the sentence is about a jam
"following the … set", or when the set has a ticket link.

Not counted: Sunday 23:55 jams without tickets (Andrew Kushnir Dec 13: "NO COVER CHARGE. ALL MUSICIANS WELCOME TO
PLAY." plus the following-jam line; Jeff McGregor Dec 20: only the following-jam line) are now free too — no ticket
is sold, so free is defensible, but Jeff McGregor's case rests on the same "following" sentence.
