# SmallsLIVE collector (v_1e5d1aaec4a2) — rooms Smalls / Mezzrow / Jazzcultural — acceptance, 2026-12-08, checker-1

Collector `v_1e5d1aaec4a2` covers three venues; each room judged as its own venue (rows in acceptance.csv for
v_1e5d1aaec4a2 Smalls, v_d4aa008dacfb Mezzrow, v_6f7aaaaff6e6 Jazzcultural). Verdict: **failed for all three rooms**
(price; Smalls also performers). Config status unchanged.

Nothing under /search/ was fetched by me: recall used the rendered homepage only (the "Click for more" pagination
was not clicked), field checks used /events/<id>/ pages.

## Stability
Runs 47921040625 vs 47958986030: 337/337 future slots identical. Changed fields, checked live:
- title, Smalls Dec 18/19 18:00/19:30: "Roberta Piket & Billy Mintz Quintet" → "Roberta Piket Quintet"; the event
  page and homepage now say "Roberta Piket Quintet" — site edit.
- ticket_url, Mezzrow Dec 24 18:00/19:30: TicketWeb links appeared — site added tickets.
- performers (7 slots), e.g. Smalls Dec 29 Tobias Meinhart: bass now Joe Martin on the event page — site edit.
Stable.

## Recall (homepage "UPCOMING SHOWS" list, rendered in the built-in browser)
The page renders Dec 8–22 (15 full days, all three rooms) before pagination; Dec 23–31 sit behind "Click for more"
(paginated through the robots-disallowed search endpoint) and were **not checked** for recall. Dec 1–7 past.
"A & B" set lines = two slots; "From X - Y" = one slot. The 214 live slots (date, room, start) Dec 8–22 are
identical to the latest run's 214 (SHA-256 of the sorted key lists match):
- Smalls 79/79, Mezzrow 73/73, Jazzcultural 62/62.

## Field precision (30 random latest-run rows per room, Dec 8–31, seed 7; 84 event pages read)
| field | Smalls | Mezzrow | Jazzcultural |
|---|---|---|---|
| date/time | 30/30 | 30/30 | 30/30 |
| price | **29/30** | **25/30** | **25/30** |
| performers | **27/30** | 30/30 | 30/30 |
| ticket | 30/30 | 30/30 | 30/30 |
| name | 30/30 | 30/30 | 30/30 |

Tickets: every sampled set's TicketWeb id equals the per-set button on the event page ("7:00 PM TICKETS", …).
Performers: `.event-band` "Name / Instrument" list, names and order match (Ralph Alessi on the Ehrlich 7:30 set
is listed in the band, correct).

### Price misses — the event page says no cover / no music charge for the audience; ours empty, free unset
- Mezzrow: VINYL AFTER HOURS Dec 8, 9, 10, 14, 17 23:30 — subtitle "NO COVER CHARGE." (all 18 Vinyl rows in the run
  have free = None).
- Jazzcultural: In the Cafe with Vanisha Gould Dec 8, Dec 22 16:00; In the Cafe with Steve Nelson Dec 9, 16, 23
  16:00 — subtitle "no music charge".
- Smalls: Jam Session Hosted By Andrew Kushnir Dec 13 23:55 — "NO COVER CHARGE. ALL MUSICIANS WELCOME TO PLAY."
  (Other jams say "NO COVER CHARGE FOR MUSICIANS." — musicians only, empty is right.)
Fix: map the event subtitle "no cover charge" / "no music charge" (not "... for musicians") to free = True and
price_raw.

### Performers misses (Smalls)
"TBA / Tenor Sax" is kept as a performer named "TBA": Carlos Abadie Quintet Dec 24 18:00 and 19:30, George Burton
Quartet Dec 19 22:30. Fix: drop TBA/TBD placeholders.

Not counted: "Intermission Pianist: Janice Friedman" subtitles (Jazzcultural) are not in performers.
