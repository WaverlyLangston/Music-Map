# Venue display info — running log

## Potential issues
- 2026-12-02: All precision figures are self-estimates; Claude wrote the rules and judged every sample. Many "unclear" verdicts are single-source values Claude could not confirm, which a person may well find correct.
- 2026-12-02: The 97% / Wilson-93% target was not met in 3 iterations (final: name 93.2%, address 92.9%, phone 94.4%, website 91.2%, unclear counted as wrong).
- 2026-12-02: Dedupe bug found: `musicmap/dedupe/norm.py` UNIT_RX has no word boundary after the unit keyword, so "Steinway St" normalises to "st" and "Flatbush Ave" to "ave" (also Sterling, Stewart, Flushing, Florence…). Address keys and same-address rules in the dedupe may have merged different venues on such streets. The display stage re-parses addresses; the dedupe itself is untouched.
- 2026-12-02: Lapsed domains keep the venue's name in their title (SEO blogs, gambling, condo sales). About 1.2k sites now name another business; 1,499 venues are flagged possibly closed. Name-only website matches are capped below the threshold.
- 2026-12-02: Orphan site-only venues (a crawled site the dedupe did not attach to its venue) get their name from the site itself; they may duplicate a real venue and are a source of "unclear" names.
- 2026-12-02: Overture name-only listings outside NYC (Adler Planetarium, a Hebden Bridge pub, LI Stereo Garden) carry correct names but no NYC pin; they are excluded from `venue_map` by having no pin.
- 2026-12-02: Dedupe false merges surface here as conflicting names (Terminal 5 with Music Hall of Williamsburg; two UN missions; hotel outlets). The display picks one name; it cannot split a venue.
- 2026-12-02: Civic places show a name for only 17.5%: one parks record alone scores 0.67, under the 0.68 threshold.
- 2026-12-02: Person-name detection uses a first-name list plus venue words; 100 entities are treated as person-named and their contacts hidden. Some professional listings (a cantor, an author) still show a person's name where a listing or the person's own site backs it.
- 2026-12-02: Phone mobility cannot be seen in US numbers; licence-only phones (often owners' mobiles) are below threshold by construction.
- 2026-12-02: Post-audit fixes (tagline split, "Avenue Y", directory names, ticketing redirects such as kingstheatre.com → ATG) were not re-audited.

## Went well
- 2026-12-02: The site check ran in GitHub Actions in ~45 minutes for 16,058 URLs with robots checked on every redirect hop; 796 blocked sites logged, none evaded.
- 2026-12-02: Reusing the dedupe's normalised records and key profiles made candidates and stop-lists cheap; a full build takes ~4.5 minutes locally.
- 2026-12-02: The hard-case review found most systematic errors before any audit: licence placeholders, legal names, address-like names, show names at theatres, double-counted site phones, chain homepages, wrong-page checks on multi-tenant hosts.
- 2026-12-02: Decided errors are rare in the final audit (name 3, address 0, phone 0, website 1 of 385 shown values).
- 2026-12-02: Every value keeps its sources, observation ids and a reason, so hidden values can be shown later by lowering a threshold without rerunning.

## Could be improved
- 2026-12-02: Fix the dedupe's UNIT_RX word boundary and rerun the dedupe; then rerun display.
- 2026-12-02: A per-person vetting of the 100-venue sheet would turn "unclear" into decided verdicts and give an independent precision estimate.
- 2026-12-02: Fetch a venue's contact/about page when the homepage lacks phone or address; corroboration would lift website and phone coverage.
- 2026-12-02: Use domain registration age or Wayback history to spot lapsed domains instead of the name-only cap.
- 2026-12-02: Calibrate thresholds per entity kind (civic places are under-shown) and per source mix.
- 2026-12-02: Attach orphan site-only venues back to their real venue in the dedupe.
- 2026-12-02: Add neighbourhood (NTA) for withheld addresses instead of borough only.
