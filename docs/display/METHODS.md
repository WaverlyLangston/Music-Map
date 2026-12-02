# Venue display info — methods

Chooses the **name, address, phone and website** (plus pin coordinates) that the map shows for each music-candidate
venue of the dedupe. A blank is better than a wrong value: every chosen value is stored with a confidence, its
sources and a reason, and is shown only at or above a calibrated threshold.

All quality numbers here are **self-estimates**: Claude wrote the rules and also judged the review and audit samples.
No person has checked them yet (see the vetting sheet).

## Inputs and outputs

- **Inputs (read-only):** `data/dedupe/venues.parquet`, `venue_values.parquet`, `links.parquet`,
  `data/collect/observations/*.parquet`, and the dedupe's normalised records (`data/dedupe/work/recs.parquet`,
  rebuilt by `python -m musicmap.dedupe.prep` in ~45 s if missing).
- **Scope:** `music_candidate = true`: 30,400 venues — 21,900 business, 5,205 event_location, 2,218 organization_only,
  1,077 outdoor_or_civic_place.
- **Outputs (`data/display/`):**
  - `display_fields.parquet`: one row per venue × field (`name`, `address`, `phone`, `website`, `coords`) with
    `value`, `display_value`, `confidence`, `show`, `sources`, `obs_ids`, `method` (rule / fetch_confirmed), `reason`,
    `alternatives_n`.
  - `venue_display.parquet`: one row per venue; display values blank where `show` is false, coordinates, kind,
    status, per-field confidence, flags `possibly_closed`, `address_withheld`, `needs_review`, `person_named`.
  - `site_checks.parquet`: one row per checked URL (status, final URL, redirect chain, robots, title, JSON-LD
    name/address/phone, tel: links, fax numbers, footer address, parked flag, fetched_at).
  - `display.duckdb` (gitignored): the three tables and the view `venue_map` (what the app reads: business and civic
    venues with a shown name and a pin, or a withheld address). Types are TEXT / DOUBLE / BOOLEAN / TEXT[].
  - `review/`: hard-case sample, all judgements (`judgements.csv`), thresholds, audit samples and summaries.
  - `vetting.csv`: the 100-venue vetting sheet's rows.
- **Code:** `musicmap/display/` — `candidates.py` (candidate values), `addr.py` (address parsing), `names.py`
  (cleaning, person names, styling), `score.py` (per-field scoring), `sitecheck.py` (fetcher), `build.py` (outputs),
  `review.py`, `audit.py`, `vetting.py`.

## Rebuild

```
python -m musicmap.display targets          # candidate websites -> data/display/site_targets.parquet
# fetch: push "sitecheck@0/8 … sitecheck@7/8" as the first line of triggers/display.txt (workflow `display`)
python -m musicmap.display build            # ~4.5 min locally
python -m musicmap.display vetting
python -m musicmap.display audit:draw<k>    # fresh audit sample; audit:summary<k> after judging
```

## The website check (GitHub Actions, workflow `display`)

- 16,058 distinct candidate URLs of in-scope business and civic venues (platform hosts dropped), 8 shards by host
  hash, 8 threads per job, about 45 minutes.
- Per URL: robots.txt checked on **every redirect hop**; ≥2 s per host; crawl-delay > 20 s skipped and logged;
  401/403/405/429 and captcha pages logged as blocked and never retried another way. Redirects followed by hand (≤6).
- Homepage only: `<title>`, `og:site_name`, JSON-LD Organization/LocalBusiness/MusicVenue/Place (most specific node
  with an address first), schema.org microdata, `tel:` links (a `tel:` next to "fax" is a fax), fax numbers in
  text, a footer address, and parked / for-sale markers.
- The collection's same-day `venue_sites` crawl is kept as a fallback check for URLs the fresh check did not cover.

## How each field is chosen

Common shape (POI-conflation practice): candidates are grouped into distinct values; each **independent source**
contributes the best weight it gives that value (no double counting); agreement across sources adds up; field-specific
penalties and hard rejects apply; then

`confidence = (1 − e^(−k·top)) · (0.45 + 0.55 · top / (top + rival))`

where `rival` is the best clearly different value. Overture rows are weighted by their own existence confidence
(×(0.4 + 0.6·c)), since Overture's accuracy rises with that score.

### Name
- **Candidates:** name, DBA, alt names and legal names of every linked observation; the venue's own site through
  JSON-LD / og:site_name / title segments (a site name counts as support for a matching group, and is the candidate
  itself only for site-only venues). Collected `venue_sites` names count only when they came from JSON-LD.
- **Source trust:** own site 1.0 > curated listings 0.85 > MusicBrainz/Wikipedia 0.75 > OSM/Overture 0.6 >
  current licences 0.5 > historical licences 0.3; civic sources 1.0 for parks/libraries; org registries 0.6 for
  organisation-only. Legal entity names (LLC/Inc/Corp) count ×0.3, and ×0.3 again when a trade name exists.
- **Penalties / drops:** licence placeholders ("ADDL BAR 2ND FLOOR", "(CONFERENCE ROOM)"), schedule/RIP text (cleaned),
  generic names, address-like names, room suffixes and sub-areas ("…, Building 120", "… - McDonald Avenue"), show
  names "at the X Theatre", Overture company/show categories, truncated IRS names, person names.
