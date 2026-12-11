# Event display — missing data and map fit

Generated from `data/eventdisplay/event_display.parquet` (7,633 events). Shown = displayed at or above the field threshold; hidden = a value is stored but below threshold; missing = no candidate value from any source.

## Field coverage

| field | shown | hidden (stored) | missing | shown % |
|---|---|---|---|---|
| name | 5380 | 1893 | 360 | 70.5% |
| performers | 4173 | 510 | 2950 | 54.7% |
| date | 7188 | 88 | 357 | 94.2% |
| start | 6916 | 217 | 500 | 90.6% |
| doors | 1176 | 3 | 6454 | 15.4% |
| end | 1765 | 2275 | 3593 | 23.1% |
| venue_name | 6613 | 603 | 417 | 86.6% |
| room | 678 | 0 | 6955 | 8.9% |
| ticket_url | 3737 | 1976 | 1920 | 49.0% |
| info_url | 5426 | 1487 | 720 | 71.1% |
| price | 3961 | 53 | 3619 | 51.9% |
| age_policy | 1207 | 823 | 5603 | 15.8% |
| status | 182 | 20 | 7431 | 2.4% |

## Events by combination of missing display-rule fields (date, venue, name, performers)

| req_missing | events |
|---|---|
| none | 3355 |
| performers | 1745 |
| name + performers | 830 |
| name | 621 |
| name + performers + venue_name | 389 |
| name + performers + date + venue_name | 383 |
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
| performers + doors + room + age_policy + status | 569 |
| name + performers + doors + end + room + ticket_url + price + age_policy + status | 437 |
| doors + end + room + price + age_policy + status | 384 |
| name + performers + date + start + doors + end + venue_name + room + ticket_url + info_url + price + age_policy + status | 359 |
| name + doors + end + room + ticket_url + price + age_policy + status | 348 |
| doors + end + room + ticket_url + info_url + age_policy + status | 331 |
| name + performers + doors + end + room + ticket_url + age_policy + status | 301 |
| doors + end + room + ticket_url + info_url + price + age_policy + status | 280 |
| doors + end + room + ticket_url + price + age_policy + status | 252 |
| name + performers + doors + end + venue_name + room + ticket_url + age_policy + status | 241 |
| room + age_policy + status | 220 |
| doors + room + age_policy + status | 182 |
| performers + room + age_policy + status | 166 |
| performers + doors + end + room + ticket_url + info_url + age_policy + status | 161 |
| doors + end + room + age_policy + status | 131 |

## Map fit

| fit_class | events |
|---|---|
| fit | 1655 |
| likely_fit | 913 |
| borderline | 1501 |
| unlikely_fit | 2499 |
| out | 1065 |

Out / unlikely_fit by category:

| fit_category | events |
|---|---|
| other | 1876 |
| DJ non-vinyl | 508 |
| comedy | 256 |
| outside NYC | 225 |
| class/workshop | 186 |
| theatre | 111 |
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
| displayable | 1837 |
| fit | 1518 |
| missing fields | 731 |
| missing fields + fit | 3547 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 7039 | 1833 | 1496 | 700 | 3010 |
| parent_series | 357 | 0 | 0 | 0 | 357 |
| listing_only | 144 | 0 | 3 | 8 | 133 |
| parent_festival | 93 | 4 | 19 | 23 | 47 |

Fit class by event kind:

| event_kind | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| listing_only | 45 | 0 | 8 | 45 | 46 |
| parent_festival | 9 | 23 | 4 | 24 | 33 |
| parent_series | 0 | 0 | 0 | 0 | 357 |
| performance | 1447 | 1632 | 901 | 996 | 2063 |

### By source mix

| multi | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| single-source | 5337 | 643 | 1056 | 487 | 3151 |
| multi-source | 2296 | 1194 | 462 | 244 | 396 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 347 | 1158 | 280 | 243 | 268 |
| single-source | 1154 | 497 | 633 | 822 | 2231 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| donyc | 1680 | 566 | 667 | 123 | 324 |
| allevents | 1372 | 159 | 137 | 143 | 933 |
| eventbrite_api | 706 | 1 | 11 | 3 | 691 |
| dice | 646 | 143 | 213 | 48 | 242 |
| nycjazzrecord | 635 | 503 | 4 | 124 | 4 |
| songkick | 511 | 93 | 14 | 48 | 356 |
| venue_site | 464 | 262 | 116 | 45 | 41 |
| eventbrite | 434 | 4 | 126 | 13 | 291 |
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
| allevents | 230 | 183 | 119 | 154 | 686 |
| amny_events | 2 | 0 | 0 | 1 | 9 |
| brooklynpaper_events | 0 | 1 | 2 | 1 | 11 |
| classicalvoice | 0 | 2 | 1 | 0 | 0 |
| clubfreetime | 69 | 79 | 33 | 0 | 25 |
| dice | 105 | 136 | 55 | 155 | 195 |
| donyc | 478 | 572 | 117 | 136 | 377 |
| eventbrite | 29 | 11 | 6 | 50 | 338 |
| eventbrite_api | 11 | 1 | 3 | 322 | 369 |
| humanitix | 0 | 0 | 0 | 0 | 2 |
| humanitix_events | 0 | 1 | 0 | 0 | 5 |
| jambase | 1 | 4 | 3 | 0 | 0 |
| nyc_permitted_events | 0 | 8 | 2 | 0 | 3 |
| nycgovparks_events | 2 | 0 | 0 | 0 | 3 |
| nycjazzrecord | 8 | 376 | 251 | 0 | 0 |
| nycnoise | 14 | 26 | 74 | 16 | 4 |
| ohmyrockness | 81 | 8 | 43 | 8 | 4 |
| partiful | 2 | 0 | 0 | 1 | 3 |
| resident_advisor | 8 | 0 | 2 | 215 | 33 |
| salsavida | 12 | 0 | 1 | 0 | 3 |
| songkick | 355 | 106 | 35 | 5 | 10 |
| venue_site | 94 | 141 | 166 | 1 | 62 |

### By borough (dedupe stage; known to be unreliable outside NYC)

| borough | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| Manhattan | 4714 | 1454 | 873 | 515 | 1872 |
| Brooklyn | 1921 | 336 | 549 | 157 | 879 |
| unknown | 462 | 1 | 5 | 3 | 453 |
| Queens | 421 | 42 | 86 | 41 | 252 |
| Bronx | 64 | 2 | 3 | 13 | 46 |
| Staten Island | 51 | 2 | 2 | 2 | 45 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W50 | 2113 | 491 | 452 | 249 | 921 |
| W49 | 2010 | 444 | 442 | 193 | 931 |
| W51 | 1686 | 459 | 361 | 175 | 691 |
| W52 | 863 | 285 | 156 | 75 | 347 |
| W53 | 604 | 158 | 107 | 39 | 300 |
| no date | 357 | 0 | 0 | 0 | 357 |
