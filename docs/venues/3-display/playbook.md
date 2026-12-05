# Stage 3 — Display info

**Goal:** for each music-candidate venue, the name, address (+ pin), phone and website the map shows, each with a
confidence, sources and a reason; shown only above a calibrated threshold (a blank beats a wrong value).
**Prompt:** [prompts/03-display-prompt.md](../prompts/03-display-prompt.md). **Detail:** `docs/venues/3-display/methods.md`
(scoring, thresholds, research notes), `docs/venues/3-display/audit.md`, `docs/venues/3-display/log.md`.

## Decisions (Waverly) and design choices (Claude) with reasons
| Choice | Why |
|---|---|
| Music candidates only (30,400); event locations and orgs get a name and only clearly supported fields | Waverly; those are rarely map pins |
| Light homepage check in Actions (`display` workflow): final URL after redirects, title, JSON-LD, `tel:` links, footer address; robots on every hop | Confirms the site is alive and still this venue, without a deep crawl |
| Source-trust scoring with independent-source agreement: own site 1.0 > curated listings 0.85 > MusicBrainz/Wikipedia 0.75 > OSM/Overture 0.6 > licences (lower); each source counts once with its best weight | POI conflation practice (Overture/OSM); avoids double counting the same source |
| Overture weight × (0.4 + 0.6 × its own confidence) | Overture's existence confidence is informative but not a filter on its own |
| `confidence = (1 − e^(−k·top)) · (0.45 + 0.55 · top / (top + rival))` | Rises with support, falls when a clearly different value has support too |
| Thresholds set on ~300 judged hard cases, then raised by audits: name 0.68 (0.30 for event locations/orgs), address 0.70, phone 0.75, website 0.75 | Lowest confidence with no wrong value at or above it |
| Website corroboration rule: page shows the venue's phone or street (+0.5); name-only match from one source capped at 0.74 | Lapsed domains keep the venue's name in the title |
| Name style: venue's own spelling; fix all-caps/lowercase; keep real stylisation; drop legal suffixes; never a legal name when a DBA exists | Waverly |
| Privacy: person-named entities hide contacts; "ATTN:" rows, sole proprietors and personal emails/mobiles never shown; withheld addresses show borough only | Fixed rules |
| Audit: "unclear" counts as wrong; Wilson 95% lower bound; stop after 3 iterations | Conservative; all rates are self-estimates |

## Steps
`python -m musicmap.display targets` → Actions `sitecheck@0/8 … @7/8` (~45 min, 16,058 URLs) → `build` (~4.5 min) →
`review` / `calibrate` (hard cases, once) → `audit:<k>` → `vetting` (100-venue sheet for a person).
`build` needs `data/dedupe/work/recs.parquet` (rebuild with `python -m musicmap.dedupe.prep` if missing).
Rebuilding is deterministic except tie order among equal-confidence *hidden* phones (13 of 152k rows differed in a check).

## Results
- Site check: 12,745 live, 1,256 redirected, 1,081 dead, 796 blocked (logged, not evaded), 93 parked.
  1,499 venues flagged possibly closed (best-supported site is parked or now names another business).
- Shown for all music candidates / businesses: name 55.9% / 52.6%, address + pin 20.6% / 28.0%,
  phone 14.6% / 20.1%, website 16.4% / 22.6%.
- **Self-audit, final (405 venues, 385 shown values; unclear = wrong):** name 93.2% [88.7–96.0], address 92.9%
  [85.3–96.7], phone 94.4% [84.9–98.1], website 91.2% [81.1–96.2]. Target 97% with lower bound ≥ 93% not met.
  Decided errors were rare (4 of 385); most misses are "unclear" single-source values.
- Outputs: `data/display/display_fields.parquet` (venue × field), `venue_display.parquet` (one row per venue, blanks
  where hidden; flags `possibly_closed`, `address_withheld`, `needs_review`), `site_checks.parquet`, `review/`,
  `vetting.csv`; DuckDB view `venue_map` (what the app reads).
- Vetting sheet for a person (100 venues): https://claude.ai/artifact/B6kEno4mGWtGQ6uWKoo3HJ
