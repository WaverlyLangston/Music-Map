# Data-quality metrics
_generated 2026-12-01 08:51 ET_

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
- **venues: 116** · multi-room 4 · with BIN 115 · website 102 · phone 102 · email 33
- venues by # of independent event sources: {'1': 91, '2': 15, '3': 10}

| source | records linked | venues covered | share of venues |
|---|---|---|---|
| dice | 42 | 41 | 35% |
| dohmh | 76 | 73 | 63% |
| donyc | 85 | 83 | 72% |
| nysla | 103 | 76 | 66% |
| ohmyrockness | 13 | 13 | 11% |
| osm | 91 | 88 | 76% |
| overture | 118 | 105 | 91% |
| songkick | 15 | 14 | 12% |

## M2 · Events

- resolved events (next 21 days): 345 at 29 venues (25% of venues)
- source records: 497 · by tier: {1: 120, 3: 377}
- events confirmed by ≥2 sources: 83 · cancelled: 0 · recurring: 31

| field | completeness |
|---|---|
| starts_at | 99% |
| doors_at | 5% |
| ends_at | 10% |
| price_min | 24% |
| is_free | 24% |
| ticket_url | 60% |
| age_restriction | 2% |
| room_id | 3% |

- venue-site parsers: 19/102 venues parsed · methods: {'jsonld': 11, 'tw_wordpress': 4, 'dice': 2, 'wp_featured_cards': 1, 'ticketweb': 1}

- artists: 486 · MusicBrainz-linked 128 (26%) · with website 26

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

