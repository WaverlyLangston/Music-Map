# Data-quality metrics
_generated 2026-12-01 10:13 ET_

## M1 · Lead coverage by source

| source | events seen | lead rows | distinct venues | venues w/ pilot ZIP | robots-blocked | error |
|---|---|---|---|---|---|---|
| songkick | 1761 | 1761 | 193 | 15 | 0 |  |
| eventbrite | 0 | 0 | 0 | 0 | 0 |  |
| donyc | 462 | 296 | 291 | 0 | 0 |  |
| dice | 1108 | 1108 | 113 | 42 | 0 |  |
| resident_advisor | 0 | 0 | 0 | 0 | 0 |  |
| ohmyrockness | 305 | 305 | 17 | 12 | 0 |  |
| bandsintown | 0 | 0 | 0 | 0 | 0 |  |
| ticketmaster | 0 | 0 | 0 | 0 | 1 |  |
| jazz | 0 | 0 | 0 | 0 | 0 |  |

## M1 · Matching

- records in pilot: 22884 (155 event-source leads) · candidate pairs 111371
- accepted pairs 604 · borderline (review/LLM queue) 573
- approaches: both agree 544 · rules only 23 · Splink only 320
- **venues: 115** · multi-room 4 · with BIN 114 · website 104 · phone 98 · email 32
- venues by # of independent event sources: {'1': 89, '2': 16, '3': 10}

| source | records linked | venues covered | share of venues |
|---|---|---|---|
| dice | 42 | 41 | 36% |
| dohmh | 76 | 73 | 63% |
| donyc | 85 | 83 | 72% |
| nysla | 103 | 76 | 66% |
| ohmyrockness | 13 | 13 | 11% |
| osm | 91 | 88 | 77% |
| overture | 118 | 105 | 91% |
| songkick | 15 | 14 | 12% |

## M2 · Events

- resolved events (next 21 days): 345 at 29 venues (25% of venues)
- source records: 496 · by tier: {1: 120, 3: 376}
- events confirmed by ≥2 sources: 83 · cancelled: 0 · recurring: 31

| field | completeness |
|---|---|
| starts_at | 98% |
| doors_at | 9% |
| ends_at | 10% |
| price_min | 28% |
| is_free | 28% |
| ticket_url | 60% |
| age_restriction | 11% |
| room_id | 3% |

- venue-site parsers: 19/104 venues parsed · methods: {'jsonld': 11, 'tw_wordpress': 4, 'dice': 2, 'wp_featured_cards': 1, 'ticketweb': 1}

- artists: 455 · MusicBrainz-linked 107 (24%) · with website 24

## M3 · Walking times

- method: r5py at 4.8 km/h · grid cells 464 · cells with ≥1 venue in 30 min 203 · pairs 12207
- detour ratio network/crow-fly p50, p95: [1.24, 1.43]

| sanity route | minutes | expected | ok |
|---|---|---|---|
| Astor Pl 6 train -> Webster Hall | 4 | 4-10 | True |
| Delancey/Essex F -> Bowery Ballroom | 7 | 4-10 | True |
| Tompkins Sq Park center -> Mercury Lounge | 8 | 5-11 | True |
| Union Sq -> Irving Plaza | 5 | 2-7 | True |
| Grand St (Chrystie) -> Nublu | 26 | 18-30 | True |

## Labeled accuracy

_No labels yet — see the vetting sheet._

