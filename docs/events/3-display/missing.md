# Event display — missing data and map fit

Generated from `data/eventdisplay/event_display.parquet` (7,698 events). Shown = displayed at or above the field threshold; hidden = a value is stored but below threshold; missing = no candidate value from any source.

## Field coverage

| field | shown | hidden (stored) | missing | shown % |
|---|---|---|---|---|
| name | 5440 | 1894 | 364 | 70.7% |
| performers | 4208 | 510 | 2980 | 54.7% |
| date | 7249 | 88 | 361 | 94.2% |
| start | 6978 | 216 | 504 | 90.6% |
| doors | 1188 | 3 | 6507 | 15.4% |
| end | 1763 | 2276 | 3659 | 22.9% |
| venue_name | 6674 | 603 | 421 | 86.7% |
| room | 691 | 0 | 7007 | 9.0% |
| ticket_url | 3737 | 1990 | 1971 | 48.5% |
| info_url | 5427 | 1550 | 721 | 70.5% |
| price | 4006 | 53 | 3639 | 52.0% |
| age_policy | 1221 | 823 | 5654 | 15.9% |
| status | 182 | 20 | 7496 | 2.4% |

## Events by combination of missing display-rule fields (date, venue, name, performers)

| req_missing | events |
|---|---|
| none | 3392 |
| performers | 1768 |
| name + performers | 833 |
| name | 619 |
| name + performers + venue_name | 389 |
| name + performers + date + venue_name | 387 |
| venue_name | 122 |
| performers + venue_name | 103 |
| date | 49 |
| name + venue_name | 23 |
| performers + date | 6 |
| name + performers + date | 4 |
| name + date | 3 |

## Most common combinations of all missing fields

| all_missing | events |
|---|---|
| performers + doors + room + age_policy + status | 568 |
| name + performers + doors + end + room + ticket_url + price + age_policy + status | 437 |
| doors + end + room + price + age_policy + status | 377 |
| name + performers + date + start + doors + end + venue_name + room + ticket_url + info_url + price + age_policy + status | 363 |
| doors + end + room + ticket_url + info_url + age_policy + status | 349 |
| name + doors + end + room + ticket_url + price + age_policy + status | 348 |
| name + performers + doors + end + room + ticket_url + age_policy + status | 303 |
| doors + end + room + ticket_url + info_url + price + age_policy + status | 298 |
| doors + end + room + ticket_url + price + age_policy + status | 252 |
| name + performers + doors + end + venue_name + room + ticket_url + age_policy + status | 241 |
| room + age_policy + status | 220 |
| doors + room + age_policy + status | 182 |
| performers + doors + end + room + ticket_url + info_url + age_policy + status | 174 |
| performers + room + age_policy + status | 166 |
| doors + end + room + age_policy + status | 131 |

## Map fit

| fit_class | events |
|---|---|
| fit | 1676 |
| likely_fit | 924 |
| borderline | 1518 |
| unlikely_fit | 2514 |
| out | 1066 |

Out / unlikely_fit by category:

| fit_category | events |
|---|---|
| other | 1889 |
| DJ non-vinyl | 509 |
| comedy | 256 |
| outside NYC | 225 |
| class/workshop | 187 |
| theatre | 112 |
| grey area | 77 |
| market | 69 |
| social/networking | 69 |
| talk/screening | 65 |
| musical | 41 |
| exhibition/tour | 29 |
| fitness | 28 |
| karaoke | 15 |
| trivia | 8 |
| dueling pianos | 1 |

## Displayable and why not

| why | events |
|---|---|
| displayable | 1860 |
| fit | 1532 |
| missing fields | 740 |
| missing fields + fit | 3566 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 7095 | 1856 | 1510 | 704 | 3025 |
| parent_series | 361 | 0 | 0 | 0 | 361 |
| listing_only | 148 | 0 | 3 | 12 | 133 |
| parent_festival | 94 | 4 | 19 | 24 | 47 |

Fit class by event kind:

| event_kind | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| listing_only | 45 | 0 | 12 | 45 | 46 |
| parent_festival | 9 | 25 | 3 | 24 | 33 |
| parent_series | 0 | 0 | 0 | 0 | 361 |
| performance | 1464 | 1651 | 909 | 997 | 2074 |

### By source mix

