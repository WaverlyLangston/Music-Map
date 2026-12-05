# Event deduplication — methods

Input: the December 2026 event collection (`data/events/observations/{events,performers,venues}/*.parquet`,
9,830 event observations from 19 sources at build time, including the Eventbrite API and the OCR performer rows),
read-only. Output in `data/eventdedupe/`: one row per unique event in `events.parquet`, every observed value with
provenance in `event_values_{core,venue,performers,links}.parquet`, every observation's assignment in `links.parquet`,
relations in `relations.parquet`, performer identities in `performer_keys.parquet`, date/time conflicts in
`date_conflicts.parquet`, every decided pair in `pair_decisions.parquet`, and the `(source, source_event_id) → event_id`
registry in `registry.parquet`. Code: `musicmap/eventdedupe/`. Rebuild: `bash scripts/eventdedupe_all.sh 4`
(prep → perfkeys → pairs → calibrate → cluster → merge → db; ~12 min in the workspace).

All quality numbers here are **self-estimates**: the same model (Claude) built the pipeline, labelled the training
pairs and judged the audit samples. Nobody else has checked them.

## Decisions taken as given (from Waverly)

- One performance at one place at one time is one event. Early and late sets are siblings (`same_night_group`).
  Festivals, marathons and multi-act series are parents of their sets; recurring nights share a parent series.
- No geocoding or venue linkage. Venue names, platform venue ids/URLs, venue websites/socials and BIN are matching
  evidence only.
- Dedupe everything (`borderline` included); `scope`, `music_evidence_n`, `dj_evidence`, `exclusion_signals` carried.
- All conflicting values kept with provenance; the best value per field is provisional.
- Claude reviews borderline pairs in-session; the audit is a self-check.
- **Added 2026-12-03 (Waverly):** two listings from one source with different ids but the exact same title, start time
  and venue are one event, merged and flagged `review_flag = same_source_double_listing`. Exact external links
  (ticket links first; performer or venue website links together with a name match) are strong identity evidence.

## Research notes (what was adapted)

- **Fellegi–Sunter with Splink 5 on DuckDB**, as in the venue dedupe: custom SQL comparisons, u from random sampling,
  m seeded from deterministic link pairs, then EM on two blocking rules. Splink alone mis-scored the dense jazz clubs
  (many acts per venue per night), so its probability is one feature of a small classifier, not the decision.
- **Rules first, model second.** Event identity has hard constraints (one act cannot be at two venues at once; one
  source rarely lists one show twice; one ticket platform does not give one show two ids). These are applied as
  ordered rules and cannot-links; the model only decides what the rules leave as borderline.
- **Calibrated classifier on Claude labels** (HistGradientBoosting, 5-fold CV): the match threshold is the lowest
  score with CV precision ≥0.95; the non-match threshold leaves ≤3% of true matches below it. Model matches also need
  identity evidence of their own (title, act or link) — venue + night alone never links.
- **Constraint-based clustering:** union edges strongest-first (key > link > Claude / within-source rule > rule >
  model); refuse a union that crosses a cannot-link, puts two ids of one ticket platform together, spans two nights
  without a link, or joins two clusters that both hold the same source unless the edge is explicit.
- **Set similarity for lineups** (Jaccard of performer keys, headliner equality and containment) and token-set title
  similarity with presenter prefixes, "@ venue" tails, years and ticket boilerplate stripped.
- **Temporal blocking:** same night (after-midnight sets moved to the previous evening) or ±1 night, sharing a venue
  group, BIN, umbrella alias, performer key, rare title token, exact main title or first distinctive venue token.

## Pipeline

1. **Prep (`prep.py`).** Reads all observation shards with `union_by_name`. Per observation: `night`, `start_m`,
   `doors_m`, set times from multi-set text ("7, 9:30 pm"), venue keys (`vn:`, platform venue ids, venue URL,
   website, socials, BIN), canonical event links (URL canonicalisation: scheme, `www`, tracking/affiliate params,
   locale paths, trailing slash; affiliate wrappers unwrapped), normalised titles, and a kind: `performance`,
   `festival`, `placeholder` (venue-titled listing with only generic words) or `addon` (merch bundle, treat box,
   soundcheck, parking…). An exact 00:00 start is treated as date-only. Club Free Time `Z` times were checked against
   Eventbrite/DoNYC and are genuine UTC, so no alternative clock is used.
2. **Performer keys (`perfkeys.py`).** Performer rows cluster by (1) shared platform performer pages
   unconditionally, website/social links only when names are related; (2) exact normalised name unless the name group
   carries conflicting platform ids; (3) exact core name ("X Quartet" → "X") for longer names; (4) near-identical
   names at the same venue and night. Flyer-OCR performer rows (`name_basis=image_ocr`) attach to an existing key by
   name but are never used for matching. 13,148 mentions → 6,343 keys; 8,557 linked by URL/id evidence, 4,302 by name.
