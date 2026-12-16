# Venue sites — open decisions (for Waverly)

> **Retired 2026-12-16.** Open items now live in [docs/QUEUE.md](../QUEUE.md); this file stays as the detail behind them. Add nothing new here.

1. **`PRIVATE_DATA_TOKEN`** — set and working (round 2; it was wrongly listed as missing). The workflow pushes raw pages, descriptions and bios to `Music-Map-private/venuesites/`
   only if this repo secret exists (a fine-grained token with write access to Music-Map-private). Without it they go
   to a 90-day Actions artifact, and reparsing from cache needs a refetch.
2. **Venues that can't be collected within the rules** — Groove and Sour Mouse (Wix "Events Calendar" app needs a
   per-visitor token; its API is robots-disallowed), Zinc Bar (403 to Actions), Brooklyn Bowl (429), Juilliard (403),
   The Bell House (429), TV Eye (403). Options: leave to the aggregators, ask the venues for a feed, or add the venue's
   ticket page as a curated third-party source (`data/curated/venue_sources.csv`).
3. **Bar LunAtico** — the rest of the month is only in a robots-disallowed API; `/music` shows ~15 nights ahead, so a
   run after mid-month completes December. Run it twice a month, or accept partial coverage?
4. **Expanded recurring shows** — Five Spot "EVERY MONDAY" and Village Vanguard "Every Monday Night" become one row per
   remaining Monday (the page gives no dates). Keep, or keep only dated listings?
5. **Sidemen** — SmallsLIVE/Django/JALC line-ups list every player; they are kept as `band` and not sent to the
   performer pipeline as acts. Send them later as band members of the leader?
6. **Prices the venue site doesn't show** (SmallsLIVE, Cellar Dog, Terra Blues, Vanguard): the linked TicketWeb /
   SquadUp pages have them. Follow the venue's own ticket link for price (more requests, third-party data), or leave
   price to the event pipeline's TicketWeb collector?
7. **Third-party duplication** — Cafe Wha? is read from its Eventbrite organizer page (linked from its site), which the
   event pipeline's Eventbrite API also covers. Keep both (the venue-site copy carries the venue id), or drop it if the
   dedupe shows it adds nothing (tracked in `data/venuesites/runs/*` requests/seconds)?
8. **Vetting sheet labels** — see the Sheet; corrections go to `data/curated/events.csv`.

9. **Acceptance bound** — venues were accepted on point estimates (100% recall and precision on samples of 18–109)
   with Wilson 95% intervals reported; lower precision bounds are ~0.87–0.90. A strict "lower bound ≥ 97%" needs ~120
   checked events per venue. Keep the point-estimate rule, or re-check with bigger samples?
10. **Two conflict groups** (see `integration-report.md`): Smalls jam sessions shown *Free* (subtitle "no cover", no
   ticket link) where one source says $40; Cafe Wha? New Year's Eve shows the venue's lowest price ($25.95) where
   sellers show ranges up to $1,116. Confirm, or add a curated row.

## Round 2 (2026-12-11)
11. **[Decided 12-12: keep as is; slice TicketWeb pulls once checks run regularly]** **SmallsLIVE prices under VS4** — with the venue page authoritative, SmallsLIVE price coverage on the map fell
    from ~85% to ~4% (Mezzrow 79% → 11%, Jazzcultural 45% → 9%): the old prices came from aggregators, and the
    exception (the event's own TicketWeb page) needs those pages fetched. The event pipeline's TicketWeb collector
    got a 403 from TicketWeb after ~30 of 699 pages and stopped (bot block; left blocked). Options: keep VS4 as is
    (no price shown), fetch TicketWeb pages slowly over several runs (checkpointed; may keep hitting 403), or allow
    aggregator prices for these rooms when they agree with each other.
12. **[Decided 12-12: not an album release; type stays empty]** **Berlin "Album Listening Party"** — count it as `album_release`, or keep the type empty (only "release" words
    count now)?
13. **[Decided 12-12: read the event image carousel]** **Five Spot NYE** — dropped from the venue page in the latest runs (the site removed it on Dec 11, by the run
    notes); the checker's Dec 10 copy still had it. Re-check on the next run.
14. **[Decided 12-12: Basement and Rubulad moved up by hand]** **Group A pool and calibration** — see the Phase 2 list in the round 2 report: Basement and Rubulad rank low
    because no signal sees their December volume (Dice widget / no calendar page).
