# Per-source date and time reliability (self-measured)

Each source's date and start time compared with the event's own ticketing page (Eventbrite, Dice,
Resident Advisor, Humanitix, Partiful) when that page is in the same deduplicated event. Offsets are
source minus ticketing page, in minutes. `alt within 30` is Club Free Time's raw clock read as local time
instead of UTC. These are self-estimates from merged events (a wrong merge would show up as a
disagreement), not an independent check.

| Source | Events compared | Same date | With both times | Start within 30 min | Median offset | Earlier ≥45 min | Later ≥45 min | Alt clock within 30 |
|---|---|---|---|---|---|---|---|---|
| venue_site | 676 | 100% | 676 | 99% | +0 | 0% | 1% |  |
| donyc | 667 | 100% | 666 | 97% | +0 | 2% | 1% |  |
| allevents | 589 | 100% | 0 |  |  |  |  |  |
| songkick | 379 | 100% | 373 | 97% | +0 | 1% | 1% |  |
| ohmyrockness | 229 | 100% | 229 | 96% | +0 | 1% | 3% |  |
| nycjazzrecord | 26 | 100% | 25 | 96% | +0 | 0% | 4% |  |
| nycnoise | 24 | 100% | 24 | 100% | +0 | 0% | 0% |  |
| brooklynpaper_events | 17 | 100% | 17 | 100% | +0 | 0% | 0% |  |
| jambase | 7 | 100% | 7 | 100% | +0 | 0% | 0% |  |
| amny_events | 1 | 100% | 0 |  |  |  |  |  |

## Conflicts inside merged events, by type and source

| Field | Type | Count | Sources involved (top) |
|---|---|---|---|
| date | unmerged_candidate | 34 | eventbrite_api 20, eventbrite 20, donyc 14, venue_site 6 |
| start | am_pm_swap | 2 | resident_advisor 2, eventbrite_api 1, eventbrite 1 |
| start | other | 12 | eventbrite_api 9, eventbrite 9, songkick 3, donyc 2 |
| start | utc_offset | 4 | dice 2, eventbrite_api 2, donyc 1, ohmyrockness 1 |
