Previous verdict: 2026-12-08 checker-1 failed for all three rooms (price: "no cover/no music charge" not free; Smalls performers: "TBA" kept).

# SmallsLIVE collector (v_1e5d1aaec4a2) — rooms Smalls / Mezzrow / Jazzcultural — re-check after fix, 2026-12-09, checker-2

Each room judged as its own venue (rows for v_1e5d1aaec4a2 Smalls, v_d4aa008dacfb Mezzrow, v_6f7aaaaff6e6
Jazzcultural). Verdict: **Smalls failed** (price 28/30), **Mezzrow accepted**, **Jazzcultural accepted**.
Config status unchanged (the collector still fails for one of its rooms).

Nothing under /search/ was fetched: recall used the rendered homepage, field checks used /events/<id>/ pages.

## Stability (post-fix runs only)
Runs 48005258543 vs 48194122686: 332/337 slots shared (0.985). Dropped: four Dec 8 early sets (already played when
the second run ran) and Jazzcultural Dec 16 22:15, which the live homepage no longer lists (site removal). Changed
fields checked live: Smalls Dec 25/26 title "Santi DeBriano Quintet" → "Asante Santi DeBriano Sextet" (new event
pages 34627/34629 — site edit); performer edits on 14 slots of the same kind. Stable.

## Recall (homepage "UPCOMING SHOWS", rendered in the built-in browser)
The page renders Dec 8–22 before "Click for more" (Dec 23–31 not checked: paginated through the robots-disallowed
search endpoint). Live slots Dec 9–22 ("A & B" = two slots, "X - Y" = one) vs the latest run — identical sets:
- Smalls 74/74, Mezzrow 68/68, Jazzcultural 57/57.

## Field precision (30 random latest-run Dec 9+ rows per room, seed 7; 84 event pages read)
| field | Smalls | Mezzrow | Jazzcultural |
|---|---|---|---|
| date/time | 30/30 | 30/30 | 30/30 |
| price | **28/30** | 30/30 | 30/30 |
| performers | 30/30 | 30/30 | 30/30 |
| ticket | 30/30 | 30/30 | 30/30 |
| name | 30/30 | 30/30 | 30/30 |

Fixed: Vinyl After Hours ("NO COVER CHARGE.") and In the Cafe ("no music charge") are now free with price_raw
"No cover"; "TBA / Tenor Sax" is dropped (George Burton Dec 19, Jazzcultural "band to be announced" Dec 24 → empty);
"NO COVER CHARGE FOR MUSICIANS." jams correctly stay empty. Every sampled ticket id equals the page's per-set button.

### Smalls price misses
Smalls Afternoon Jam Session, Dec 12 14:00 (David Sandman) and Dec 20 14:00 (Ryo Sasaki): the subtitle says
"NO COVER CHARGE.  ALL MUSICIANS WELCOME TO PLAY." — free for everyone; ours price_raw empty, free unset. All 8
afternoon-jam rows in the run (Dec 5, 6, 12, 13, 19, 20, 26, 27) are empty. The rule probably rejects any subtitle
containing "musicians". Fix: exclude only "no cover charge for musicians", not a separate "musicians welcome" sentence.

Not counted: "Intermission Pianist: Janice Friedman" subtitles (Jazzcultural) are not performers.
