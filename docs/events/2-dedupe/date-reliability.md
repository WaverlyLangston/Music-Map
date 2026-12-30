# Per-source date and time reliability (self-measured)

Each source's date and start time compared with the event's own ticketing page (Eventbrite, Dice,
Resident Advisor, Humanitix, Partiful) when that page is in the same deduplicated event. Offsets are
source minus ticketing page, in minutes. `alt within 30` is Club Free Time's raw clock read as local time
instead of UTC. These are self-estimates from merged events (a wrong merge would show up as a
disagreement), not an independent check.

| Source | Events compared | Same date | With both times | Start within 30 min | Median offset | Earlier ≥45 min | Later ≥45 min | Alt clock within 30 |
|---|---|---|---|---|---|---|---|---|
| venue_site | 1802 | 100% | 1802 | 100% | +0 | 0% | 0% |  |
| songkick | 911 | 100% | 902 | 98% | +0 | 1% | 1% |  |
| donyc | 843 | 100% | 842 | 97% | +0 | 2% | 1% |  |
| allevents | 785 | 100% | 0 |  |  |  |  |  |
| ohmyrockness | 284 | 100% | 284 | 93% | +0 | 5% | 2% |  |
| nycjazzrecord | 275 | 100% | 139 | 99% | +0 | 0% | 1% |  |
| nycnoise | 27 | 100% | 27 | 100% | +0 | 0% | 0% |  |
| jambase | 19 | 100% | 19 | 89% | +0 | 0% | 11% |  |
| brooklynpaper_events | 19 | 100% | 19 | 100% | +0 | 0% | 0% |  |
| amny_events | 1 | 100% | 0 |  |  |  |  |  |

## Conflicts inside merged events, by type and source

| Field | Type | Count | Sources involved (top) |
|---|---|---|---|
| date | unmerged_candidate | 34 | eventbrite_api 20, eventbrite 20, donyc 14, venue_site 6 |
| start | am_pm_swap | 2 | resident_advisor 2, eventbrite_api 1, eventbrite 1 |
| start | other | 11 | eventbrite_api 9, eventbrite 9, songkick 2, donyc 1 |
| start | utc_offset | 4 | dice 2, eventbrite_api 2, donyc 1, ohmyrockness 1 |
