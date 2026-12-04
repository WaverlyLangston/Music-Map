# Event–venue linking — audit (2026-12-04)

All rates are Claude self-estimates from stored values (event-side names/addresses/ids from every source, venue
display values and the venue's linked observations). No pages were fetched.

## Mapped events (fresh sample)

- 310 mapped events drawn after thresholds were set, excluding every event in the hard-pair review: 170 from the
  clean stratum (of 711 clean events in the pool), 140 from the flagged stratum (over-sampled); within each, cells of
  borough × single/multi-source × number of signals weighted by 1/√size. Spread: Manhattan 202, Brooklyn 95, Queens
  10, Bronx 2, Staten Island 1; all five December weeks; 2–5 signals; 160 multi-source.
- Judged per event: right venue (correct / wrong / unclear = wrong) and right place (pin at that venue's location).
  File: `data/linking/review/audit_mapped.csv`.

| iteration | right venue | right place | Wilson 95% | stratum-weighted |
|---|---|---|---|---|
| 1 (rules as at first audit) | 308/310 = 99.35% | 308/310 = 99.35% | 97.7%–99.8% | 99.2% |
| 2 (after tightening) | 307/307 still mapped = 100% | 307/307 | 98.8%–100% | 100% |

Targets (venue ≥ 99%, LB ≥ 97%; place ≥ 98%, LB ≥ 95%) met in iteration 1.

**Errors found (1 class):** two events where DoNYC lists "Smalls Jazz Club" but other sources say Mezzrow (163 W
10th, songkick + NYC Jazz Record) or JazzCultural (ZIP 10036) — the event dedupe merged listings of two clubs, and the
Smalls venue record carries "Mezzrow" as an alias (shared smallslive.com site), so the name check passed.
**Fix:** source name-dissent and "twin venue" rules (METHODS rule 4). They hold back 24 events (22 Smalls/Mezzrow,
1 Smalls/JazzCultural, 1 Brooklyn Paramount with a duplicate record at 1 University Plaza) and drop one correct link
from the sample. Caveat: the fix was designed after seeing these two errors, so iteration 2's 100% is optimistic.
The same iteration also mapped 45 events that had been held back (36 Cellar Dog, 6 Cafe Wha?, 3 St. George Theatre);
all three venues checked correct by hand.

Venue display errors noticed for the display pipeline: Jazz at Lincoln Center records carry "3 Columbus Circle" and
"10 Lincoln Center Plaza" (it is at 10 Columbus Circle); The Juilliard School shows 60 Lincoln Center Plaza (events
say 155 W 65th St, same building, fine). No eligible mapped venue had a wrong display address in the sample.

## Unmatched events (price of accuracy)

100 of the review list, stratified by reason (`data/linking/review/audit_unmatched_sample.csv`), judged at
iteration 1: about **38 had a correct top candidate that the rules held back** (11 Cellar Dog duplicates — since
mapped —, 10 eligibility failures on the right venue, 3 Cafe Wha? name-only, ~8 one-signal names such as Alphaville,
Scholes Street Studio, ISSUE Project Room, Lowlands, 2 St. George Theatre — since mapped). The rest are genuine
conflicts (Smalls/Mezzrow, Saint Vitus old vs new address), alias-only matches, or venues missing from the dataset.
This is coverage lost to the rules, not an error.

## Vetting sheet

Claude Sheet "Event–venue vetting sheet" (100 rows: 22 distance-flagged points, alias/near-name points, lowest
margins, one row per remaining venue, 12 unmatched events with their top candidate), with Correct / Wrong / Unclear
dropdowns for venue and place. Copy of the rows: `data/linking/review/vetting_sheet.csv`.

## Second pass (2026-12-04): the first audit was wrong about Smalls

The SmallsLIVE ticket pages showed that DoNYC's "Smalls Jazz Club" covers three rooms. Re-scoring the first audit
sample against the ticket pages: **292/310 right = 94.2% (Wilson 91.0–96.3)**, not 99.35%; 16 events Claude had judged
correct were Jazzcultural or Mezzrow shows pinned at Smalls (every stored source agreed, so nothing flagged them).
The targets were in fact missed.

After the fixes, the same 310 events: 307 mapped, all right (307/307, Wilson 98.8–100); 3 now on the review list.
All 143 newly mapped or moved points are named by at least one source and backed by the ticket page or the move/rename
evidence; a sample of 23 was read by hand (all right). Caveat: this is the same sample, re-scored with better ground
truth, not a fresh one; the remaining risk is any other umbrella label of the same kind (a scan of the 464 single-source points by venue and ticket host found no
other label whose tickets go to a multi-room operator's site; Juilliard — several halls, one building — is the nearest).