| multi | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| single-source | 5397 | 662 | 1068 | 497 | 3170 |
| multi-source | 2301 | 1198 | 464 | 243 | 396 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 349 | 1163 | 278 | 242 | 269 |
| single-source | 1169 | 513 | 646 | 824 | 2245 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| donyc | 1682 | 569 | 667 | 122 | 324 |
| allevents | 1372 | 160 | 137 | 142 | 933 |
| eventbrite_api | 706 | 1 | 11 | 3 | 691 |
| dice | 646 | 143 | 213 | 48 | 242 |
| nycjazzrecord | 635 | 502 | 5 | 124 | 4 |
| venue_site | 526 | 284 | 129 | 56 | 57 |
| songkick | 509 | 91 | 14 | 48 | 356 |
| eventbrite | 433 | 4 | 126 | 13 | 290 |
| resident_advisor | 258 | 1 | 150 | 1 | 106 |
| clubfreetime | 206 | 1 | 0 | 111 | 94 |
| ohmyrockness | 144 | 43 | 64 | 8 | 29 |
| nycnoise | 134 | 56 | 16 | 44 | 18 |
| salsavida | 16 | 0 | 0 | 1 | 15 |
| brooklynpaper_events | 15 | 0 | 0 | 3 | 12 |
| nyc_permitted_events | 13 | 0 | 0 | 10 | 3 |
| amny_events | 12 | 0 | 0 | 0 | 12 |
| jambase | 8 | 5 | 0 | 2 | 1 |
| humanitix_events | 6 | 0 | 0 | 1 | 5 |
| partiful | 6 | 0 | 0 | 0 | 6 |
| nycgovparks_events | 5 | 0 | 0 | 0 | 5 |
| classicalvoice | 3 | 0 | 0 | 3 | 0 |
| humanitix | 2 | 0 | 0 | 0 | 2 |

Fit class by first source:

| first_source | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| allevents | 230 | 181 | 121 | 154 | 686 |
| amny_events | 2 | 0 | 0 | 1 | 9 |
| brooklynpaper_events | 0 | 1 | 2 | 1 | 11 |
| classicalvoice | 0 | 2 | 1 | 0 | 0 |
| clubfreetime | 69 | 79 | 33 | 0 | 25 |
| dice | 105 | 136 | 55 | 155 | 195 |
| donyc | 478 | 575 | 116 | 136 | 377 |
| eventbrite | 29 | 11 | 6 | 49 | 338 |
| eventbrite_api | 11 | 1 | 3 | 322 | 369 |
| humanitix | 0 | 0 | 0 | 0 | 2 |
| humanitix_events | 0 | 1 | 0 | 0 | 5 |
| jambase | 1 | 4 | 3 | 0 | 0 |
| nyc_permitted_events | 0 | 8 | 2 | 0 | 3 |
| nycgovparks_events | 2 | 0 | 0 | 0 | 3 |
| nycjazzrecord | 9 | 378 | 248 | 0 | 0 |
| nycnoise | 14 | 26 | 74 | 16 | 4 |
| ohmyrockness | 81 | 8 | 43 | 8 | 4 |
| partiful | 2 | 0 | 0 | 1 | 3 |
| resident_advisor | 8 | 0 | 2 | 215 | 33 |
| salsavida | 12 | 0 | 1 | 0 | 3 |
| songkick | 355 | 105 | 34 | 5 | 10 |
| venue_site | 110 | 160 | 180 | 3 | 73 |

### By borough (dedupe stage; known to be unreliable outside NYC)

| borough | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| Manhattan | 4754 | 1477 | 883 | 521 | 1873 |
| Brooklyn | 1942 | 336 | 553 | 160 | 893 |
| unknown | 466 | 1 | 5 | 3 | 457 |
| Queens | 421 | 42 | 86 | 41 | 252 |
| Bronx | 64 | 2 | 3 | 13 | 46 |
| Staten Island | 51 | 2 | 2 | 2 | 45 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W50 | 2130 | 498 | 455 | 252 | 925 |
| W49 | 2030 | 452 | 444 | 198 | 936 |
| W51 | 1701 | 468 | 364 | 174 | 695 |
| W52 | 869 | 285 | 159 | 76 | 349 |
| W53 | 607 | 157 | 110 | 40 | 300 |
| no date | 361 | 0 | 0 | 0 | 361 |
