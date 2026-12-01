# Data-quality metrics
_generated 2026-12-01 08:23 ET_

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

- records in pilot: 22866 (137 event-source leads) · candidate pairs 97930
- accepted pairs 544 · borderline (review/LLM queue) 461
- approaches: both agree 489 · rules only 20 · Splink only 299
- **venues: 101** · multi-room 4 · with BIN 100 · website 90 · phone 89 · email 29
- venues by # of independent event sources: {'1': 79, '2': 12, '3': 10}

| source | records linked | venues covered | share of venues |
|---|---|---|---|
| dice | 42 | 41 | 41% |
| dohmh | 68 | 65 | 64% |
| donyc | 67 | 65 | 64% |
| nysla | 92 | 66 | 65% |
| ohmyrockness | 13 | 13 | 13% |
| osm | 78 | 75 | 74% |
| overture | 106 | 93 | 92% |
| songkick | 15 | 14 | 14% |

## M2 · Events

- resolved events (next 21 days): 345 at 29 venues (29% of venues)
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

- venue-site parsers: 18/90 venues parsed · methods: {'jsonld': 10, 'tw_wordpress': 4, 'dice': 2, 'wp_featured_cards': 1, 'ticketweb': 1}

- artists: 486 · MusicBrainz-linked 128 (26%) · with website 26

## M3 · Walking times

- method: r5py at 4.8 km/h · grid cells 464 · cells with ≥1 venue in 30 min 196 · pairs 5684
- detour ratio network/crow-fly p50, p95: [1.24, 1.44]

| sanity route | minutes | expected | ok |
|---|---|---|---|
| Astor Pl 6 train -> Webster Hall | 4 | 4-10 | True |
| Delancey/Essex F -> Bowery Ballroom | 7 | 4-10 | True |
| Tompkins Sq Park center -> Mercury Lounge | 8 | 9-17 | False |
| Union Sq -> Irving Plaza | 5 | 2-7 | True |
| Grand St (Chrystie) -> Nublu | 26 | 18-30 | True |

## Labeled accuracy

_No labels yet — see the vetting sheet._

