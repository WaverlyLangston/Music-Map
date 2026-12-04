# Stage 4 — curated venue corrections (added 2026-12-04)

Reviewed fixes that the automatic dedupe gets wrong, kept as data and re-applied after every dedupe or display build.

- File: `data/venuefix/corrections.csv` — one row per decision: `id, action, venue_id, target_id, obs_ids, reason,
  evidence, decided, by`. Actions: `merge` (same business: duplicate record, a move, a rename, a room record),
  `relink_obs` (observations clustered into the wrong venue), `successor` (a closed venue's place taken by another).
- Apply: `python -m musicmap.venuefix apply` (idempotent). Also runs at the end of `scripts/dedupe_all.sh`, after every
  `python -m musicmap.display build`, and first in `scripts/run_linking.sh`.
- Venue ids never change: a merged record keeps its id with `status = merged` and `merged_into`; its observations,
  values and display rows move to the kept record. Crosswalk: `data/venuefix/venue_id_crosswalk.parquet`.

First batch (17 rows, from the event–venue linking review): Saint Vitus moved (1120 Manhattan Ave → 428 Troutman St,
reopened Sept 2026; Brooklyn Made marked as its predecessor at that address), The Bowery Electric renamed The Bowery
Palace (Feb 2026), Kato Sake Works and ShapeShifter Lab moves, duplicates of Brooklyn Paramount, Cellar Dog, Village
Vanguard, Music Hall of Williamsburg, the Smalls licence record, Pianos' Mezzanine room; Music Hall of Williamsburg's
three observations moved off Terminal 5; the "Mezzrow" site observation moved off Smalls.

Add a row when a review finds a duplicate or a move; cite the evidence. Prefer fixing the dedupe rule when the same
kind of error recurs (e.g. shared operator websites joined Terminal 5 and Music Hall of Williamsburg).

## `set_status` — outcome of a closed-venue review (added 2026-12-04)
The linking stage lists confident upcoming events at venues marked closed or possibly closed
(`docs/linking/closed_venue_review.md`). After checking a venue, add a row `set_status` with `target_id` = `open` or
`closed` and the evidence. `open` sets the venue status and clears the display stage's `possibly_closed`, so the next
linking run can match its events.
