# Per-source date and time reliability (self-measured)

Each source's date and start time compared with the event's own ticketing page (Eventbrite, Dice,
Resident Advisor, Humanitix, Partiful) when that page is in the same deduplicated event. Offsets are
source minus ticketing page, in minutes. `alt within 30` is Club Free Time's raw clock read as local time
instead of UTC. These are self-estimates from merged events (a wrong merge would show up as a
disagreement), not an independent check.

| Source | Events compared | Same date | With both times | Start within 30 min | Median offset | Earlier ≥45 min | Later ≥45 min | Alt clock within 30 |
|---|---|---|---|---|---|---|---|---|
| donyc | 457 | 100% | 456 | 98% | +0 | 1% | 2% |  |
| venue_site | 332 | 100% | 331 | 100% | +0 | 0% | 0% |  |
| songkick | 241 | 100% | 236 | 98% | +0 | 1% | 1% |  |
| allevents | 183 | 100% | 0 |  |  |  |  |  |
| ohmyrockness | 165 | 100% | 165 | 95% | +0 | 1% | 4% |  |
| nycnoise | 4 | 100% | 4 | 100% | +0 | 0% | 0% |  |

## Conflicts inside merged events, by type and source

| Field | Type | Count | Sources involved (top) |
|---|---|---|---|
| date | other_date | 6 | donyc 4, venue_site 4, eventbrite_api 2, eventbrite 2 |
| date | unmerged_candidate | 25 | venue_site 20, donyc 15, songkick 11, eventbrite_api 2 |
| start | other | 3 | songkick 3, donyc 2, venue_site 1 |
