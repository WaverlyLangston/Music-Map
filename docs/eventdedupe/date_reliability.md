# Per-source date and time reliability (self-measured)

Each source's date and start time compared with the event's own ticketing page (Eventbrite, Dice,
Resident Advisor, Humanitix, Partiful) when that page is in the same deduplicated event. Offsets are
source minus ticketing page, in minutes. `alt within 30` is Club Free Time's raw clock read as local time
instead of UTC. These are self-estimates from merged events (a wrong merge would show up as a
disagreement), not an independent check.

| Source | Events compared | Same date | With both times | Start within 30 min | Median offset | Earlier ≥45 min | Later ≥45 min | Alt clock within 30 |
|---|---|---|---|---|---|---|---|---|
| donyc | 405 | 100% | 405 | 97% | +0 | 2% | 1% |  |
| songkick | 249 | 100% | 240 | 95% | +0 | 2% | 2% |  |
| allevents | 239 | 100% | 0 |  |  |  |  |  |
| ohmyrockness | 184 | 100% | 184 | 92% | +0 | 2% | 6% |  |
| nycnoise | 50 | 100% | 50 | 96% | +0 | 2% | 2% |  |
| jambase | 8 | 100% | 8 | 100% | +0 | 0% | 0% |  |
| nycjazzrecord | 6 | 100% | 6 | 100% | +0 | 0% | 0% |  |
| clubfreetime | 2 | 100% | 2 | 100% | +0 | 0% | 0% | 0% |
| salsavida | 2 | 100% | 2 | 100% | +0 | 0% | 0% |  |
| brooklynpaper_events | 1 | 100% | 1 | 100% | +0 | 0% | 0% |  |

## Conflicts inside merged events, by type and source

| Field | Type | Count | Sources involved (top) |
|---|---|---|---|
| date | unmerged_candidate | 9 | dice 8, nycjazzrecord 5, donyc 4, ohmyrockness 1 |
| start | am_pm_swap | 3 | donyc 3, eventbrite_api 1, eventbrite 1, nycjazzrecord 1 |
| start | other | 11 | songkick 8, donyc 4, resident_advisor 3, ohmyrockness 3 |
