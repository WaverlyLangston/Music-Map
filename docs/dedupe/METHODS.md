# Venue deduplication — methods

Input: the citywide collection (`data/collect/observations/*.parquet`, 558,986 observations from 41 collectors), read-only.
Output: one row per real-world place/business in `data/dedupe/venues.parquet`, every observed value with provenance in
`venue_values.parquet`, every observation's assignment in `links.parquet`, every pair decision in `pair_decisions.parquet`.
Code: `musicmap/dedupe/`. Rebuild: `bash scripts/dedupe_all.sh 4 && python -m musicmap.dedupe.db`.

All quality numbers below are **self-estimates**: the same model (Claude) built the pipeline and judged the audit samples.
They have not been checked by a person.

## Decisions taken as given

- One business = one venue. Rooms/stages of a business are attributes (`rooms`, room names in `venue_values`).
  Different businesses in one building stay separate. A successor business at the same premises is a separate venue
  linked through `predecessor_id` / `successor_id`.
- No filtering: everything is kept, with `music_candidate`, `music_evidence_n`, `dj_evidence` and `exclusion_signals` carried.
- Conflicting values are all kept, with sources and observation ids. `venues` holds a preferred value per field.
- Borderline pairs were judged by Claude in-session (no API key).
- Privacy: private individuals' names are not copied into venues. Withheld addresses (DOS rows, DIY "DM for address") stay withheld.

## Pipeline

1. **Roles and normalisation (`prep.py`).** Each observation gets a role, which decides how it can link:

   | Role | What | Rows |
   |---|---|---|
   | place | listings, licences, Overture/OSM, venue sites, directories | ~234k |
   | civic | parks features, libraries, NYCHA facilities | ~8.7k |
   | event_loc | permitted-event locations | ~137k |
   | org | DOS corporations, DCLA/NYSCA grantees, IRS exempt orgs | ~119k |
   | bldg | DOB BIS jobs, MARCH inspections | ~54k |
   | private | DCWP licences held by individuals | ~10k |
   | placeholder | names that are a city, "TBA", and the like | 73 |
   | ref_nonplace | Wikipedia rows without a location that are not places | 540 |

   Names are folded and normalised, with spelling and legal-suffix rules, a leading "the" removed, NYC school numbers
   reduced to `ps 46` form, and room suffixes split off. Addresses are parsed to house number + street.
   Phones, websites (platform hosts dropped), emails (free-mail dropped), social handles and source IDs are reduced to keys.
   A geocode counts as trusted (`geo_ok`) only if it has a real BIN and either came from the source
   or its house number and street agree with the label.

2. **Deterministic keys (`keys.py`).** Records that share a source ID, website, phone, email or social handle are linked.
   Every key is profiled: the number of distinct locations, distinct names, and spread in metres. A key is stop-listed
   when it is used at ≥3 locations, by ≥4 names, or spans >300 m; this keeps out chains, management companies and
   ticketing hosts. A key link also needs compatible location (≤300 m, or the same BIN/address) and a related name.
   Phone keys also need building agreement.

3. **Probabilistic scoring (`splinkstage.py`).** Splink 5 on the DuckDB backend, run over place and civic rows.
   - **Name:** a ladder of comparisons — exact name, exact core name, Jaro-Winkler ≥0.93 on core, containment or
     JW ≥0.9, JW ≥0.78. Exact levels get term-frequency adjustment.
   - **Location:** one ordinal comparison: same BIN > same address > same BBL > ≤50 m > ≤150 m > same ZIP.
     Using separate BIN/address/distance comparisons double-counted correlated evidence and scored every
     same-building pair near 1, so they were merged.
   - **Phone and website:** exact match, with term-frequency adjustment.
   - **Blocking rules:** BIN; BBL; geohash-7 + first token; geohash-6 + name phonetic; phone; site; ZIP + phonetic;
     address; geohash-7 + 4-character name prefix.
   - **Training:** u from 4M random pairs; m from the key links used as labels; then EM on two blocks.
   - **Output:** pairs with p ≥ 0.01.

