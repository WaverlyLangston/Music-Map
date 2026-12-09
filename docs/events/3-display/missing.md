# Event display — missing data and map fit

Generated from `data/eventdisplay/event_display.parquet` (7,613 events). Shown = displayed at or above the field threshold; hidden = a value is stored but below threshold; missing = no candidate value from any source.

## Field coverage

| field | shown | hidden (stored) | missing | shown % |
|---|---|---|---|---|
| name | 5362 | 1889 | 362 | 70.4% |
| performers | 4097 | 518 | 2998 | 53.8% |
| date | 6738 | 516 | 359 | 88.5% |
| start | 6891 | 220 | 502 | 90.5% |
| doors | 1196 | 2 | 6415 | 15.7% |
| end | 1761 | 2278 | 3574 | 23.1% |
| venue_name | 6590 | 604 | 419 | 86.6% |
| room | 700 | 0 | 6913 | 9.2% |
| ticket_url | 3739 | 2004 | 1870 | 49.1% |
| info_url | 5427 | 1462 | 724 | 71.3% |
| price | 4153 | 65 | 3395 | 54.6% |
| age_policy | 1234 | 823 | 5556 | 16.2% |
| status | 180 | 20 | 7413 | 2.4% |

## Events by combination of missing display-rule fields (date, venue, name, performers)

| req_missing | events |
|---|---|
| none | 2976 |
| performers | 1678 |
| name + performers | 828 |
| name | 618 |
| name + performers + venue_name | 389 |
| name + performers + date + venue_name | 385 |
| date | 353 |
| performers + date | 129 |
| venue_name | 123 |
| performers + venue_name | 103 |
| name + venue_name | 23 |
| name + performers + date | 4 |
| name + date | 4 |

## Most common combinations of all missing fields

| all_missing | events |
|---|---|
| performers + doors + room + age_policy + status | 569 |
| name + performers + doors + end + room + ticket_url + price + age_policy + status | 437 |
| doors + end + room + price + age_policy + status | 380 |
| name + performers + date + start + doors + end + venue_name + room + ticket_url + info_url + price + age_policy + status | 361 |
| name + doors + end + room + ticket_url + price + age_policy + status | 341 |
| name + performers + doors + end + room + ticket_url + age_policy + status | 299 |
| doors + end + room + ticket_url + info_url + age_policy + status | 266 |
| doors + end + room + ticket_url + price + age_policy + status | 247 |
| name + performers + doors + end + venue_name + room + ticket_url + age_policy + status | 241 |
| room + age_policy + status | 220 |
| doors + end + room + ticket_url + info_url + price + age_policy + status | 197 |
| doors + room + age_policy + status | 179 |
| performers + room + age_policy + status | 166 |
| doors + end + room + age_policy + status | 133 |
| performers + doors + end + room + ticket_url + info_url + age_policy + status | 132 |

## Map fit

| fit_class | events |
|---|---|
| fit | 1646 |
| likely_fit | 906 |
| borderline | 1503 |
| unlikely_fit | 2493 |
| out | 1065 |

Out / unlikely_fit by category:

| fit_category | events |
|---|---|
| other | 1870 |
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
| displayable | 1579 |
| fit | 1397 |
| missing fields | 973 |
| missing fields + fit | 3664 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 7017 | 1575 | 1375 | 942 | 3125 |
| parent_series | 359 | 0 | 0 | 0 | 359 |
| listing_only | 143 | 0 | 3 | 7 | 133 |
| parent_festival | 94 | 4 | 19 | 24 | 47 |

Fit class by event kind:

| event_kind | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| listing_only | 45 | 0 | 7 | 45 | 46 |
| parent_festival | 9 | 25 | 3 | 24 | 33 |
| parent_series | 0 | 0 | 0 | 0 | 359 |
| performance | 1449 | 1621 | 896 | 996 | 2055 |

### By source mix

| multi | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| single-source | 5316 | 382 | 943 | 726 | 3265 |
| multi-source | 2297 | 1197 | 454 | 247 | 399 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 342 | 1157 | 287 | 242 | 269 |
| single-source | 1161 | 489 | 619 | 823 | 2224 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| donyc | 1681 | 565 | 666 | 124 | 326 |
| allevents | 1372 | 158 | 133 | 144 | 937 |
| eventbrite_api | 706 | 1 | 11 | 3 | 691 |
| dice | 646 | 143 | 213 | 48 | 242 |
| nycjazzrecord | 635 | 502 | 3 | 126 | 4 |
| songkick | 511 | 99 | 15 | 46 | 351 |
| venue_site | 441 | 0 | 0 | 285 | 156 |
| eventbrite | 434 | 4 | 126 | 13 | 291 |
| resident_advisor | 258 | 1 | 150 | 1 | 106 |
| clubfreetime | 206 | 1 | 0 | 111 | 94 |
| ohmyrockness | 144 | 44 | 63 | 8 | 29 |
| nycnoise | 134 | 56 | 17 | 44 | 17 |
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
| allevents | 229 | 183 | 119 | 154 | 687 |
| amny_events | 2 | 0 | 0 | 1 | 9 |
| brooklynpaper_events | 0 | 1 | 2 | 1 | 11 |
| classicalvoice | 0 | 2 | 1 | 0 | 0 |
| clubfreetime | 69 | 79 | 33 | 0 | 25 |
| dice | 105 | 136 | 55 | 155 | 195 |
| donyc | 479 | 571 | 118 | 136 | 377 |
| eventbrite | 29 | 11 | 6 | 50 | 338 |
| eventbrite_api | 11 | 1 | 3 | 322 | 369 |
| humanitix | 0 | 0 | 0 | 0 | 2 |
| humanitix_events | 0 | 1 | 0 | 0 | 5 |
| jambase | 1 | 4 | 3 | 0 | 0 |
| nyc_permitted_events | 0 | 8 | 2 | 0 | 3 |
| nycgovparks_events | 2 | 0 | 0 | 0 | 3 |
| nycjazzrecord | 7 | 376 | 252 | 0 | 0 |
| nycnoise | 14 | 26 | 74 | 16 | 4 |
| ohmyrockness | 80 | 8 | 44 | 8 | 4 |
| partiful | 2 | 0 | 0 | 1 | 3 |
| resident_advisor | 8 | 0 | 2 | 215 | 33 |
| salsavida | 12 | 0 | 1 | 0 | 3 |
| songkick | 351 | 111 | 34 | 5 | 10 |
| venue_site | 102 | 128 | 157 | 1 | 53 |

### By borough (dedupe stage; known to be unreliable outside NYC)

| borough | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| Manhattan | 4723 | 1214 | 779 | 757 | 1973 |
| Brooklyn | 1890 | 318 | 522 | 157 | 893 |
| unknown | 464 | 1 | 5 | 3 | 455 |
| Queens | 421 | 42 | 86 | 41 | 252 |
| Bronx | 64 | 2 | 3 | 13 | 46 |
| Staten Island | 51 | 2 | 2 | 2 | 45 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W50 | 2124 | 448 | 425 | 300 | 951 |
| W49 | 1999 | 401 | 422 | 229 | 947 |
| W51 | 1678 | 395 | 335 | 234 | 714 |
| W52 | 852 | 212 | 125 | 142 | 373 |
| W53 | 601 | 123 | 90 | 68 | 320 |
| no date | 359 | 0 | 0 | 0 | 359 |
