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
Waverly chose the default scenario on 2026-12-31 (undated venue pages count) and asked for labels and for
open mics and sing-alongs to come through labelled. Figures as of that run:

| Scenario | Slots | Nights added | Venue-nights | Venues (new to map) | Hidden by dedupe |
|---|---|---|---|---|---|
| strict: page shows a current date | 36 | 494 (+11%) | 327 | 16 (13) | 0 |
| **default: any right venue page** | 72 | 1,126 (+25%) | 817 | 37 (29) | 108 |
| wide: + inferred weekly, paused rooms | 74 | 1,143 (+25%) | 834 | 38 (30) | 108 |

Labels (RN11): every night carries `repeat_night`; 246 of the 1,126 also carry `singalong_openmic_jam` (piano
sing-alongs 169 at Marie's Crisis, The Duplex, Fraunces Fri/Sat and the Stonewall piano bar; trad sessions 61; open
mics 10; jams 6). Without that group the default adds 880 nights (+19%).

Default by borough: Manhattan 999, Brooklyn 69, Staten Island 45, Queens 13, Bronx 0 (today: Manhattan 3,374,
Brooklyn 1,071, Queens 81, Bronx 26, Staten Island 1). By kind: live 746, sing-along 169, DJ 134, sessions 61, open
mics 10, jams 6. By genre: jazz 435, piano 290, Irish trad 77, electronic/DJ 33, other or not stated 291. Most nights
come from a few rooms: Roxy Bar 117, Bemelmans 116, Tomi Jazz 116, Prohibition 91, The Duplex 76, Club Room 75.

Collisions: 108 nights hidden where we already publish the venue's own named shows (Five Spot 30, Cellar Dog 30,
The Django 30, Bill's Place 18). Only those four plus Nublu and 11th St. Bar already have listings on the map; 29
of the 37 venues have none today. All 37 have venue records, but 29 aren't in app.json, so the venue stage would
have to add them with map coordinates.

**jazz.report's 139 residency rows** (branch coverage-collectors, `jr_kind: residency_pattern`). jazz.report is a
citywide listings site; these are its rows with no named act at seven venues (a house trio, a weekly jam), not rooms
of its own. Taken in only where the venue's own page backs the slot: 68 now show as repeat nights (Bemelmans 32, Tomi
Jazz 32, Cellar Dog 2, Five Spot 2); 53 are already covered by named shows we hold (Five Spot, Cellar Dog, Bill's
Place); 8 fall on holidays or outside the page's schedule; 5 at Mona's are not taken (jazz.report's link for Mona's is
a bar in Fort Lauderdale, and Mona's has no page of its own); 5 at Bravo Pizza, Staten Island, wait for a venue
record (its page confirms Tuesday jams). Bemelmans, Tomi Jazz, Five Spot, Cellar Dog and Bill's Place carry
`second_source = jazz.report` in `schedules.csv`.

A second, smaller part of the same idea: 89 dated listings we already hold are off the map only for "missing
performers" and are titled like a series (Sour Mouse jams 17, Barbès choro and residency 12, Sunny's 11, Red Lion
blues jam 9, Wolfhound trad week 8, One Flight Up 5). About 78 are clearly music (the rest are a dog show, an art
night and party titles). A rule that lets a music series title stand in for the act would release them from
accepted collectors, with no projection at all (`impact/held_series.csv`).

## Accuracy
The checks below ran before the labelled sing-alongs, open mics and jazz.report rooms were added; those slots
were read from their venue pages the same way but not yet sampled by a second reader.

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
1. ~~Which scenario~~: default (Waverly 2026-12-31: undated venue pages count).
2. ~~Sing-alongs and open mics~~: come through with the `singalong_openmic_jam` label (Waverly 2026-12-31); how the
   app shows or filters that label is still open.
3. How a repeat night looks in the app (marked "weekly, act not announced"?), and whether DJ nights follow the new DJ rule.
4. Whether a music series title can stand in for the act (releases about 78 held dated listings).
5. Monthly re-check of the schedule pages (GitHub Actions), which keeps `last_confirmed` fresh; nothing scheduled now.
6. Venue records: map coordinates for the 25 new rooms; Keybar's new Bushwick address; Bemelmans needs its own record.

## Merging into `main`: pros and cons (kept on the branch, Waverly 2026-12-31)
For:
- About 880 more music nights (+19%), or 1,126 with the labelled sing-alongs, open mics and jams, mostly at 29 rooms
  that show nothing today: jazz bars, hotel lounges, Irish sessions.
- Nothing already on the map changes: a named show always wins, and dense venue calendars win their dates.
- Low upkeep: one page check a month per room keeps `last_confirmed` fresh; without it, rooms drop off after 60 days.
- Both labels let the app mark these nights, or hide them, without new data work.

Against:
- No act names: most nights read "Live jazz" or "DJ night", which looks thinner than the rest of the map.
- About 1 night in 10 may not happen as listed (88% confirmed on venues' own calendars), against near-certain dated
  listings; that is below the map's "a blank beats a wrong value" standard unless the app says the act isn't announced.
- 29 venues need map records first, and the app has no display for a labelled repeat night yet.
- The data rests on 72 hand-checked rows; there is no collector yet for the monthly re-check, so freshness depends on a
  person or a session re-reading pages.
- It touches the same filters as the Venue App project's DJ and filter work; merging before that settles risks clashes.
