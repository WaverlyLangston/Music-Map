# Event display — missing data and map fit

Generated from `data/eventdisplay/event_display.parquet` (7,714 events). Shown = displayed at or above the field threshold; hidden = a value is stored but below threshold; missing = no candidate value from any source.

## Field coverage

| field | shown | hidden (stored) | missing | shown % |
|---|---|---|---|---|
| name | 6302 | 1001 | 411 | 81.7% |
| performers | 3918 | 373 | 3423 | 50.8% |
| date | 7226 | 79 | 409 | 93.7% |
| start | 7047 | 152 | 515 | 91.4% |
| doors | 1315 | 8 | 6391 | 17.0% |
| end | 959 | 3687 | 3068 | 12.4% |
| venue_name | 6896 | 402 | 416 | 89.4% |
| room | 1132 | 0 | 6582 | 14.7% |
| ticket_url | 3374 | 3235 | 1105 | 43.7% |
| info_url | 4098 | 3205 | 411 | 53.1% |
| price | 4401 | 26 | 3287 | 57.1% |
| age_policy | 1616 | 445 | 5653 | 20.9% |
| status | 65 | 0 | 7649 | 0.8% |

## Events by combination of missing display-rule fields (date, venue, name, performers)

| req_missing | events |
|---|---|
| none | 3395 |
| performers | 2636 |
| name | 423 |
| name + performers + date + venue_name | 414 |
| name + performers | 368 |
| name + performers + venue_name | 179 |
| performers + venue_name | 163 |
| venue_name | 51 |
| date | 42 |
| performers + date | 30 |
| name + venue_name | 11 |
| name + performers + date | 2 |

## Most common combinations of all missing fields

| all_missing | events |
|---|---|
| performers + doors + end + room + ticket_url + info_url + age_policy + status | 1447 |
| doors + end + room + price + age_policy + status | 471 |
| name + performers + date + start + doors + end + venue_name + room + ticket_url + info_url + price + age_policy + status | 409 |
| doors + end + room + ticket_url + price + age_policy + status | 346 |
| performers + doors + end + room + ticket_url + info_url + status | 341 |
| name + doors + end + room + ticket_url + price + age_policy + status | 285 |
| end + status | 275 |
| name + performers + doors + end + room + ticket_url + price + age_policy + status | 199 |
| doors + end + info_url + price + age_policy + status | 196 |
| room + status | 179 |
| doors + end + room + age_policy + status | 164 |
| doors + room + age_policy + status | 143 |
| doors + end + room + ticket_url + info_url + price + age_policy + status | 134 |
| performers + doors + end + room + ticket_url + price + age_policy + status | 123 |
| room + age_policy + status | 122 |

## Map fit

| fit_class | events |
|---|---|
| fit | 1816 |
| likely_fit | 781 |
| borderline | 1414 |
| unlikely_fit | 2939 |
| out | 764 |

Out / unlikely_fit by category:

| fit_category | events |
|---|---|
| other | 1911 |
| DJ non-vinyl | 379 |
| comedy | 369 |
| class/workshop | 336 |
| talk/screening | 187 |
| social/networking | 150 |
| exhibition/tour | 107 |
| fitness | 79 |
| theatre | 77 |
| grey area | 59 |
| market | 32 |
| musical | 9 |
| trivia | 8 |

## Displayable and why not

| why | events |
|---|---|
| displayable | 2222 |
| fit | 1182 |
| missing fields | 388 |
| missing fields + fit | 3922 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 7183 | 2220 | 1164 | 385 | 3414 |
| parent_series | 409 | 0 | 0 | 0 | 409 |
| parent_festival | 73 | 2 | 18 | 3 | 50 |
| listing_only | 49 | 0 | 0 | 0 | 49 |

Fit class by event kind:

| event_kind | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| listing_only | 27 | 0 | 0 | 17 | 5 |
| parent_festival | 23 | 1 | 4 | 17 | 28 |
| parent_series | 0 | 0 | 0 | 0 | 409 |
| performance | 1364 | 1815 | 777 | 730 | 2497 |

### By source mix

| multi | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| single-source | 5657 | 968 | 819 | 289 | 3581 |
| multi-source | 2057 | 1254 | 363 | 99 | 341 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 253 | 988 | 366 | 169 | 281 |
| single-source | 1161 | 828 | 415 | 595 | 2658 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| eventbrite_api | 2232 | 32 | 93 | 35 | 2072 |
| donyc | 1399 | 519 | 632 | 60 | 188 |
| venue_site | 1073 | 870 | 25 | 52 | 126 |
| allevents | 837 | 267 | 68 | 70 | 432 |
| songkick | 691 | 329 | 0 | 71 | 291 |
| dice | 451 | 135 | 157 | 33 | 126 |
| eventbrite | 237 | 6 | 80 | 2 | 149 |
| ohmyrockness | 146 | 48 | 63 | 15 | 20 |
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
| allevents | 147 | 240 | 97 | 56 | 297 |
| amny_events | 2 | 0 | 0 | 1 | 9 |
| brooklynpaper_events | 0 | 0 | 0 | 0 | 7 |
| classicalvoice | 0 | 5 | 0 | 0 | 0 |
| clubfreetime | 44 | 11 | 10 | 0 | 6 |
| dice | 81 | 118 | 51 | 43 | 158 |
| donyc | 519 | 423 | 156 | 11 | 290 |
| eventbrite | 19 | 4 | 4 | 21 | 189 |
| eventbrite_api | 132 | 58 | 9 | 535 | 1498 |
| humanitix_events | 0 | 0 | 0 | 0 | 1 |
| nyc_permitted_events | 0 | 4 | 0 | 0 | 0 |
| nycnoise | 1 | 11 | 23 | 2 | 7 |
| ohmyrockness | 64 | 26 | 37 | 17 | 2 |
| resident_advisor | 4 | 1 | 1 | 69 | 20 |
| songkick | 276 | 312 | 88 | 4 | 11 |
| venue_site | 125 | 603 | 305 | 5 | 35 |

### By borough (dedupe stage; known to be unreliable outside NYC)

| borough | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| Manhattan | 4784 | 1880 | 709 | 263 | 1932 |
| Brooklyn | 1854 | 314 | 396 | 103 | 1041 |
| Queens | 478 | 28 | 68 | 8 | 374 |
| unknown | 419 | 0 | 2 | 6 | 411 |
| Bronx | 104 | 0 | 2 | 7 | 95 |
| Staten Island | 75 | 0 | 5 | 1 | 69 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W02 | 1196 | 334 | 213 | 83 | 566 |
| W01 | 1058 | 303 | 182 | 46 | 527 |
| W03 | 1055 | 340 | 151 | 70 | 494 |
| W04 | 959 | 320 | 143 | 51 | 445 |
| W06 | 659 | 202 | 107 | 39 | 311 |
| W05 | 640 | 212 | 122 | 31 | 275 |
| W53 | 585 | 152 | 86 | 21 | 326 |
| W07 | 581 | 180 | 101 | 18 | 282 |
| W08 | 572 | 179 | 77 | 29 | 287 |
| no date | 409 | 0 | 0 | 0 | 409 |