4. **Pair decisions (`pairs.py`).** Each pair gets features (distance, same BIN/address/BBL, Jaro-Winkler,
   IDF-weighted Jaccard/containment/shared mass, rarest shared token, alias, licence overlap, phone/site, Splink p),
   and an ordered rule list decides:
   - **Cannot-link:** two different licences that overlap in time at the same building, with unrelated names and
     no shared phone or legal licensee.
   - **Successor:** licences at the same premises that do not overlap in time.
   - **Nonmatch:** more than 300 m apart.
   - **Match:**
     - a compatible key
     - an additional-bar licence at the venue's premises
     - an SLA licence with the same licensee at the same premises (vessels excluded)
     - a schedule-text name at the same address
     - a library branch name at the same place
     - a licence under the operating company's name with the same phone and building
     - a shared rare name token at the same place with p ≥ 0.9
     - the same numbered school at the same place
     - the same website and phone at the same place
   - **Nonmatch:** the same building with unrelated names.
   - **Splink:** match at p ≥ 0.9 with a strong name relation and closeness; nonmatch below p 0.05.
   - **Otherwise:** *borderline*.

5. **Claude review and recalibration (`review.py`, `calibrate.py`).**
   - **Review sample:** 520 borderline/edge pairs, stratified by feature band, were judged in-session:
     149 match, 311 nonmatch, 47 unsure (507 still in the final pair set).
   - **Classifier:** a gradient-boosting classifier trained on those labels.
     - Thresholds come from cross-validated precision: match at ≥0.69, where CV precision is 0.93 (n=90); nonmatch below 0.19, where the CV miss rate is 0.04.
     - A borderline pair becomes a match only if it also has a name relation and no conflicting own websites.
     - Everything in between stays *unsure* and is not linked.
     - Claude's own judgements override the model.
   - **Result:** 3,835 borderline pairs were matched, 16,457 nonmatched and 9,223 left unsure.

6. **Constrained clustering (`cluster.py`).** This step does not use connected components, because one bad edge can chain whole blocks
   together. Edges are unioned strongest-first. A union is refused when it would:
   - cross a cannot-link (including Claude nonmatch/unsure)
   - exceed 150 m diameter on trusted geocodes, or 300 m on any coordinates
   - span more than 2 BINs
   - join more than 2 unrelated name groups

   13,228 refusals are logged as `split` decisions.

   Then:
   - **Locationless place rows** attach by exact name, or by distinctive containment, to a venue that is unique in the
     borough, preferring a music venue. Otherwise they become their own venue, grouped by name and borough.
     Parks permit areas are grouped per park and never name-attached.
   - **Evidence rows (org, bldg, event_loc):**
     - an org attaches by exact name or legal name to a unique, ZIP-compatible venue; otherwise it becomes `organization_only`
     - a building row attaches to the only venue in its BIN
     - permitted-event locations group by borough and name into `event_location`
   - **Private, placeholder and non-place rows:** `unlinked_evidence`. Their names are not copied.
   - Every observation appears in `links` exactly once (asserted).

7. **Merge (`merge.py`).** Streams every observation into `venue_values`: one row per venue × field × distinct normalised value,
   with sources, observation ids, counts and first/last seen.
   - **Preferred values:** contacts prefer the venue's own site, names prefer listings and directories, and geography
     prefers government sources. Ties go to the most frequent value, then the most recent.
   - **Status:** open/closed/unknown, with evidence.
   - **Predecessor/successor links:** from successor pairs and licence spans.
   - **Venue ids:** `venue_id` = `v_` + sha1 of the earliest founding observation, so ids are stable across reruns.

8. **DuckDB (`db.py`).** `data/dedupe/dedupe.duckdb` (gitignored) has the four tables and two views:
   - `venue_best`: venues plus a count of conflicting fields
   - `venue_conflicts`: one row per venue × field with more than one distinct value, with values ordered best-first and their sources

   Types are TEXT, BIGINT, DOUBLE PRECISION, BOOLEAN, TIMESTAMP and TEXT[], so the data copies to Postgres as is.

## Research notes (what shaped the design)

- **Fellegi–Sunter / Splink.**
  - Term-frequency adjustment matters for venue names: "starbucks" or "deli" agreeing is weak evidence, a rare name agreeing is strong.
  - Correlated comparisons, such as BIN, address and distance, must be one ordinal comparison, or their weights add up as if independent.
  - Blocking rules set the cost; each rule should cut candidate pairs to millions, not billions.
  - m can be trained from deterministic links when no labels exist.
- **Connected components are fragile.** Transitive closure lets one false edge merge two large clusters. That is the usual
  failure in POI conflation, through a shared phone at a management company or a website used by a chain. The fix used here
  combines key profiling (stop-listing keys used at many places), cannot-links, and greedy constrained clustering with
  diameter and BIN limits.
