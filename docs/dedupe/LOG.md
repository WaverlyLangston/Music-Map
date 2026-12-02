# Venue dedupe — running log

## Potential issues
- 2026-12-02: All audit rates are self-estimates. The same model built the pipeline and judged the samples, so errors it does not recognise are invisible to the audit.
- 2026-12-02: Neither target was met after 4 iterations. Residual duplicates are about 5.6% [3.6, 8.7] and false merges about 2.3% [1.0, 5.2]. The remaining errors are a long tail, not one fixable cause.
- 2026-12-02: Privacy: about 4.8k DCWP historical licences held by individuals became venues named after private people in iteration 1. Fixed in iteration 2 (role `private`, names not copied). Watch for this whenever a licence source is added.
- 2026-12-02: Privacy: some SLA rows name a person in the premises name ("ATTN: <person>"), and some licensees are sole proprietors named after themselves. These can still appear as venue names. A name-pattern filter is needed before anything is published.
- 2026-12-02: Privacy: Overture includes person-named businesses such as photographers, therapists and tutors (for example "Sara Gruen", "Julie Larson"). These are public business listings, but they are people's names; the app should only show music candidates.
- 2026-12-02: `venue_values.parquet` is about 76 MB. GitHub warns above 50 MB, and a few more fields would pass the 100 MB hard limit. Splitting it by field group or using LFS would avoid that.
- 2026-12-02: Overture lists Broadway shows and theatre companies at theatre addresses as separate places ("The Music Man" at the Winter Garden). These stay as separate venues, so a map would show several pins per theatre.
- 2026-12-02: Generic one- or two-word names from listings without addresses ("The Saint", "The House", "Studio") can't be placed and stay as their own locationless venues.
- 2026-12-02: Hotels, food halls, campuses and stadiums are where "one business" is least clear: hotel bars, concession stands, campus bookstores. Most remaining disagreement comes from these.
- 2026-12-02: Jacob Riis Beach (a locationless listing) is still attached to the Riis Houses NYCHA venue in Manhattan through name containment. Containment attach for non-parks listings has no place-type check.
- 2026-12-02: Status is unknown for 71% of venues. Only licences and some listings say whether a place is open or closed.
- 2026-12-02: The sampling seed is fixed, so the audit samples are not fully independent across iterations.
- 2026-12-02: The chain/group question went unanswered. The default is no link between locations of a chain; each location matches on its own.

## Went well
- 2026-12-02: Merging BIN, address, BBL and distance into one ordinal Splink comparison fixed the scoring of every same-building pair near 1. Model training then converged.
- 2026-12-02: Key profiling worked: stop-listing keys used at ≥3 locations, by ≥4 names, or spanning >300 m. It removed chain phones and websites, management-company emails and ticketing hosts without hand lists.
- 2026-12-02: Constrained clustering (cannot-links, a 150/300 m diameter, ≤2 BINs) refused 13k unions that connected components would have made.
- 2026-12-02: 520 in-session pair judgements were enough to calibrate a classifier for about 30k borderline pairs, with cross-validated precision 0.93 at the match threshold.
- 2026-12-02: Licence time spans separated successor businesses from duplicates. There are 44.7k successor pairs and 14.9k venues with a predecessor.
- 2026-12-02: Provenance is complete: every observation is in `links` exactly once, and every value is in `venue_values` with its sources and observation ids.
- 2026-12-02: The audits found generic parks permit-area names merged across parks, and parks features absorbed into businesses named after them. Both were fixed.

## Could be improved
- 2026-12-02: Add an outlet/room rule: a business with a parent at the same premises (hotel bar, aquarium cafeteria, CVS Photo, casino service bars) should attach as a room. This is the largest remaining residual class.
- 2026-12-02: Broaden the additional-bar regex. It missed "(BASEMENT ADD BAR)", and similar SLA forms probably exist.
- 2026-12-02: Treat the same normalised name from the same source at the same address as a match. Near-copies like USCG Auxiliary ×2 are cheap to catch.
- 2026-12-02: Clean Big Apple Jazz and similar schedule-text names more aggressively. Names that are only punctuation or start with ")" should become placeholders.
- 2026-12-02: Containment attach should reject a match when the extra tokens name a place type ("beach", "park", "pier", "garden").
- 2026-12-02: The audit should sample music candidates separately with their own targets, since they are what the app shows.
- 2026-12-02: Splink m/u values were trained on key links that lean towards easy pairs. A second EM pass on borderline pairs, or more labels, would sharpen the middle band.
- 2026-12-02: Stage timing: a full rebuild takes about 10 minutes locally. The merge step dominates, and it was rewritten to stream after running out of memory.
