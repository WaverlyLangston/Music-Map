# refresh-2026-12-28: full pipeline refresh, December 27 – February 28

**Nothing is live.** Everything is on branch `refresh-2026-12-28`; the new app file is `app/public/data/app/app.json` there. The live map's data is kept in `data/snapshots/live-2026-12-27/`.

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

## Decisions for Waverly
1. **Go live?** Merging the branch to `main` deploys the new map.
2. **Five Spot Jazz.** Its new calendar loads from SquadUP, whose robots rules refuse automated fetching, so the venue's own reader stays off. The monthly print listing covers its nights. Leave it, or ask the venue?
3. **OpenStreetMap.** Its download host now disallows automated access. The December 2 records were kept. Find another allowed source?
4. **TicketWeb.** Its search and venue pages answered again on the retest. Build a reader?
5. **Possible duplicate venues.** 1,556 groups are listed in `data/dedupe/possible_duplicates.csv`; none were merged.
6. **Link side effects** in `docs/events/link-rules.md`: some shows now link to the venue's page because their ticket site cannot be read.

## Known gaps
- TBA-only and unnamed nights are left off. Five Kaufman Music Center shows are held because two names compete for the hall; five Smoke "Countdown" festival nights and a few Marilyn Maye shows at Birdland are held by the music filter.
- About a dozen nights may show the same act twice, once without a time (mostly Five Spot jam sessions).
- Purgatory fell from 12 shows to 6; its own site could not be found, so this is unexplained.
