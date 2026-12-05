# Event deduplication — LOG

## Potential issues
- 2026-12-03: Residual duplicates 3.1% (upper bound 5.3%) — just above the 3% target after the 4-iteration stop.
- 2026-12-03: JALC listings on DoNYC ("Jazz at Lincoln Center", 20:00) vs NYC Jazz Record ("Dizzy's Club", 19:00) are often not merged; the umbrella alias exists but the one-hour gap plus parsed-title performers block it.
- 2026-12-03: NYC Jazz Record rows with an empty venue (Birdland Theater shows) have venue level −1 and rarely match.
- 2026-12-03: Songkick publishes placeholder clock times (03:30, 06:00, 09:00, 12:00) on some shows; a second Songkick row at the real time is then kept apart by the same-source guard.
- 2026-12-03: Songkick lists every Mezzrow set as "Bill Cunliffe @ Mezzrow"; handled as a noisy headliner, but those rows carry no real performer.
- 2026-12-03: Same-source double listings with near-identical titles (Eventbrite rooftop parties, Hunk-O-Mania, Dice NYE variants) stay separate under Waverly's exact-title rule.
- 2026-12-03: Multi-act bills (AACM at Roulette) can merge with one set; festival detection needs a lineup, which DoNYC often lacks.
- 2026-12-03: Two-night runs listed once by an aggregator produce "unmerged date candidate" conflicts that are really separate nights (11 of 26 conflicts).
- 2026-12-03: The calibration file for iteration 3 was written as calibration_1.json (script run without the iteration argument); iteration 4 is correct.
- 2026-12-03: Incremental runs are designed (registry + saved Splink model + labels) but not coded; reruns are full rebuilds.
- 2026-12-03: git remote reports "This repository moved" (same URL, case change); pushes still succeed.

## Went well
- 2026-12-03: Ordered rules with cannot-links plus a classifier on Claude labels kept false merges ≤1% from iteration 2 on.
- 2026-12-03: The same-source guard in clustering (only explicit edges may join two clusters holding the same source) removed chained merges through umbrella venues.
- 2026-12-03: Link-key profiling (≤2 nights, ≤6 observations, no source reuse) separated real event links from venue ticket pages and festival passes.
- 2026-12-03: The Eventbrite series-page = API-occurrence rule resolved most Eventbrite cross-feed duplicates.
- 2026-12-03: "Some source lists the act twice that night" distinguished real early/late sets from two sources disagreeing on the clock at jazz clubs.
- 2026-12-03: Club Free Time `Z` times checked against Eventbrite/DoNYC (2/2) are genuine UTC; no correction needed.
- 2026-12-03: Every observation appears exactly once in links.parquet (9,830/9,830); all committed files < 2 MB.

## Could be improved
- 2026-12-03: Add venue aliases JALC ↔ Dizzy's Club / Appel Room with a ±60 min window for that pair of sources.
- 2026-12-03: Treat Songkick times at 03:30/06:00/09:00/12:00 as date-only before matching.
- 2026-12-03: Let a date-only or placeholder-time row join a cluster that already holds its source when titles are equal (Lightscape, Songkick).
- 2026-12-03: Detect multi-act bills by title ("Celebrating…", "Festival", "presents … with") even without a lineup.
- 2026-12-03: Code the incremental mode and run it on the next weekly collection.
- 2026-12-03: An independent human spot-check of ~100 events would replace the self-estimates.
