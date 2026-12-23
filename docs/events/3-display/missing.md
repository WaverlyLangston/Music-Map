# Event display — missing data and map fit

Generated from `data/eventdisplay/event_display.parquet` (8,273 events). Shown = displayed at or above the field threshold; hidden = a value is stored but below threshold; missing = no candidate value from any source.

## Field coverage

| field | shown | hidden (stored) | missing | shown % |
|---|---|---|---|---|
| name | 6880 | 945 | 448 | 83.2% |
| performers | 4282 | 355 | 3636 | 51.8% |
| date | 7772 | 55 | 446 | 93.9% |
| start | 7546 | 170 | 557 | 91.2% |
| doors | 1691 | 8 | 6574 | 20.4% |
| end | 2747 | 2012 | 3514 | 33.2% |
| venue_name | 7440 | 380 | 453 | 89.9% |
| room | 1219 | 0 | 7054 | 14.7% |
| ticket_url | 5993 | 1072 | 1208 | 72.4% |
| info_url | 7372 | 453 | 448 | 89.1% |
| price | 4821 | 11 | 3441 | 58.3% |
| age_policy | 2190 | 359 | 5724 | 26.5% |
| status | 77 | 1 | 8195 | 0.9% |

## Events by combination of missing display-rule fields (date, venue, name, performers)

| req_missing | events |
|---|---|
| none | 3861 |
| performers | 2789 |
| name + performers + date + venue_name | 451 |
| name + performers | 371 |
| name | 369 |
| name + performers + venue_name | 176 |
| performers + venue_name | 150 |
| date | 46 |
| venue_name | 44 |
| name + venue_name | 12 |
| name + performers + date | 2 |
| performers + date | 2 |

## Most common combinations of all missing fields

| all_missing | events |
|---|---|
| performers + doors + room + age_policy + status | 1011 |
| performers + doors + room + status | 677 |
| doors + end + room + price + age_policy + status | 656 |
| name + performers + date + start + doors + end + venue_name + room + ticket_url + info_url + price + age_policy + status | 446 |
| end + status | 404 |
| performers + doors + end + room + age_policy + status | 369 |
| doors + end + room + ticket_url + price + age_policy + status | 360 |
| room + status | 265 |
| doors + end + price + age_policy + status | 262 |
| name + doors + end + room + ticket_url + price + age_policy + status | 250 |
| doors + end + room + age_policy + status | 215 |
| name + performers + doors + end + room + ticket_url + price + age_policy + status | 195 |
| doors + end + age_policy + status | 194 |
| doors + room + age_policy + status | 135 |
| room + age_policy + status | 129 |

## Map fit

| fit_class | events |
|---|---|
| fit | 1926 |
| likely_fit | 1142 |
| borderline | 1419 |
| unlikely_fit | 2887 |
| out | 899 |

Out / unlikely_fit by category:

| fit_category | events |
|---|---|
| other | 1645 |
| class/workshop | 521 |
| comedy | 461 |
| DJ non-vinyl | 354 |
| talk/screening | 233 |
| social/networking | 194 |
| theatre | 86 |
| fitness | 76 |
| market | 65 |
| exhibition/tour | 63 |
| grey area | 60 |
| musical | 20 |
| trivia | 8 |

## Displayable and why not

| why | events |
|---|---|
| displayable | 2701 |
| fit | 1193 |
| missing fields | 369 |
| missing fields + fit | 4010 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 7704 | 2699 | 1175 | 364 | 3466 |
| parent_series | 446 | 0 | 0 | 0 | 446 |
| parent_festival | 73 | 2 | 18 | 5 | 48 |
| listing_only | 50 | 0 | 0 | 0 | 50 |

Fit class by event kind:

| event_kind | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| listing_only | 28 | 0 | 0 | 9 | 13 |
| parent_festival | 21 | 1 | 6 | 26 | 19 |
| parent_series | 0 | 0 | 0 | 0 | 446 |
| performance | 1370 | 1925 | 1136 | 864 | 2409 |