3. **Links and candidates (`pairs.py`).** Link keys are profiled: a key counts as identity only if no source reuses it
   for different slots, it spans ≤2 nights and ≤6 observations (venue ticket pages and festival passes fail this).
   Candidates = Splink blocks ∪ link pairs ∪ same-source-id pairs. Features per pair: time gap (smallest of
   start/doors combinations), venue level (3 same key, 2 umbrella/alias/token subset, 1 same BIN, 0 different),
   headliner equality/containment, lineup overlap, title similarity (Jaccard, token-sort, equality, containment),
   act-in-title, platform conflict (hard only when one side is the platform's own page), Eventbrite series link,
   title conflict, daytime conflict, generic title, add-on reference, **shared performer link** and **shared venue
   link** (iteration 4), multi-set venue, and whether any source lists the act twice that night.
4. **Rules (`decide()`), in order:** same source id → match; Eventbrite series page = API occurrence → match;
   add-on vs show → parent/child; same source + venue + two clock times > 45 min apart → sibling or cannot-link;
   within-source duplicate in the same slot → match (explicit); same-source exact double listing with two ids →
   match + review flag; other two-ids-on-one-platform → cannot-link; festival vs set → parent/child; shared event link
   on the same night → match; shared performer link + same venue (or venue link) → match; same act at a different
   venue at overlapping times → cannot-link (to review); multi-set venue → sibling when > 1 h apart and some source
   lists the act twice, otherwise one set with clocks that disagree; different nights → date conflict or non-match;
   venue + act / venue + title / BIN + title agreements → match; the rest → borderline.
5. **Review and calibration (`review.py`, `calibrate.py`).** 1,415 pairs labelled by Claude in three rounds
   (`data/eventdedupe/review/labels_{1,2,3}.csv`), 1,330 used for training (unsure excluded). Final calibration
   (iteration 4): t_match 0.66, t_nonmatch 0.059, CV precision 0.95 at t_match, 2.9% of matches below t_nonmatch.
   Authority: Claude > rules > model.
6. **Cluster (`cluster.py`).** As above; 264 refused unions logged in `work/splits.parquet` (200 same source on both
   sides, 49 cannot-links, 14 two ids on one platform). Stable ids: `e_` + sha1(source|sid) of the earliest founding
   observation; `es_` for series parents; `n_` for same-night groups.
7. **Merge (`merge.py`).** Relations: siblings → `same_night_group`; NYC Jazz Record multi-set lines → `listing_covers`;
   festivals (name or lineup superset) → `parent_child`; add-ons → `listing_only` children via `addon_of`; series from
   Eventbrite `series_id`, the same title at one venue on 3+ nights, or the same act on 3+ nights. Provisional best:
   date/time from the selling platform's own page, then measured source reliability
   (`docs/events/2-dedupe/date-reliability.md`), then rank; titles, performers (billing order) and venue names by source
   rank. Conflicts are classified (±1 day, month/day swap, AM/PM swap, UTC offset, doors vs show, other).
8. **DuckDB (`db.py`).** `data/eventdedupe/eventdedupe.duckdb` (gitignored) with the tables and views `event_best`,
   `event_conflicts`, `event_family`.
9. **Audit (`audit.py`).** Residual sample stratified by first source × single/multi × placeholder/performance
   (≥4 per stratum), candidates = other events on the same night ±1 sharing venue, BIN, performer or title tokens;
   merge sample stratified by cluster size × Claude/auto; all date conflicts. Wilson intervals and stratum-weighted rates.

## Iterations

### Iteration 1 (2026-12-03)
Rules, Splink, 875 Claude labels, classifier. Residual duplicates 40/390 = **10.3%** [7.6–13.7]; false merges
3/227 = **1.3%** [0.45–3.8]. Residuals: within-source duplicates (DoNYC, allevents, RA), Eventbrite series page vs
API occurrence, add-ons, blocking misses. False merges: different Mehanata parties, a Monty Hall night, a Refuge day
vs night party.

### Iteration 2
Within-source duplicate rule; Eventbrite series link; add-on relation; title and first-venue-token blocking;
title-conflict, daytime and generic-title guards; soft platform conflicts; same-source different-times cannot-link;
stricter multi-set venue detection (≥2 acts, ≥25% of nights); review rounds 2 (80 NYE generic pairs) and 3 (460).
Residual **7.8%** [5.5–10.9]; false merges **0.9%** [0.24–3.2]. Residuals: Eventbrite organizers posting one show
twice, JALC/Dizzy's and Smalls clock disagreements, title containment.

### Iteration 3
Organizer double listings merged when titles were identical or near-identical; multi-set venues: two sources each
listing one set 1–2 h apart are one set unless a source lists the act twice; identical title words at one venue
override disagreeing performer parses; one Claude label corrected (Saint Vitus early vs late show). Residual
**3.9%** [2.4–6.3]; false merges **0/225** [0–1.7].

### Iteration 4 (final)
Per Waverly: same-source double listings only on **exact** title + start + venue, merged and flagged (50 events);
near-identical titles stay separate. Performer-link and venue-link pair features and rule. Residual **3.1%**
[1.8–5.3] (weighted 3.0%); false merges **0.45%** [0.08–2.5]. Stopping rule: 4 iterations. The residual target
(≤3%) is narrowly missed on the point estimate; false merges meet the target.

## Incremental runs (weekly / daily)

Designed, not yet coded: the scripts currently do a full rebuild, which keeps ids stable (below).

- **Registry:** `registry.parquet` maps every `(source, source_event_id)` seen so far to its `event_id`. A new run's
  observation with a known pair inherits the event id directly (same source id is always the same event).
- **Model:** the Splink model (`data/eventdedupe/model/splink_model.json`) and the calibration thresholds
  (`model/calibration_4.json`) are committed; the classifier is retrained from the committed label files in seconds.
- **A rerun:** prep only the new/changed observations; block them against existing events within ±1 night (using each
  event's member observations as the comparison side); score with the saved Splink model (no EM), apply the rules and
  the classifier; route borderline pairs to review; union new observations into existing clusters under the same
  constraints; new clusters get ids from their founding observation, so existing ids never change. Changed values
  only append rows to `event_values`. A full rebuild remains the fallback and reproduces the same ids because ids
  derive from the earliest founding observation.
- Retrain EM and re-review when a new source arrives or the audit drifts above target.
