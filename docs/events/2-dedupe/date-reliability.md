# Per-source date and time reliability (self-measured)

Each source's date and start time compared with the event's own ticketing page (Eventbrite, Dice,
Resident Advisor, Humanitix, Partiful) when that page is in the same deduplicated event. Offsets are
source minus ticketing page, in minutes. `alt within 30` is Club Free Time's raw clock read as local time
instead of UTC. These are self-estimates from merged events (a wrong merge would show up as a
disagreement), not an independent check.

| Source | Events compared | Same date | With both times | Start within 30 min | Median offset | Earlier ≥45 min | Later ≥45 min | Alt clock within 30 |
|---|---|---|---|---|---|---|---|---|
| donyc | 505 | 100% | 504 | 97% | +0 | 2% | 1% |  |
| songkick | 310 | 100% | 298 | 96% | +0 | 2% | 2% |  |
| allevents | 263 | 100% | 0 |  |  |  |  |  |
| ohmyrockness | 197 | 100% | 197 | 93% | +0 | 2% | 6% |  |
| nycnoise | 52 | 100% | 52 | 96% | +0 | 2% | 2% |  |
| nycjazzrecord | 33 | 100% | 33 | 97% | +0 | 0% | 3% |  |
| jambase | 8 | 100% | 8 | 100% | +0 | 0% | 0% |  |
| salsavida | 2 | 100% | 2 | 100% | +0 | 0% | 0% |  |
| brooklynpaper_events | 1 | 100% | 1 | 100% | +0 | 0% | 0% |  |
| clubfreetime | 1 | 100% | 1 | 100% | +0 | 0% | 0% | 0% |

## Conflicts inside merged events, by type and source

| Field | Type | Count | Sources involved (top) |
|---|---|---|---|
| date | other_date | 1 | ticketweb_events 1, donyc 1 |
| date | unmerged_candidate | 11 | dice 8, donyc 4, nycjazzrecord 4, ohmyrockness 2 |
| start | am_pm_swap | 4 | donyc 4, dice 1, nycjazzrecord 1, eventbrite_api 1 |
| start | other | 11 | songkick 9, donyc 4, eventbrite 3, ohmyrockness 3 |
