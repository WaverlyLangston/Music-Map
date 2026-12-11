# Event display — missing data and map fit

Generated from `data/eventdisplay/event_display.parquet` (7,595 events). Shown = displayed at or above the field threshold; hidden = a value is stored but below threshold; missing = no candidate value from any source.

## Field coverage

| field | shown | hidden (stored) | missing | shown % |
|---|---|---|---|---|
| name | 5337 | 1899 | 359 | 70.3% |
| performers | 4164 | 510 | 2921 | 54.8% |
| date | 6741 | 498 | 356 | 88.8% |
| start | 6878 | 218 | 499 | 90.6% |
| doors | 1178 | 3 | 6414 | 15.5% |
| end | 1761 | 2275 | 3559 | 23.2% |
| venue_name | 6575 | 604 | 416 | 86.6% |
| room | 678 | 0 | 6917 | 8.9% |
| ticket_url | 3737 | 1975 | 1883 | 49.2% |
| info_url | 5425 | 1440 | 730 | 71.4% |
| price | 3946 | 53 | 3596 | 52.0% |
| age_policy | 1208 | 823 | 5564 | 15.9% |
| status | 182 | 20 | 7393 | 2.4% |

## Events by combination of missing display-rule fields (date, venue, name, performers)

| req_missing | events |
|---|---|
| none | 2975 |
| performers | 1672 |
| name + performers | 830 |
| name | 626 |
| date | 413 |
| name + performers + venue_name | 389 |
| name + performers + date + venue_name | 382 |
| venue_name | 123 |
| performers + venue_name | 103 |
| performers + date | 51 |
| name + venue_name | 23 |
| name + performers + date | 4 |
| name + date | 4 |

## Most common combinations of all missing fields

| all_missing | events |
|---|---|
| performers + doors + room + age_policy + status | 568 |
| name + performers + doors + end + room + ticket_url + price + age_policy + status | 437 |
| doors + end + room + price + age_policy + status | 384 |
| name + performers + date + start + doors + end + venue_name + room + ticket_url + info_url + price + age_policy + status | 358 |
| name + doors + end + room + ticket_url + price + age_policy + status | 349 |
| name + performers + doors + end + room + ticket_url + age_policy + status | 300 |
| doors + end + room + ticket_url + info_url + age_policy + status | 272 |
| doors + end + room + ticket_url + price + age_policy + status | 248 |
| name + performers + doors + end + venue_name + room + ticket_url + age_policy + status | 241 |
| room + age_policy + status | 220 |
| doors + end + room + ticket_url + info_url + price + age_policy + status | 196 |
| doors + room + age_policy + status | 179 |
| performers + room + age_policy + status | 166 |
| performers + doors + end + room + ticket_url + info_url + age_policy + status | 133 |
| doors + end + room + age_policy + status | 129 |

## Map fit

| fit_class | events |
|---|---|
| fit | 1641 |
| likely_fit | 900 |
| borderline | 1498 |
| unlikely_fit | 2492 |
| out | 1064 |

Out / unlikely_fit by category:

| fit_category | events |
|---|---|
| other | 1868 |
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
| displayable | 1575 |
| fit | 1400 |
| missing fields | 966 |
| missing fields + fit | 3654 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 7003 | 1571 | 1378 | 936 | 3118 |
| parent_series | 356 | 0 | 0 | 0 | 356 |
| listing_only | 143 | 0 | 3 | 7 | 133 |
| parent_festival | 93 | 4 | 19 | 23 | 47 |

Fit class by event kind:

| event_kind | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| listing_only | 45 | 0 | 7 | 45 | 46 |
| parent_festival | 9 | 23 | 4 | 24 | 33 |
| parent_series | 0 | 0 | 0 | 0 | 356 |
| performance | 1444 | 1618 | 889 | 995 | 2057 |

### By source mix

| multi | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| single-source | 5316 | 394 | 945 | 718 | 3259 |
| multi-source | 2279 | 1181 | 455 | 248 | 395 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 341 | 1152 | 277 | 243 | 266 |
| single-source | 1157 | 489 | 623 | 821 | 2226 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| donyc | 1680 | 563 | 664 | 125 | 328 |
| allevents | 1372 | 158 | 137 | 144 | 933 |
| eventbrite_api | 706 | 1 | 11 | 3 | 691 |
| dice | 646 | 143 | 213 | 48 | 242 |
| nycjazzrecord | 637 | 504 | 5 | 124 | 4 |
| songkick | 514 | 96 | 14 | 48 | 356 |
| eventbrite | 433 | 4 | 126 | 13 | 290 |
| venue_site | 423 | 0 | 0 | 277 | 146 |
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
| donyc | 479 | 570 | 118 | 136 | 377 |
| eventbrite | 29 | 11 | 6 | 49 | 338 |
| eventbrite_api | 11 | 1 | 3 | 322 | 369 |
| humanitix | 0 | 0 | 0 | 0 | 2 |
| humanitix_events | 0 | 1 | 0 | 0 | 5 |
| jambase | 1 | 4 | 3 | 0 | 0 |
| nyc_permitted_events | 0 | 8 | 2 | 0 | 3 |
| nycgovparks_events | 2 | 0 | 0 | 0 | 3 |
| nycjazzrecord | 9 | 375 | 253 | 0 | 0 |
| nycnoise | 14 | 26 | 74 | 16 | 4 |
| ohmyrockness | 81 | 8 | 43 | 8 | 4 |
| partiful | 2 | 0 | 0 | 1 | 3 |
| resident_advisor | 8 | 0 | 2 | 215 | 33 |
| salsavida | 12 | 0 | 1 | 0 | 3 |
| songkick | 355 | 109 | 35 | 5 | 10 |
| venue_site | 89 | 127 | 150 | 1 | 56 |

### By borough (dedupe stage; known to be unreliable outside NYC)

| borough | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| Manhattan | 4711 | 1207 | 782 | 757 | 1965 |
| Brooklyn | 1887 | 321 | 522 | 150 | 894 |
| unknown | 461 | 1 | 5 | 3 | 452 |
| Queens | 421 | 42 | 86 | 41 | 252 |
| Bronx | 64 | 2 | 3 | 13 | 46 |
| Staten Island | 51 | 2 | 2 | 2 | 45 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W50 | 2107 | 440 | 425 | 296 | 946 |
| W49 | 1998 | 402 | 423 | 227 | 946 |
| W51 | 1677 | 396 | 336 | 230 | 715 |
| W52 | 854 | 213 | 126 | 142 | 373 |
| W53 | 603 | 124 | 90 | 71 | 318 |
| no date | 356 | 0 | 0 | 0 | 356 |