- **POI matching.** Name similarity has to be token-weighted (IDF) and room/stage-aware, and location must be compared with
  tolerance for geocoder drift (BIN and address before metres). Licences add time: two licences at one address with
  non-overlapping dates are usually successive businesses, not duplicates.
- **LLM-in-the-loop.** LLM judgement works best on a small, stratified set of hard pairs, used to calibrate a cheap model and
  thresholds — not for judging every pair. Here it was 520 pairs to calibrate about 30k borderline ones.

## Iterations

Targets: residual duplicates ≤5% and false merges ≤2%, judged on the Wilson 95% upper bound. Stop when both targets are
met, after 4 iterations, or after 24 h. Each iteration audits a fresh stratified sample (see `audit.md`).

### Iteration 1 (2026-12-02)
- **What ran:** the full pipeline as above, without the later rules.
- **Result:** 222,214 entities: 146,074 business, 62,124 event_location, 7,113 civic, 6,903 organization_only.
- **Residual duplicates:** 21/324 = 6.5% [4.3, 9.7]. **False merges:** 5/219 = 2.3% [1.0, 5.2].
- **Main residual causes:**
  - a legal-entity licence next to the DBA business
  - additional-bar licences
  - locationless listings
  - library name variants
- **Main false-merge cause:** two-location businesses bridged by a website-only row.

### Iteration 2
- **Changes:**
  - DCWP historical individual licensees made private (about 4.8k private names had become venues).
  - IDF containment features.
  - A licence + business rule on same phone and building.
  - A rare-token rule.
  - Name-only containment attach for locationless rows.
- **Result:** 215,435 entities (139,318 business). **Residual duplicates:** 22/332 = 6.6% [4.4, 9.8]. **False merges:** 7/239 = 2.9% [1.4, 5.9].

### Iteration 3
- **Changes:**
  - A key-spread stop (>300 m).
  - Name-prefix blocking.
  - Rules for NYCHA facilities, schedule-text names, same SLA licensee, additional bars and libraries.
  - Vessels excluded.
- **Tried and dropped:** "same site + same address" (noisy) and attaching corporate-name licences to the business at their
  address (successor false merges).
- **Result:** 214,694 venues. **Residual duplicates:** 22/313 = 7.0% [4.7, 10.4]. **False merges:** 7/210 = 3.3% [1.6, 6.7].
- **Cause found:** 3 of the 7 false merges were generic parks permit-area names ("Dog Run", "Amphitheater") grouped across parks.

### Iteration 4 (final)
- **Changes:**
  - NYC school-number normalisation.
  - A same-website-and-phone rule.
  - Parks permit areas grouped per park ID.
- **Result:** 215,105 venues. **Residual duplicates:** 18/320 = 5.6% [3.6, 8.7] (stratum-weighted 5.1%).
  **False merges:** 5/221 = 2.3% [1.0, 5.2].
- **Post-audit fix (4b):**
  - **Change:** parks rows may name-attach only to a venue that already holds a park/civic record, and permit areas never name-attach.
  - **What it fixed:** 2 of the 5 audited false merges — Fornino at Pier 6 absorbing the park's Pier 6, and 8 Brooklyn "Picnic Area"
    rows absorbed into Brooklyn Bridge Park's picnic area. Spot-checked: both fixed, and the Dog Run/Picnic Area rows now map
    one per park.
  - **Final dataset:** 215,735 venues. It is the 4b build, so the iteration-4 rates are slightly pessimistic for false merges.
- **Stopping:** the iteration limit was reached. Both point estimates are near target (residual about 5.1–5.6%, false merges
  2.3%), but neither upper bound meets it. With samples of this size an upper bound under 5% needs a true rate of about 3%.

## What is in the final output

- **Observations:** 558,986. Every observation is linked once: 390,108 as venue members, 25,232 as evidence attached to a venue,
  and 143,646 as unlinked evidence. The unlinked evidence breaks down as:
  - 91k DOS corporations with no unique venue
  - 14k building rows in BINs with no venue
  - 17k building rows in BINs with several venues
  - 10k private individuals
- **Venues:** 215,735 — 138,539 business, 62,124 event_location, 7,900 outdoor_or_civic_place, 7,172 organization_only.
  84,287 have more than one observation.
- **Music candidates:** 30,400 — 21,900 business, 5,205 event_location, 2,218 organization_only, 1,077 civic.
- **Status:** 39,982 open, 22,134 closed, 153,619 unknown.
- **Lineage:** 14,858 venues have a predecessor.
