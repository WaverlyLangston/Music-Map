# Venue display info — audit

**All rates are self-estimates.** The same model (Claude) wrote the rules and judged every sample, from the stored
values and the fetched homepage. Errors that it cannot recognise are invisible here. "Unclear" (a value that could
not be confirmed from the stored evidence) counts as **not correct**.

Target: shown values correct ≥ 97% per field, judged on the Wilson 95% lower bound ≥ 93%.
Stop after 3 iterations or 12 hours. **The target was not met after 3 iterations.**

## Samples

Each audit is a fresh stratified random sample of in-scope venues, stratified by entity kind × borough × source mix
(listing/reference-backed, open data/site only, government only), excluding venues of earlier audits. Every *shown*
field was judged correct / wrong / unclear. Judgements: `data/display/review/judgements.csv` (rounds `audit_1..3`);
summaries `audit_k.json`.

| Audit | Venues | Kinds (business / civic / event / org) | Shown values judged |
|---|---|---|---|
| 1 | 307 | 193 / 54 / 30 / 30 | 383 |
| 2 | 307 | 193 / 54 / 30 / 30 | 289 |
| 3 | 405 | 300 / 55 / 25 / 25 | 385 |

## Results

| Field | Audit 1 | Audit 2 | Audit 3 (final rules) |
|---|---|---|---|
| Name | 151/159 = 95.0% [90.4, 97.4] | 138/153 = 90.2% [84.5, 94.0] | 177/190 = 93.2% [88.7, 96.0] |
| Address | 73/77 = 94.8% [87.4, 98.0] | 51/54 = 94.4% [84.9, 98.1] | 78/84 = 92.9% [85.3, 96.7] |
| Phone | 48/56 = 85.7% [74.3, 92.6] | 39/44 = 88.6% [76.0, 95.1] | 51/54 = 94.4% [84.9, 98.1] |
| Website | 83/91 = 91.2% [83.6, 95.5] | 37/38 = 97.4% [86.5, 99.5] | 52/57 = 91.2% [81.1, 96.2] |

Wrong / unclear in audit 3: name 3 / 10, address 0 / 6, phone 0 / 3, website 1 / 4.
Excluding "unclear", decided precision in audit 3 is name 98.3%, address 100%, phone 100%, website 98.1%.
Even with zero errors, a lower bound of 93% needs about 51 shown values in a field; the per-field samples (54–190)
leave little room.

## Errors and what changed

- **Iteration 1 → 2:**
  - Name style bugs (all 4 wrong): all-caps site variant beating a mixed-case one ("Sc Event Staffing"), "PS148Q",
    a trailing "/" fragment, a 35-character IRS cut. Fixed.
  - Websites on lapsed domains now hosting SEO/DIY blogs (2) and a typo-squat domain (1): added the corroboration
    rule (phone/address on the page, or two independent sources) and raised the threshold to 0.75.
  - Phone "unclear" values were single-source numbers between 0.65 and 0.75: threshold raised to 0.75.
  - Address: a licence premises number one door off the theatre's address (Booth Theatre 220 vs 222 W 45th St).
- **Iteration 2 → 3:** casing borrowed from mixed-case variants ("iPic"); larger sample.
- **Iteration 3 residuals:** a JSON-LD name carrying a page tagline; "Avenue y"; a directory site's name used for an
  orphan site-only venue; an electrician's site matched by a similar name. All three name issues were fixed after the
  audit (not re-audited); site-only venues and Overture name-only listings are where most "unclear" values sit.

## Coverage (share of in-scope venues with the field shown)

| Field | Business | Civic | Event location | Organisation | All |
|---|---|---|---|---|---|
| Name | 52.6% | 17.5% | 83.9% | 40.9% | 55.9% |
| Address / pin | 28.0% | 12.6% | 0% | 0% | 20.6% |
| Phone | 20.1% | 4.1% | 0% | 0% | 14.6% |
| Website | 22.6% | 5.1% | 0% | 0% | 16.4% |

Coverage is reported, not targeted: blanks are acceptable.

## What a person should check (vetting sheet)

The 100-venue sheet lists, per venue, the four display values (hidden ones marked `[hidden]`), their confidence and
the top alternatives, with a correct / wrong / unclear dropdown per field. Music venues with the most evidence come
first, then a random spread over boroughs.
