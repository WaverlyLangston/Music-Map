# Stage 2 — Dedupe

**Goal:** one record per business or place, keeping every value any source recorded, with provenance.
**Prompt:** [prompts/02-dedupe-prompt.md](../prompts/02-dedupe-prompt.md). **Detail:** `docs/venues/2-dedupe/methods.md`
(full pipeline, research notes, one entry per iteration), `docs/venues/2-dedupe/audit.md`, `docs/venues/2-dedupe/log.md`.
Runs locally (DuckDB + Splink 5); no new fetching was needed.

## Decisions (Waverly) and design choices (Claude) with reasons
| Choice | Why |
|---|---|
| One business = one venue; rooms are attributes; different businesses in one building stay separate; successors linked, not merged | Waverly's unit definition |
| Scope everything, not only music candidates; carry flags | Filtering is a later step; music evidence often sits on a different record of the same venue |
| Roles per source: place / civic / event_loc / org / bldg / private / placeholder | ~75% of rows aren't places (DOS corps, grants, DOB jobs, permit segments). They attach as evidence when confident, else stay `organization_only` / `event_location` / unlinked — never dropped |
| Profile every deterministic key; stop-list keys used at ≥3 locations, by ≥4 names or spanning >300 m | Removes chain phones, management-company emails, ticketing hosts without hand lists |
| One ordinal Splink location comparison (BIN > address > BBL > ≤50 m > ≤150 m > ZIP) | Separate BIN/address/distance comparisons double-counted and scored every same-building pair near 1 |
| Ordered rule list before Splink (cannot-link for overlapping licences, successor for non-overlapping, >300 m nonmatch, same building + unrelated names nonmatch) | Encodes the business-vs-building rules precisely |
| Claude judged 520 borderline pairs in-session, trained a gradient-boosting classifier on them | ~30k borderline pairs is too many to judge; 520 labels gave CV precision 0.93 at the match threshold (p ≥ 0.69) |
| Constrained clustering (strongest edge first; refuse unions crossing a cannot-link, >150 m diameter, >2 BINs, >2 unrelated name groups) | Connected components chain whole blocks through one bad edge; 13k unions refused |
| `venue_id` = `v_` + sha1 of the earliest founding observation | Stable across reruns |
| Self-audit with stratified samples, Wilson 95% intervals, stop after 4 iterations | Waverly chose self-check only; no API key |

## Steps (`bash scripts/dedupe_all.sh <iter>`)
`prep` (roles, normalisation, `data/dedupe/work/recs.parquet`) → `keys` → `splinkstage` → `pairs` → `calibrate` →
`cluster` → `merge` → (`python -m musicmap.dedupe.db`). Audit: `python -m musicmap.dedupe.audit sample|showr|showf|rates`.
Claude's pair judgements: `data/dedupe/audit/claude_decisions.parquet`; thresholds `calibration.json`.

## Results
- 558,986 observations → **215,735 venues**: business 138,539; event location 62,124; outdoor/civic 7,900;
  organization only 7,172. **30,400 music candidates.**
- Links by method: rule 472k, key 77k, Splink 9.7k, Claude 129. 143.6k observations are unlinked evidence
  (DOS without a unique venue 91k, building rows 31k, private licensees 10k).
- Pair decisions: key 54k matches; rules 90k matches, 366k nonmatches, 45k successor pairs, 18.6k cannot-links,
  13.2k splits; Splink 10.8k / 20.1k; Claude 507 judged (149 / 311 / 47 unsure).
- **Self-audit (iteration 4):** residual duplicates 18/320 = 5.6% [3.6–8.7]; false merges 5/221 = 2.3% [1.0–5.2].
  Targets (≤5% / ≤2% on the upper bound) not met; iterations 1–4 were within sampling noise of each other.
  Remaining errors are a long tail: outlets/rooms of a larger business, name variants at one address, hotels/food
  halls/campuses.
- Outputs: `data/dedupe/venues.parquet`, `venue_values.parquet` (~76 MB), `links.parquet`, `pair_decisions.parquet`,
  `audit/`; DuckDB views `venue_best`, `venue_conflicts`.
## Curated corrections (part of this stage; also re-applied after every display build)

Reviewed fixes that the automatic dedupe gets wrong, kept as data and re-applied after every dedupe or display build.

- File: `data/curated/venues.csv` — one row per decision: `id, action, venue_id, target_id, obs_ids, reason,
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

### `set_status` — outcome of a closed-venue review (added 2026-12-04)
The linking stage lists confident upcoming events at venues marked closed or possibly closed
(`docs/linking/closed-venue-review.md`). After checking a venue, add a row `set_status` with `target_id` = `open` or
`closed` and the evidence. `open` sets the venue status and clears the display stage's `possibly_closed`, so the next
linking run can match its events.
