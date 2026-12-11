# Event display — missing data and map fit

Generated from `data/eventdisplay/event_display.parquet` (7,652 events). Shown = displayed at or above the field threshold; hidden = a value is stored but below threshold; missing = no candidate value from any source.

## Field coverage

| field | shown | hidden (stored) | missing | shown % |
|---|---|---|---|---|
| name | 5397 | 1893 | 362 | 70.5% |
| performers | 4177 | 510 | 2965 | 54.6% |
| date | 7205 | 88 | 359 | 94.2% |
| start | 6935 | 216 | 501 | 90.6% |
| doors | 1178 | 3 | 6471 | 15.4% |
| end | 1763 | 2277 | 3612 | 23.0% |
| venue_name | 6630 | 603 | 419 | 86.6% |
| room | 679 | 0 | 6973 | 8.9% |
| ticket_url | 3737 | 1991 | 1924 | 48.8% |
| info_url | 5425 | 1505 | 722 | 70.9% |
| price | 3967 | 53 | 3632 | 51.8% |
| age_policy | 1211 | 823 | 5618 | 15.8% |
| status | 182 | 20 | 7450 | 2.4% |

## Events by combination of missing display-rule fields (date, venue, name, performers)

| req_missing | events |
|---|---|
| none | 3360 |
| performers | 1757 |
| name + performers | 831 |
| name | 620 |
| name + performers + venue_name | 389 |
| name + performers + date + venue_name | 385 |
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
| name + performers + date + start + doors + end + venue_name + room + ticket_url + info_url + price + age_policy + status | 361 |
| name + doors + end + room + ticket_url + price + age_policy + status | 348 |
| doors + end + room + ticket_url + info_url + age_policy + status | 335 |
| name + performers + doors + end + room + ticket_url + age_policy + status | 303 |
| doors + end + room + ticket_url + info_url + price + age_policy + status | 282 |
| doors + end + room + ticket_url + price + age_policy + status | 252 |
| name + performers + doors + end + venue_name + room + ticket_url + age_policy + status | 241 |
| room + age_policy + status | 220 |
| doors + room + age_policy + status | 182 |
| performers + room + age_policy + status | 165 |
| performers + doors + end + room + ticket_url + info_url + age_policy + status | 163 |
| doors + end + room + age_policy + status | 131 |

## Map fit

| fit_class | events |
|---|---|
| fit | 1658 |
| likely_fit | 909 |
| borderline | 1509 |
| unlikely_fit | 2510 |
| out | 1066 |

Out / unlikely_fit by category:

| fit_category | events |
|---|---|
| other | 1885 |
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
| displayable | 1837 |
| fit | 1523 |
| missing fields | 730 |
| missing fields + fit | 3562 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 7056 | 1833 | 1501 | 699 | 3023 |
| parent_series | 359 | 0 | 0 | 0 | 359 |
| listing_only | 144 | 0 | 3 | 8 | 133 |
| parent_festival | 93 | 4 | 19 | 23 | 47 |

Fit class by event kind:

| event_kind | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| listing_only | 45 | 0 | 8 | 44 | 47 |
| parent_festival | 9 | 24 | 3 | 24 | 33 |
| parent_series | 0 | 0 | 0 | 0 | 359 |
| performance | 1455 | 1634 | 898 | 998 | 2071 |

### By source mix

| multi | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| single-source | 5359 | 645 | 1061 | 487 | 3166 |
| multi-source | 2293 | 1192 | 462 | 243 | 396 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 347 | 1160 | 275 | 242 | 269 |
| single-source | 1162 | 498 | 634 | 824 | 2241 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| donyc | 1680 | 567 | 667 | 122 | 324 |
| allevents | 1372 | 159 | 137 | 143 | 933 |
| eventbrite_api | 706 | 1 | 11 | 3 | 691 |
| dice | 646 | 143 | 213 | 48 | 242 |
| nycjazzrecord | 635 | 503 | 4 | 124 | 4 |
| songkick | 508 | 90 | 14 | 48 | 356 |
| venue_site | 484 | 264 | 121 | 45 | 54 |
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
| allevents | 230 | 184 | 118 | 154 | 686 |
| amny_events | 2 | 0 | 0 | 1 | 9 |
| brooklynpaper_events | 0 | 1 | 2 | 1 | 11 |
| classicalvoice | 0 | 2 | 1 | 0 | 0 |
| clubfreetime | 69 | 79 | 33 | 0 | 25 |
| dice | 105 | 136 | 55 | 154 | 196 |
| donyc | 478 | 573 | 116 | 136 | 377 |
| eventbrite | 29 | 11 | 6 | 50 | 338 |
| eventbrite_api | 11 | 1 | 3 | 322 | 369 |
| humanitix | 0 | 0 | 0 | 0 | 2 |
| humanitix_events | 0 | 1 | 0 | 0 | 5 |
| jambase | 1 | 4 | 3 | 0 | 0 |
| nyc_permitted_events | 0 | 8 | 2 | 0 | 3 |
| nycgovparks_events | 2 | 0 | 0 | 0 | 3 |
| nycjazzrecord | 8 | 377 | 250 | 0 | 0 |
| nycnoise | 14 | 26 | 74 | 16 | 4 |
| ohmyrockness | 81 | 8 | 43 | 8 | 4 |
| partiful | 2 | 0 | 0 | 1 | 3 |
| resident_advisor | 8 | 0 | 2 | 215 | 33 |
| salsavida | 12 | 0 | 1 | 0 | 3 |
| songkick | 355 | 104 | 34 | 5 | 10 |
| venue_site | 102 | 143 | 166 | 3 | 70 |

### By borough (dedupe stage; known to be unreliable outside NYC)

| borough | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| Manhattan | 4716 | 1454 | 876 | 514 | 1872 |
| Brooklyn | 1936 | 336 | 551 | 157 | 892 |
| unknown | 464 | 1 | 5 | 3 | 455 |
| Queens | 421 | 42 | 86 | 41 | 252 |
| Bronx | 64 | 2 | 3 | 13 | 46 |
| Staten Island | 51 | 2 | 2 | 2 | 45 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W50 | 2116 | 492 | 453 | 248 | 923 |
| W49 | 2014 | 444 | 442 | 193 | 935 |
| W51 | 1692 | 461 | 361 | 175 | 695 |
| W52 | 866 | 284 | 157 | 75 | 350 |
| W53 | 605 | 156 | 110 | 39 | 300 |
| no date | 359 | 0 | 0 | 0 | 359 |
