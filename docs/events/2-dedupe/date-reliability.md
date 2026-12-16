# Per-source date and time reliability (self-measured)

Each source's date and start time compared with the event's own ticketing page (Eventbrite, Dice,
Resident Advisor, Humanitix, Partiful) when that page is in the same deduplicated event. Offsets are
source minus ticketing page, in minutes. `alt within 30` is Club Free Time's raw clock read as local time
instead of UTC. These are self-estimates from merged events (a wrong merge would show up as a
disagreement), not an independent check.

| Source | Events compared | Same date | With both times | Start within 30 min | Median offset | Earlier ≥45 min | Later ≥45 min | Alt clock within 30 |
|---|---|---|---|---|---|---|---|---|
| donyc | 526 | 100% | 525 | 96% | +0 | 2% | 2% |  |
| songkick | 317 | 100% | 306 | 96% | +0 | 2% | 2% |  |
| allevents | 265 | 100% | 0 |  |  |  |  |  |
| ohmyrockness | 198 | 100% | 198 | 93% | +0 | 2% | 6% |  |
| venue_site | 118 | 100% | 118 | 96% | +0 | 2% | 3% |  |
| nycnoise | 52 | 100% | 52 | 96% | +0 | 2% | 2% |  |
| nycjazzrecord | 36 | 100% | 35 | 97% | +0 | 0% | 3% |  |
| jambase | 8 | 100% | 8 | 100% | +0 | 0% | 0% |  |
| salsavida | 2 | 100% | 2 | 100% | +0 | 0% | 0% |  |
| clubfreetime | 1 | 100% | 1 | 100% | +0 | 0% | 0% | 0% |
| brooklynpaper_events | 1 | 100% | 1 | 100% | +0 | 0% | 0% |  |

## Conflicts inside merged events, by type and source

| Field | Type | Count | Sources involved (top) |
|---|---|---|---|
| date | other_date | 2 | donyc 2, ticketweb_events 1, venue_site 1 |
| date | unmerged_candidate | 14 | dice 8, donyc 7, nycjazzrecord 4, venue_site 3 |
| start | am_pm_swap | 7 | donyc 4, venue_site 3, nycjazzrecord 2, eventbrite_api 2 |
| start | other | 12 | songkick 9, donyc 4, eventbrite 3, resident_advisor 3 |
