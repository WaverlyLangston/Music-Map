# Venue dedupe — audit (self-estimates)

**These rates are estimates made by Claude, who also built the pipeline.** Claude judged every sample in-session. No person
has checked them yet. Read them as an internal quality signal, not a validated error rate.

Records: `data/dedupe/audit/` holds the following.
- `audit_r{1..4}.parquet`, `audit_f{1..4}.parquet`: the samples.
- `audit_judgements_residual.parquet`, `audit_judgements_falsemerge.parquet`: one row per judged venue, with verdict, note, stratum weight, iteration and tag.
- `claude_decisions.parquet`: the 520 borderline pair judgements used for calibration.
- `calibration.json`: the calibration thresholds.

Code: `python -m musicmap.dedupe.audit sample|showr|showf|rates`.

## Design

- **Residual duplicates** (`r` samples, about 320 venues).
  - **Sampling:** stratified by the venue's source type (gov / open_data / listing / directory / venue_site / reference / multi)
    × music candidate. Music candidates are oversampled.
  - **Candidates shown:** for each sampled venue, the 6 nearest candidate venues within 150 m, or in the same BIN, or with fuzzy name ≥85
    (located candidates more than 500 m away dropped; same-spot candidates first).
  - **Verdict:** *dup* if any candidate is the same business under the project's rules. Rooms/stages of the business count; a
    different business in the same building or a successor at the same premises does not.
- **False merges** (`f` samples, about 220 multi-record venues).
  - **Sampling:** stratified by music candidate × cluster size (2, 3–4, 5+).
  - **Shown:** every member record.
  - **Verdict:** *bad* if the venue mixes two or more businesses or places.
- **Rates:** *unsure* verdicts are excluded from the denominator. Ambiguous cases recorded as "B" (likely but debatable) count
  as dup/bad, which leans pessimistic. Intervals are Wilson 95%. A stratum-weighted rate is also reported for residuals.
- **Sample independence:** each iteration draws a new sample from the rebuilt venue set. The sampling seed is fixed, so the
  draws are not fully independent across iterations.

## Results

| Iter | Residual dup | 95% CI | False merge | 95% CI |
|---|---|---|---|---|
| 1 | 21/324 = 6.5% | 4.3–9.7 | 5/219 = 2.3% | 1.0–5.2 |
| 2 | 22/332 = 6.6% | 4.4–9.8 | 7/239 = 2.9% | 1.4–5.9 |
| 3 | 22/313 = 7.0% | 4.7–10.4 | 7/210 = 3.3% | 1.6–6.7 |
| 4 | 18/320 = 5.6% (weighted 5.1%) | 3.6–8.7 | 5/221 = 2.3% | 1.0–5.2 |

Targets: ≤5% residual duplicates and ≤2% false merges, judged on the upper bound. **Neither was met.** The run stopped at the
4-iteration limit. Iterations 1–3 did not differ by more than sampling noise.

A post-audit fix (4b) then removed 2 of the 5 iteration-4 false merges (the two parks cases); the published dataset is the 4b
build. The iteration-4 rates were measured before that fix.

## Iteration 4 findings

**Residual duplicates (18).** They are a long tail with no single dominant cause:
- **Rooms/outlets of a larger business left separate:**
  - MoMA's summer garden
  - the aquarium cafeteria
  - Resorts World service bars
  - the Mr. C Seaport bar
  - CVS Photo
  - an additional-bar licence ("(BASEMENT ADD BAR)") the add-bar rule did not match
- **Name variants at one address:**
  - Tularcito Bakery LLC / Panadería Tularcito
  - First United Methodist / FUMC in Flushing
  - Flushing-Fresh Meadows / Fresh Meadows Jewish Center
  - a licence's DBA split into fragments (Antica / DoubleTree)
- **Same-source near-copies:** USCG Auxiliary ×2; "Group" / "Casino Development Group", which share a phone.
- **Junk or generic names:**
  - a Big Apple Jazz row named ")"
  - a generic "New York City Police Department" row at PSA 2
  - an address-named corporation next to the bar it operates
- **Parks:** a permit area and the archive row for the same feature.
- **Organisation:** the same organisation at two addresses 214 m apart.

**False merges (5):**
- a park pier absorbed into a restaurant named after it (fixed in 4b)
- 8 "Picnic Area" permit areas from different Brooklyn parks (fixed in 4b)
- Jacob Riis Beach (a locationless listing) attached to the Riis Houses in Manhattan
- two UN missions sharing a building
- two Pizza Express shops on E 110th St

## What a human validation should do next

- **Size:** re-judge about 100 of the r4/f4 items blind (without Claude's notes), and measure agreement.
- **Focus on music venues:** draw a fresh sample of about 300 music-candidate venues only. They matter most for the app, and their
  error rate may differ from the overall mix.
- **Rooms vs businesses:** check the 8,108 venues flagged `review = 'unsure'` and the 9,223 calibrated-unsure pairs in
  `pair_decisions`. They are the most likely places for remaining errors.
- **Hotels, food halls and campuses:** check what counts as one business there. Those cases drove most disagreement here.
