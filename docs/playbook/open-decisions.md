# Open decisions

Questions that would change the output, waiting on Waverly. Defaults in use are noted.

| # | Question | Default used in run 1 | Affects |
|---|---|---|---|
| 1 | **Chains and groups:** should locations of one chain or restaurant group that share a phone or website be linked (e.g. a `group_id`)? | No link; each location matches on its own, shared keys are stop-listed | Dedupe |
| 2 | **Vetting labels:** label the 100-venue display vetting sheet (four display values next to top alternatives). It is the only independent quality check. | Unlabelled; all precision figures are self-estimates | Display thresholds, all reported rates |
| 3 | **Dedupe human sample:** label a small residual-duplicate / false-merge sample (could reuse `data/dedupe/audit/`) | Self-audit only | Dedupe targets |
| 4 | **Rerun order after fixes:** fix `UNIT_RX` and the other "fix first" items, then rerun dedupe → display? | Not yet rerun | All of stage 2–3 |
| 5 | **API keys:** stay key-free? A free Ticketmaster key was ruled out by the no-Ticketmaster rule; other free keys (setlist.fm, Foursquare, Yelp) were never tried | No keys | Collection coverage |
| 6 | **Coverage vs precision:** keep "blank beats wrong" (97% target), or add a best-guess mode with a lower bar? | Blank beats wrong | What users see |
| 7 | **Large file:** split `venue_values.parquet` (~76 MB) or move it to Git LFS? | Single file | Repo health |
| 8 | **Theatre productions** listed as places by Overture: drop, or fold into the theatre? | Kept as separate venues | Dedupe, map pins |

Settled already: single-source out-of-area phones are hidden (display prompt); scope of dedupe is everything;
display covers music candidates only.
- **Event display (2026-12-03):** DJ-led club nights without vinyl/composer/live evidence are classed out — keep? Outside-NYC events are `out` — drop them at collection instead? Grey areas (Nutcracker/ballet with orchestra, opera, Lessons & Carols, drag/cabaret with singing, piano-bar singalongs) sit in borderline — in or out? Label the event vetting sheet https://claude.ai/artifact/9zWCbnobjzKEhZxrvLtai2.