- **Style:** the venue's own form (site title segment > mixed-case listing/OSM/Overture > others); all-caps and
  all-lowercase fixed with a title-caser that keeps acronyms, PS numbers and possessives; casing borrowed from any
  mixed-case variant ("iPic"); legal suffixes dropped ("Company" kept); "The" only if the venue uses it; inverted
  licence articles ("LEASH,THE") and NYSCA "^The" repaired. The original is kept in `value`/alternatives.

### Address
- **Parsing:** re-parsed in `addr.py` (the dedupe's unit regex eats street names that begin with "Ste"/"Fl"; see LOG).
  Geocoder label first when the geocode is trusted, then the source street. Queens house numbers hyphenated.
- **Trust:** civic 0.9, licences (premises) 0.8, listings 0.8, site 0.8 (0.3 if the site does not name the venue),
  OSM/Overture 0.6, org registries 0.25 (mailing), building rows 0.3; ×0.6 without a trusted geocode. Values in the
  same building (BIN) lend each other half their support.
- **Form:** house number + street, a floor only when it helps ("2nd Fl"; suites, PMBs and apartments dropped),
  city by borough (Manhattan → New York), ZIP. Pin = median of the trusted geocodes of the chosen value.
- **Flags:** outside NYC, several buildings, > 150 m from the venue's coordinates.
- **Privacy:** any DIY "DM for address" row withholds the address (borough only, no pin); organisation-only venues
  whose only addresses come from IRS/DCLA/NYSCA/DOS registries are not shown (often residences).

### Phone
- Stored E.164, shown `(212) 555-0100`. Trust: own site 1.0 (0.35 if the site does not name the venue or is a chain
  homepage; crawl and fresh check count as one source), listings 0.8, OSM/Overture 0.6, DOHMH 0.45, DCWP 0.4.
- **Rejected:** stop-listed numbers (key used at ≥3 locations, by ≥4 name groups, or across > 300 m), fax numbers,
  toll-free numbers not on the venue's site, single-source out-of-area numbers, single-source numbers that another
  venue also has. Toll-free numbers that are allowed count ×0.7. Person-named entities and closed venues: hidden.

### Website
- Platform, aggregator, ticketing and link-in-bio hosts are never candidates (Linktree, Eventbrite, Dice, Yelp,
  Facebook/Instagram, ATG Tickets, Telecharge, …). A redirect to such a host keeps the venue's own domain.
- **Rejected:** a homepage shared by ≥3 venues (chain/hotel/management), dead (404/410/5xx/DNS), parked or for sale,
  and sites whose JSON-LD / og:site_name names an unrelated business or whose page is gambling/spam. A
  redirect to another host counts only if the final page names the venue; foreign country domains ×0.3.
- **Confirmation:** live and the page names the chosen venue name (or a near-identical alternative): +1.0; showing
  the venue's phone or street address: +0.5. A name-only match from a single collected source is capped at 0.74,
  because lapsed domains often keep the brand in the title.
- **Form:** the final URL after redirects (https where served, tracking parameters removed); the homepage for a
  single-tenant host, the location page for multi-tenant hosts (nypl.org, nycgovparks.org, lincolncenter.org …).
- **Possibly closed:** set when the venue's best-supported site is parked or now names another business.
  `status` is not changed.

## Calibration

1. **Hard-case review** (298 cases judged in-session: 80 conflicting names, 75 phones without agreement, 73 sites
   disagreeing with the collected data, 70 addresses > 150 m apart or across buildings) drove ~20 rule fixes. The
   initial thresholds were the lowest confidences with no wrong value at or above them (name 0.68, address 0.62,
   phone 0.65, website 0.61). Hard cases are too few for a Wilson bound of 0.93 at any threshold.
2. **Audit 1** raised phone to 0.75, address to 0.70 and website to 0.75 (with the corroboration rule), the lowest
   values at which every non-correct audited value fell below the line.
3. Event-location and organisation-only names (not map pins) show at ≥ 0.3 if clean and not a person's name.

| Field | Threshold |
|---|---|
| Name (business, civic) | 0.68 |
| Name (event location, organisation) | 0.30 |
| Address / pin | 0.70 |
| Phone | 0.75 |
| Website | 0.75 |

## Research notes

- **Overture:** `confidence` is an existence score per place; a field sample in Salvador found 63% correct overall,
  81% at ≥ 0.6 and 95% at ≥ 0.9 — used here to scale Overture's weight, not as a filter by itself.
- **OpenPOIs (OSM × Overture):** per-POI confidences calibrated on a verified validation sample, so scores read as
  probabilities — the same idea as calibrating thresholds on judged samples here.
- **Conflation literature** (Hootenanny POI-to-POI; McKenzie et al.; POI conflation reviews): matching and merging
  are separate steps; attribute merging chooses per attribute by source reliability, agreement and recency, which is
  the model here. Recency enters through current vs historical licences and status.
- **Lapsed domains** are the main failure for websites: squatters keep the venue's name in the title, so a name-only
  match is not enough evidence on its own.
