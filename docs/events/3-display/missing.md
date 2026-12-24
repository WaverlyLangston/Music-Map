# Event display — missing data and map fit

Generated from `data/eventdisplay/event_display.parquet` (8,474 events). Shown = displayed at or above the field threshold; hidden = a value is stored but below threshold; missing = no candidate value from any source.

## Field coverage

| field | shown | hidden (stored) | missing | shown % |
|---|---|---|---|---|
| name | 7101 | 924 | 449 | 83.8% |
| performers | 4458 | 358 | 3658 | 52.6% |
| date | 7972 | 55 | 447 | 94.1% |
| start | 7754 | 155 | 565 | 91.5% |
| doors | 1828 | 7 | 6639 | 21.6% |
| end | 2747 | 2009 | 3718 | 32.4% |
| venue_name | 7640 | 380 | 454 | 90.2% |
| room | 1255 | 0 | 7219 | 14.8% |
| ticket_url | 6038 | 1068 | 1368 | 71.3% |
| info_url | 7401 | 624 | 449 | 87.3% |
| price | 4908 | 8 | 3558 | 57.9% |
| age_policy | 2317 | 324 | 5833 | 27.3% |
| status | 87 | 1 | 8386 | 1.0% |

## Events by combination of missing display-rule fields (date, venue, name, performers)

| req_missing | events |
|---|---|
| none | 4050 |
| performers | 2818 |
| name + performers + date + venue_name | 452 |
| name + performers | 367 |
| name | 355 |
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
| performers + doors + room + age_policy + status | 1012 |
| performers + doors + room + status | 677 |
| doors + end + room + price + age_policy + status | 639 |
| name + performers + date + start + doors + end + venue_name + room + ticket_url + info_url + price + age_policy + status | 447 |
| end + status | 413 |
| performers + doors + end + room + age_policy + status | 369 |
| doors + end + room + ticket_url + price + age_policy + status | 356 |
| room + status | 285 |
| doors + end + room + ticket_url + info_url + price + age_policy + status | 279 |
| doors + end + price + age_policy + status | 262 |
| name + doors + end + room + ticket_url + price + age_policy + status | 241 |
| doors + end + age_policy + status | 194 |
| name + performers + doors + end + room + ticket_url + price + age_policy + status | 191 |
| doors + end + room + age_policy + status | 182 |
| doors + room + age_policy + status | 134 |

## Map fit

| fit_class | events |
|---|---|
| fit | 1959 |
| likely_fit | 1209 |
| borderline | 1409 |
| unlikely_fit | 2980 |
| out | 917 |

Out / unlikely_fit by category:

| fit_category | events |
|---|---|
| other | 1738 |
| class/workshop | 521 |
| comedy | 462 |
| DJ non-vinyl | 370 |
| talk/screening | 233 |
| social/networking | 194 |
| theatre | 86 |
| fitness | 76 |
| market | 66 |
| exhibition/tour | 63 |
| grey area | 60 |
| musical | 20 |
| trivia | 8 |

## Displayable and why not

| why | events |
|---|---|
| displayable | 2801 |
| fit | 1282 |
| missing fields | 371 |
| missing fields + fit | 4020 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 7904 | 2798 | 1264 | 367 | 3475 |
| parent_series | 447 | 0 | 0 | 0 | 447 |
| parent_festival | 73 | 3 | 18 | 4 | 48 |
| listing_only | 50 | 0 | 0 | 0 | 50 |

Fit class by event kind:

| event_kind | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| listing_only | 28 | 0 | 0 | 9 | 13 |
| parent_festival | 21 | 1 | 6 | 26 | 19 |
| parent_series | 0 | 0 | 0 | 0 | 447 |
| performance | 1360 | 1958 | 1203 | 882 | 2501 |

### By source mix

| multi | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| single-source | 6231 | 1370 | 905 | 268 | 3688 |
| multi-source | 2243 | 1431 | 377 | 103 | 332 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 237 | 1096 | 439 | 180 | 291 |
| single-source | 1172 | 863 | 770 | 737 | 2689 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| eventbrite_api | 2231 | 66 | 96 | 10 | 2059 |
| venue_site | 1802 | 1283 | 160 | 94 | 265 |
| donyc | 1404 | 589 | 595 | 50 | 170 |
| allevents | 837 | 286 | 63 | 80 | 408 |
| songkick | 683 | 350 | 15 | 50 | 268 |
| dice | 451 | 157 | 147 | 20 | 127 |
| eventbrite | 237 | 7 | 80 | 3 | 147 |
| ohmyrockness | 143 | 47 | 62 | 14 | 20 |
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
| allevents | 117 | 258 | 107 | 57 | 298 |
| amny_events | 2 | 0 | 0 | 1 | 9 |
| brooklynpaper_events | 0 | 0 | 0 | 0 | 7 |
| classicalvoice | 0 | 5 | 0 | 0 | 0 |
| clubfreetime | 44 | 11 | 10 | 0 | 6 |
| dice | 72 | 119 | 59 | 43 | 158 |
| donyc | 460 | 452 | 188 | 12 | 292 |
| eventbrite | 22 | 6 | 4 | 29 | 176 |
| eventbrite_api | 163 | 68 | 8 | 657 | 1335 |
| humanitix_events | 0 | 0 | 0 | 0 | 1 |
| nyc_permitted_events | 0 | 4 | 0 | 0 | 0 |
| nycnoise | 1 | 11 | 23 | 2 | 7 |
| ohmyrockness | 63 | 24 | 37 | 17 | 2 |
| resident_advisor | 4 | 1 | 1 | 69 | 20 |
| songkick | 260 | 306 | 102 | 4 | 11 |
| venue_site | 201 | 694 | 670 | 26 | 211 |

### By borough (dedupe stage; known to be unreliable outside NYC)

| borough | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| Manhattan | 5310 | 2398 | 713 | 217 | 1982 |
| Brooklyn | 2020 | 369 | 487 | 113 | 1051 |
| Queens | 506 | 33 | 73 | 27 | 373 |
| unknown | 457 | 0 | 2 | 6 | 449 |
| Bronx | 106 | 1 | 2 | 7 | 96 |
| Staten Island | 75 | 0 | 5 | 1 | 69 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W02 | 1299 | 420 | 228 | 75 | 576 |
| W01 | 1162 | 386 | 196 | 43 | 537 |
| W03 | 1153 | 431 | 167 | 54 | 501 |
| W04 | 1052 | 387 | 161 | 53 | 451 |
| W06 | 732 | 255 | 115 | 35 | 327 |
| W05 | 706 | 269 | 120 | 30 | 287 |
| W07 | 659 | 236 | 108 | 37 | 278 |
| W08 | 641 | 233 | 94 | 21 | 293 |
| W53 | 623 | 184 | 93 | 23 | 323 |
| no date | 447 | 0 | 0 | 0 | 447 |
