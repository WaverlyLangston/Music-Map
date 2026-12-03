# Events 2 — Deduplication (December 2026)

Turns the raw December event collection (events stage 1) into one row per unique event, keeping every value every source
recorded with its provenance. Code `musicmap/eventdedupe/`, data `data/eventdedupe/`, docs `docs/eventdedupe/`
([METHODS](../../eventdedupe/METHODS.md), [audit](../../eventdedupe/audit.md), [LOG](../../eventdedupe/LOG.md),
[date reliability](../../eventdedupe/date_reliability.md)). Prompt: [prompts/02-dedupe-prompt.md](prompts/02-dedupe-prompt.md).

## Decisions and why
- **One performance at one place at one time = one event.** Early/late sets are siblings; festivals and series are
  parents. The map shows performances, so sets must stay separate.
- **Rules before the model.** Hard facts (an act can't be in two venues at once; a ticket platform doesn't give one
  show two ids; one source rarely lists a show twice) became ordered rules and cannot-links. Splink and a classifier
  trained on Claude's labels only decide the borderline pairs. Splink alone mis-scored dense jazz clubs.
- **Over-merging is worse than under-merging.** Clustering only joins two clusters that both contain the same source
  through an explicit edge (same id, shared link, Claude, within-source rule).
- **Same-source double listings (Waverly, 2026-12-03):** exact same title + start + venue under two ids → merged and
  flagged `review_flag = same_source_double_listing`; near-identical titles stay separate.
- **Exact links:** ticket/event links are the strongest evidence; performer and venue website links count together with
  a name match.
- **No location work:** venue identity is evidence only; venue linkage is a later stage.

## Commands
```bash
bash scripts/eventdedupe_all.sh 4             # full rebuild, ~12 min (prep, perfkeys, pairs, calibrate, cluster, merge, db)
python -m musicmap.eventdedupe.review export 4  # borderline pairs to review batches
python -m musicmap.eventdedupe.audit sample 4   # audit samples; judge into data/eventdedupe/review/audit_4.csv
python -m musicmap.eventdedupe.audit rates 4
```

## Results (2026-12-03; quality figures are Claude's self-estimates)
- **9,830 observations → 6,956 events:** 6,417 performances, 316 series parents, 80 festival parents,
  143 listing-only (add-ons, unresolved listings). 1,820 of 6,640 observation-backed events (27%) are seen by 2+ sources.
- **Boroughs (non-series):** Manhattan 4,307, Brooklyn 1,780, Queens 405, Bronx 48, Staten Island 27, unknown 73.
- **Links by method:** singleton 4,709, rule 2,661, shared link 1,256, Claude 985, within-source rule 183, Splink 21, same id 15.
- **Relations:** 1,922 series members, 450 sibling edges, 48 parent/child, 38 add-ons, 11 multi-set listing covers.
- **Performer keys:** 13,148 mentions → 6,343 keys (65% of mentions linked by URL/id evidence).
- **Conflicts:** 26 (11 date candidates that were mostly two-night runs, 11 start "other" — mostly Songkick placeholder
  times — and 4 AM/PM swaps). Selling page right in 10 of the 15 judgeable cases.
- **Audit (final iteration):** residual duplicates 3.1% [1.8–5.3]; false merges 0.45% [0.08–2.5].
  Residual target (3%) narrowly missed after the 4-iteration stop; false-merge target met.