### By source mix

| multi | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| single-source | 6059 | 1294 | 817 | 268 | 3680 |
| multi-source | 2214 | 1407 | 376 | 101 | 330 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 238 | 1092 | 420 | 177 | 287 |
| single-source | 1181 | 834 | 722 | 722 | 2600 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| eventbrite_api | 2232 | 66 | 96 | 11 | 2059 |
| venue_site | 1602 | 1206 | 64 | 92 | 240 |
| donyc | 1402 | 586 | 594 | 50 | 172 |
| allevents | 837 | 278 | 67 | 78 | 414 |
| songkick | 686 | 345 | 14 | 51 | 276 |
| dice | 451 | 152 | 152 | 20 | 127 |
| eventbrite | 237 | 7 | 80 | 3 | 147 |
| ohmyrockness | 141 | 45 | 62 | 14 | 20 |
| resident_advisor | 95 | 1 | 63 | 1 | 30 |
| clubfreetime | 71 | 0 | 0 | 21 | 50 |
| nycnoise | 44 | 15 | 1 | 19 | 9 |
| amny_events | 12 | 0 | 0 | 0 | 12 |
| brooklynpaper_events | 7 | 0 | 0 | 0 | 7 |
| classicalvoice | 5 | 0 | 0 | 5 | 0 |
| nyc_permitted_events | 4 | 0 | 0 | 4 | 0 |
| humanitix_events | 1 | 0 | 0 | 0 | 1 |

Fit class by first source:

| first_source | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| allevents | 124 | 255 | 102 | 56 | 300 |
| amny_events | 2 | 0 | 0 | 1 | 9 |
| brooklynpaper_events | 0 | 0 | 0 | 0 | 7 |
| classicalvoice | 0 | 5 | 0 | 0 | 0 |
| clubfreetime | 44 | 11 | 10 | 0 | 6 |
| dice | 76 | 119 | 55 | 43 | 158 |
| donyc | 462 | 451 | 186 | 11 | 292 |
| eventbrite | 22 | 6 | 4 | 29 | 176 |
| eventbrite_api | 163 | 69 | 8 | 657 | 1335 |
| humanitix_events | 0 | 0 | 0 | 0 | 1 |
| nyc_permitted_events | 0 | 4 | 0 | 0 | 0 |
| nycnoise | 1 | 11 | 23 | 2 | 7 |
| ohmyrockness | 63 | 24 | 35 | 17 | 2 |
| resident_advisor | 4 | 1 | 1 | 69 | 20 |
| songkick | 267 | 309 | 95 | 4 | 11 |
| venue_site | 191 | 661 | 623 | 10 | 117 |

### By borough (dedupe stage; known to be unreliable outside NYC)

| borough | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| Manhattan | 5201 | 2309 | 705 | 214 | 1973 |
| Brooklyn | 1932 | 360 | 405 | 114 | 1053 |
| Queens | 503 | 31 | 74 | 27 | 371 |
| unknown | 456 | 0 | 2 | 6 | 448 |
| Bronx | 106 | 1 | 2 | 7 | 96 |
| Staten Island | 75 | 0 | 5 | 1 | 69 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W02 | 1267 | 400 | 213 | 76 | 578 |
| W01 | 1126 | 370 | 180 | 41 | 535 |
| W03 | 1120 | 415 | 149 | 53 | 503 |
| W04 | 1026 | 372 | 153 | 53 | 448 |
| W06 | 716 | 250 | 107 | 35 | 324 |
| W05 | 690 | 259 | 115 | 31 | 285 |
| W07 | 643 | 229 | 100 | 37 | 277 |
| W08 | 627 | 227 | 88 | 21 | 291 |
| W53 | 612 | 179 | 88 | 22 | 323 |
| no date | 446 | 0 | 0 | 0 | 446 |
