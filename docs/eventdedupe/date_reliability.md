# Per-source date and time reliability (self-measured)

Each source's date and start time compared with the event's own ticketing page (Eventbrite, Dice,
Resident Advisor, Humanitix, Partiful) when that page is in the same deduplicated event. Offsets are
source minus ticketing page, in minutes. `alt within 30` is Club Free Time's raw clock read as local time
instead of UTC. These are self-estimates from merged events (a wrong merge would show up as a
disagreement), not an independent check.

| Source | Events compared | Same date | With both times | Start within 30 min | Median offset | Earlier ≥45 min | Later ≥45 min | Alt clock within 30 |
|---|---|---|---|---|---|---|---|---|
| donyc | 418 | 100% | 418 | 96% | +0 | 2% | 2% |  |
| allevents | 252 | 100% | 0 |  |  |  |  |  |
| songkick | 249 | 100% | 240 | 95% | +0 | 2% | 2% |  |
| ohmyrockness | 183 | 100% | 183 | 92% | +0 | 2% | 6% |  |
| nycnoise | 50 | 100% | 50 | 96% | +0 | 2% | 2% |  |
| jambase | 8 | 100% | 8 | 100% | +0 | 0% | 0% |  |
| nycjazzrecord | 8 | 100% | 8 | 88% | +0 | 0% | 12% |  |
| salsavida | 2 | 100% | 2 | 100% | +0 | 0% | 0% |  |
| brooklynpaper_events | 1 | 100% | 1 | 100% | +0 | 0% | 0% |  |
| clubfreetime | 1 | 100% | 1 | 100% | +0 | 0% | 0% | 0% |

## Conflicts inside merged events, by type and source

| Field | Type | Count | Sources involved (top) |
|---|---|---|---|
| date | unmerged_candidate | 11 | dice 8, nycjazzrecord 5, donyc 4, ohmyrockness 2 |
| start | am_pm_swap | 4 | donyc 4, dice 1, eventbrite_api 1, eventbrite 1 |
| start | other | 11 | songkick 9, donyc 4, eventbrite 3, ohmyrockness 3 |
