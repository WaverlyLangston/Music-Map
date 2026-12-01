# Data-quality metrics
_generated 2026-12-01 07:38 ET_

## M1 · Lead coverage by source

| source | events seen | lead rows | distinct venues | venues w/ pilot ZIP | robots-blocked | error |
|---|---|---|---|---|---|---|
| songkick | 1761 | 1761 | 193 | 15 | 0 |  |
| eventbrite | 0 | 0 | 0 | 0 | 0 |  |
| donyc | 304 | 32 | 32 | 0 | 0 |  |
| dice | 1108 | 1108 | 113 | 42 | 0 |  |
| resident_advisor | 0 | 0 | 0 | 0 | 0 |  |
| ohmyrockness | 305 | 305 | 17 | 12 | 0 |  |
| bandsintown | 0 | 0 | 0 | 0 | 0 |  |
| ticketmaster | 0 | 0 | 0 | 0 | 1 |  |
| jazz | 0 | 0 | 0 | 0 | 0 |  |

## M1 · Matching

- records in pilot: 22810 (81 event-source leads) · candidate pairs 54810
- accepted pairs 332 · borderline (review/LLM queue) 283
- approaches: both agree 296 · rules only 11 · Splink only 197
- **venues: 54** · multi-room 0 · with BIN 54 · website 47 · phone 47 · email 0
- venues by # of independent event sources: {'1': 38, '2': 7, '3': 9}

| source | records linked | venues covered | share of venues |
|---|---|---|---|
| dice | 42 | 41 | 76% |
| dohmh | 36 | 35 | 65% |
| donyc | 11 | 11 | 20% |
| nysla | 56 | 36 | 67% |
| ohmyrockness | 13 | 13 | 24% |
| osm | 36 | 33 | 61% |
| overture | 61 | 50 | 93% |
| songkick | 15 | 14 | 26% |

## M2 · Events

- resolved events (next 21 days): 255 at 23 venues (43% of venues)
- source records: 405 · by tier: {1: 93, 3: 312}
- events confirmed by ≥2 sources: 83 · cancelled: 0 · recurring: 25

| field | completeness |
|---|---|
| starts_at | 98% |
| doors_at | 6% |
| ends_at | 4% |
| price_min | 10% |
| is_free | 10% |
| ticket_url | 70% |
| age_restriction | 3% |
| room_id | 0% |

- venue-site parsers: 13/47 venues parsed · methods: {'jsonld': 5, 'tw_wordpress': 4, 'dice': 2, 'wp_featured_cards': 1, 'ticketweb': 1}

- artists: 406 · MusicBrainz-linked 120 (30%) · with website 24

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

