# refresh-2026-12-28: full pipeline refresh, December 27 – February 28

**Live since 2026-12-29** (Waverly). The map it replaced is kept in `data/snapshots/live-2026-12-27/` and at commit `0f03451` on `main`.

| | Live map | New run |
|---|---|---|
| Shows | 3,403 | 4,511 |
| Venues with a show | 173 | 242 |
| Shows with 2+ agreeing sources | 1,549 | 2,416 |
| Shows whose link is known dead | 51 | 0 |
| Shows with a price | 1,774 | 2,418 |

3,275 shows are in both; 1,236 added, 128 dropped.

- [performance.md](performance.md), `shows_changed.csv`, `venues_changed.csv`: new run against the live map
- [collector-health.md](collector-health.md): every source, reader and venue
- [spot-check.md](spot-check.md): 36 shows checked against venue sites
- `held-date-conflicts.csv`: 59 shows held only because sources disagree on the date
- [run-log.md](run-log.md): what ran, rules added

Artist cards: 198, up from 162 (57 new matches, each reviewed). The MusicBrainz name search ran out of time or was rate limited for about 510 more candidate artists, so they have no card yet; 64 of those lack only that check.

## Decisions (Waverly, 2026-12-29)
1. **Go live?** Yes, 2026-12-29, on her instruction.
2. **Five Spot Jazz.** Cannot be repaired within the rules: its rebuilt site loads shows from SquadUP, which disallows automated reading and answered with a bot check. Reader off; the print listing covers its nights. Left as is for now (Waverly); on the collector review list for repair.
3. **OpenStreetMap.** Repaired. OpenStreetMap does not disallow us; Geofabrik, the separate company we downloaded from, does. We now use OpenStreetMap's own file. 94 new places wait for the next venue rebuild.
4. **TicketWeb.** Reader passed its second check on 2026-12-30 (recall 99.7%, stable, no wrong field; [retest.md](retest.md)). The map rebuilt with it is on this branch only, **not live**: 4,507 shows at 241 venues. It loses a few real shows at Berlin and Birdland, so fixes are proposed first; **waiting for Waverly**. The table above is the live map; `performance.md`, `collector-health.md` and the CSV files now describe this rebuild.
5. **Possible duplicate venues.** With Waverly: [Sheet](https://claude.ai/artifact/N1hYHcZuGNL68M6VPKTn3x). Nothing merged.
6. **Links.** Venue pages are fine; ticket links when they work (`docs/events/link-rules.md`).

Problem collectors: [collector review list](../../venuesites/collector-review.md).

## Known gaps
- TBA-only and unnamed nights are left off. Five Kaufman Music Center shows are held because two names compete for the hall; five Smoke "Countdown" festival nights and a few Marilyn Maye shows at Birdland are held by the music filter.
- About a dozen nights may show the same act twice, once without a time (mostly Five Spot jam sessions).
- Purgatory fell from 12 shows to 6; its own site could not be found, so this is unexplained.
