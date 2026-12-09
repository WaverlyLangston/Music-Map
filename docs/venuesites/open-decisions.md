# Venue sites — open decisions (for Waverly)

1. **`PRIVATE_DATA_TOKEN`** — the workflow pushes raw pages, descriptions and bios to `Music-Map-private/venuesites/`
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
