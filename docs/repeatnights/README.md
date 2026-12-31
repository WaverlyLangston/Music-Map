# Repeat music nights (rn-1, branch `repeat-nights`, not merged)

Waverly, 2026-12-31: rooms with nightly or weekly music belong on the map; build a system for these repeat events
and measure what it adds and how accurate it is. Music only. A venue's own page saying something happens can be
trusted when we know it is the right page. Not merged to `main`; no rebuild reads any of this yet.

## What it is
| Part | File |
|---|---|
| One row per slot (venue, weekdays, week of month, start time, evidence) | `data/repeatnights/schedules.csv` |
| Rules RN1-RN10, expansion to dated nights, dedupe, app.json shape | `musicmap/repeatnights/schedule.py` |
| Decisions on top of the page scan (venue ids, status, fixes), reviewable | `musicmap/repeatnights/curate.py` |
| Impact on today's map, three scenarios | `musicmap/repeatnights/impact.py` → `data/repeatnights/impact/` |
| Weekly series already in our dated data, and how often they skip a week | `musicmap/repeatnights/mine.py` → `mined_series.csv`, `mined_backtest.csv` |
| Raw page scan (322 venues, quotes ≤200 characters) and its brief | `data/repeatnights/scan/` |
| Independent checks | `data/repeatnights/checks_2026-12-31.csv`, `calendar_check_2026-12-31.csv` |
| Settings (60-day freshness, 120-minute named-show window, holidays) | `config/repeatnights.json` |

Rules, in order: RN1 music only (live, jam, session, dj; open mics and sing-alongs kept but held); RN2 the venue's
own page, checked to be the right venue; RN3 a night is shown only within 60 days of the page last confirming it;
RN4 the page states the weekday and start time; RN5 seasons and off periods; RN6 a named show at that venue within
two hours wins; RN7 one per venue, date and start; RN9 where our dated listings at the venue are dense, the
venue's calendar wins on covered dates; RN10 no projected nights on Dec 24, 25, 31 or Jan 1. DJ nights are marked
`dj` and left to the DJ rule. Ongoing re-confirmation (cancelled or moved nights) is RN3's `last_confirmed`: a
monthly page check can move it forward; nothing runs on a schedule.

Statuses in `schedules.csv`: `active` (published if the rules pass), `inferred` (weekly only by pattern of dated
listings), `paused`, `stale`, `conflict`, `dated` (better read as dated events), `needs_time`, `needs_days`,
`excluded`, `duplicate`.

## Results, window 2026-12-31 to 2027-02-28 (today's map: 4,553 shows at 248 venues)
| Scenario | Slots | Nights added | Venue-nights | Venues (new to map) | Hidden by dedupe |
|---|---|---|---|---|---|
| strict: page shows a current date | 32 | 457 (+10%) | 307 | 14 (11) | 0 |
| default: any right venue page | 58 | 875 (+19%) | 609 | 30 (25) | 30 |
| wide: + inferred weekly, paused rooms | 60 | 892 (+20%) | 626 | 31 (26) | 30 |

Default by borough: Manhattan 758, Brooklyn 67, Staten Island 37, Queens 13, Bronx 0 (today: Manhattan 3,374,
Brooklyn 1,071, Queens 81, Bronx 26, Staten Island 1). By kind: live 678, DJ 134, sessions 61. By genre: jazz 363,
piano 123, Irish trad 77, electronic/DJ 33, Brazilian 9, other or not stated 270. Most nights come from a few rooms:
Roxy Bar 117, Bemelmans 116, Tomi Jazz 116, Prohibition 91, Club Room 75, Fraunces Tavern 51.

Collisions: 24 nights hidden because a named show is already there (The Django), 6 more because our Django
calendar covers the date. Only The Django, Nublu and 11th St. Bar are already on the map with listings; 25 of the
30 venues have no shows on the map today, so most of the gain is new rooms rather than double counts. All 30 have venue records,
but 25 aren't in app.json, so the venue stage would have to add them with map coordinates.

A second, smaller part of the same idea: 89 dated listings we already hold are off the map only for "missing
performers" and are titled like a series (Sour Mouse jams 17, Barbès choro and residency 12, Sunny's 11, Red Lion
blues jam 9, Wolfhound trad week 8, One Flight Up 5). About 78 are clearly music (the rest are a dog show, an art
night and party titles). A rule that lets a music series title stand in for the act would release them from
accepted collectors, with no projection at all (`impact/held_series.csv`).

## Accuracy
- **Stated schedule, checked by a second reader on the venue's own page:** 40 sampled nights at 30 venues: 37
  right, 2 partly (Keybar: day and time right, but it has moved to 143 Troutman St, Bushwick, so our venue record is
  wrong), 1 wrong (The Django, Jan 5 7:00 pm: its dated calendar shows only a 10:15 pm act that night; RN9 now
  hides it). 8 of the 40 were also confirmed by a dated listing for that exact night.
- **Date level, where the room also posts a dated calendar:** 70 of 80 projected live nights at Club Room, Roxy Bar
  and Fraunces appear on the venue's own calendar (88%). The 10 misses are New Year's Eve and Day at Roxy (now RN10),
  four Club Room nights with no act booked (Jan 9, 14, 16, 28) and three Roxy slots not yet posted.
- **How often weekly nights skip, from venues' own dated listings:** 131 plainly weekly series at 36 venues on
  today's map: 893 weeks held, 113 replaced by another show that night (RN6 handles), 33 dark (3%). Dark weeks bunch
  on Dec 24, Dec 31 and Jan 18.
- So a standing-schedule night is right about 9 times in 10 on the night itself; DJ slots can't be checked against
  calendars (venues don't list them). The weakest rows are undated pages (Tomi Jazz, Bemelmans, The Django, Ear Inn,
  Hartley's, Grace's, Dead Rabbit, Rock House): their schedules read correctly, but nothing proves they are current.

## Where it breaks
- Rooms that post a dated calendar (Roxy Bar, Club Room, Winnie's, Fraunces' rolling week) are better read as
  dated shows with named acts; projecting them fills gaps the venue left on purpose.
- 45 slots couldn't be used: no start time (11th St. Bar residencies, The Laurels, Moondog, Diwine, Skinny Dennis,
  Silvana), no days ("live music five days a week" at Radegast), or conflicting pages (Carnegie Club, 169 Bar).
- 102 venues had no readable site of their own (Instagram-only Irish pubs, Mona's, Gonzalez y Gonzalez, Shrine).
- Saved sites that are not the venue: Paddy Reilly's (spam), Rock Shop (poker), Ritmos 60, Umbra, Fat Cat (for
  sale), Windjammer (another business's domain). B.B. King's, Cleopatra's Needle, Miss Favela and Sky Wise Lounge
  say they have closed.
- Titles are plain ("Live jazz", "DJ night"); 253 default nights have no genre stated by the page.

## Decisions for Waverly before `main`
1. Which scenario: strict (dated pages only) or default (any right venue page, undated ones too).
2. Piano sing-alongs (Marie's Crisis, The Duplex, Stonewall piano bar, Fraunces Fri/Sat) and open mics: shown or not.
3. How a repeat night looks in the app (marked "weekly, act not announced"?), and whether DJ nights follow the new DJ rule.
4. Whether a music series title can stand in for the act (releases about 78 held dated listings).
5. Monthly re-check of the schedule pages (GitHub Actions), which keeps `last_confirmed` fresh; nothing scheduled now.
6. Venue records: map coordinates for the 25 new rooms; Keybar's new Bushwick address; Bemelmans needs its own record.
