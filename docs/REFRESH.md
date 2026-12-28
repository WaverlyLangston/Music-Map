Full pipeline refresh of WaverlyLangston/Music-Map, run name refresh-2026-12-28.

GOAL
Re-collect and re-process every source from scratch for tonight through Feb 28, 2027, as a separate, clean run. Compare it with an archived copy of the current map to judge how the pipeline performs after all our improvements. Accuracy comes first.

HOW TO WORK
- Work autonomously. Do the heavy work with GitHub Actions and Python scripts, and read their summaries, not raw data, to keep Claude usage low.
- Use agents where they help quality or efficiency, especially parallel checks of new venues and spot checks against venue sites.
- After each stage, post a brief check-in: what ran, counts, anything odd.
- Pause and wait for me if a test fails, a source's show count drops by half or more against the archive, a step would mean getting around a site's block, or a choice changes the plan.
- Do NOT publish to the live site. The new data waits for my review.
- Set up no schedules of any kind.
- Start by reading docs/START-HERE.md, docs/QUEUE.md, docs/events/link-rules.md and docs/venuesites/feed-discovery-2026-12-25.md. Take the rebuild lock and reserve the run in QUEUE.md.

STAGE 0: PREP
- Archive the current app data file and stored reads as a snapshot OUTSIDE the archive folder the export reads, so the two runs never mix.
- Add scikit-learn and geopandas to the install list.
- Set the window file to start tonight (the run's start) and end Feb 28, 2027.

STAGE 1: VENUES
- Refresh the venue list, addresses and reader assignments.
- Approve and include these draft venues:
  A: The Stone, First Unitarian, Gramercy Theatre, Irving Plaza (fix the false "postponed" first), Xanadu, Somewhere Nowhere, Unveiled.
  B: Flairmaison, Trinity Lutheran, Advent Lutheran, Black Spectrum, Christ and St. Stephen's, Smoky Mary's, The RAT, Brooklyn Society for Ethical Culture. Fix their known wrong or missing values first.
  C: Ace Hotel, Cabrini Shrine, Dream Downtown, Kaufman Center. Try them and record the result. Don't get around any block.
  D: Seeds, Arthur's Tavern, Common Ground, H0l0, Hostos, Moondog HiFi, St. Monica, Symphony Space, Zurcher, Apollo, Crown Hill, Kvartira, Red Room at KGB, Urbane Arts.
  Also Irish Rep. Exclude The Stone Pony.
- Run each new venue through accept.py, plus an agent check of its shows against the venue's own site.

STAGE 2: COLLECTION
- run_events.sh (two passes, then geocode and summary), then run_venuesites.sh collect and venuesite emit.
- Try every source and venue, including ones blocked before. Keep reading DICE and Pacha.

STAGE 3: LINK CHECK (new position, keep for future runs)
- Build and test a link check that runs right after collection. Mark each listing live, dead or unchecked. Unchecked is unknown, not dead.
- Matching counts only live and unchecked listings as support. The link step picks among live links.
- Turn on the link rules in config/link_rules.json.

STAGE 4: CHECKS, CLEANING AND MATCHING
- Venue site compare, two-run stability check, scraper score.
- eventdedupe_all.sh. Dates must agree for a match. Date conflicts stay off the map unless the ticket page confirms a date.

STAGE 5: DISPLAY AND EXPORT
- targets, description check, eventdisplay_all.sh, run_linking.sh, performers, then run_linking.sh again. Build the app data file, but don't push it live.

STAGE 6: REPORTS (save in docs/refresh/refresh-2026-12-28/)
- Collector health: every source, reader and venue marked working, limited (with the reason, like stopping at 30 pages or DICE's first 30 shows) or not working, with show counts next to the archive's.
- Performance comparison, new run vs archive: shows, venues, boroughs, shows with 2+ agreeing sources, dead links, date conflicts, and shows added, dropped or changed by venue.
- Agent spot check of a sample of shows against venue sites.

WHEN DONE
Post a brief final report: headline numbers, biggest changes, what didn't work, and what needs my decision. Then wait for my review before anything goes live.
