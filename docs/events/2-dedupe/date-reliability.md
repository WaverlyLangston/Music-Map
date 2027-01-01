# Per-source date and time reliability (self-measured)

Each source's date and start time compared with the event's own ticketing page (Eventbrite, Dice,
Resident Advisor, Humanitix, Partiful) when that page is in the same deduplicated event. Offsets are
source minus ticketing page, in minutes. `alt within 30` is Club Free Time's raw clock read as local time
instead of UTC. These are self-estimates from merged events (a wrong merge would show up as a
disagreement), not an independent check.

| Source | Events compared | Same date | With both times | Start within 30 min | Median offset | Earlier ≥45 min | Later ≥45 min | Alt clock within 30 |
|---|---|---|---|---|---|---|---|---|
| venue_site | 2172 | 100% | 2113 | 99% | +0 | 0% | 0% |  |
| songkick | 923 | 100% | 913 | 98% | +0 | 1% | 1% |  |
| donyc | 901 | 100% | 901 | 97% | +0 | 2% | 1% |  |
| allevents | 778 | 100% | 0 |  |  |  |  |  |
| ohmyrockness | 309 | 100% | 309 | 93% | +0 | 4% | 3% |  |
| nycjazzrecord | 275 | 100% | 140 | 99% | +0 | 0% | 1% |  |
| brooklynpaper_events | 28 | 100% | 28 | 100% | +0 | 0% | 0% |  |
| nycnoise | 26 | 100% | 26 | 100% | +0 | 0% | 0% |  |
| jambase | 18 | 100% | 18 | 89% | +0 | 0% | 11% |  |
| amny_events | 1 | 100% | 0 |  |  |  |  |  |

## Conflicts inside merged events, by type and source

| Field | Type | Count | Sources involved (top) |
|---|---|---|---|
| date | unmerged_candidate | 14 | venue_site 10, donyc 6, ohmyrockness 2, brooklynpaper_events 2 |
| start | am_pm_swap | 1 | ohmyrockness 1, venue_site 1 |
| start | other | 6 | venue_site 4, songkick 2, eventbrite_api 2, eventbrite 2 |
| start | utc_offset | 2 | donyc 1, ohmyrockness 1, venue_site 1, nycjazzrecord 1 |
