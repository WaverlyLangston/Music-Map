# Event display — missing data and map fit

Generated from `data/eventdisplay/event_display.parquet` (7,852 events). Shown = displayed at or above the field threshold; hidden = a value is stored but below threshold; missing = no candidate value from any source.

## Field coverage

| field | shown | hidden (stored) | missing | shown % |
|---|---|---|---|---|
| name | 5599 | 1874 | 379 | 71.3% |
| performers | 4275 | 514 | 3063 | 54.4% |
| date | 7388 | 88 | 376 | 94.1% |
| start | 7102 | 224 | 526 | 90.4% |
| doors | 1243 | 3 | 6606 | 15.8% |
| end | 1765 | 2275 | 3812 | 22.5% |
| venue_name | 6816 | 602 | 434 | 86.8% |
| room | 753 | 0 | 7099 | 9.6% |
| ticket_url | 3740 | 2050 | 2062 | 47.6% |
| info_url | 5424 | 1702 | 726 | 69.1% |
| price | 4080 | 52 | 3720 | 52.0% |
| age_policy | 1328 | 780 | 5744 | 16.9% |
| status | 199 | 20 | 7633 | 2.5% |

## Events by combination of missing display-rule fields (date, venue, name, performers)

| req_missing | events |
|---|---|
| none | 3483 |
| performers | 1839 |
| name + performers | 835 |
| name | 597 |
| name + performers + date + venue_name | 402 |
| name + performers + venue_name | 388 |
| venue_name | 120 |
| performers + venue_name | 103 |
| date | 48 |
| name + venue_name | 23 |
| performers + date | 6 |
| name + performers + date | 4 |
| name + date | 4 |

## Most common combinations of all missing fields

| all_missing | events |
|---|---|
| performers + doors + room + age_policy + status | 568 |
| name + performers + doors + end + room + ticket_url + price + age_policy + status | 437 |
| name + performers + date + start + doors + end + venue_name + room + ticket_url + info_url + price + age_policy + status | 378 |
| doors + end + room + price + age_policy + status | 372 |
| doors + end + room + ticket_url + info_url + age_policy + status | 364 |
| name + doors + end + room + ticket_url + price + age_policy + status | 337 |
| doors + end + room + ticket_url + info_url + price + age_policy + status | 306 |
| name + performers + doors + end + room + ticket_url + age_policy + status | 302 |
| doors + end + room + ticket_url + price + age_policy + status | 248 |
| name + performers + doors + end + venue_name + room + ticket_url + age_policy + status | 241 |
| room + age_policy + status | 196 |
| performers + doors + end + room + ticket_url + info_url + age_policy + status | 187 |
| doors + room + age_policy + status | 179 |
| performers + room + age_policy + status | 160 |
| doors + end + room + age_policy + status | 128 |

## Map fit

| fit_class | events |
|---|---|
| fit | 1697 |
| likely_fit | 947 |
| borderline | 1529 |
| unlikely_fit | 2591 |
| out | 1088 |

Out / unlikely_fit by category:

| fit_category | events |
|---|---|
| other | 1962 |
| DJ non-vinyl | 529 |
| comedy | 256 |
| outside NYC | 225 |
| class/workshop | 190 |
| theatre | 113 |
| grey area | 78 |
| social/networking | 70 |
| market | 69 |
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
| displayable | 1898 |
| fit | 1585 |
| missing fields | 746 |
| missing fields + fit | 3623 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 7229 | 1894 | 1563 | 706 | 3066 |
| parent_series | 376 | 0 | 0 | 0 | 376 |
| listing_only | 152 | 0 | 3 | 15 | 134 |
| parent_festival | 95 | 4 | 19 | 25 | 47 |

Fit class by event kind:

| event_kind | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| listing_only | 46 | 0 | 15 | 45 | 46 |
| parent_festival | 9 | 26 | 3 | 24 | 33 |
| parent_series | 0 | 0 | 0 | 0 | 376 |
| performance | 1474 | 1671 | 929 | 1019 | 2136 |

### By source mix

| multi | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| single-source | 5502 | 674 | 1095 | 508 | 3225 |
| multi-source | 2350 | 1224 | 490 | 238 | 398 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 364 | 1179 | 283 | 242 | 282 |
| single-source | 1165 | 518 | 664 | 846 | 2309 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| donyc | 1679 | 568 | 670 | 121 | 320 |
| allevents | 1372 | 161 | 140 | 141 | 930 |
| eventbrite_api | 706 | 1 | 11 | 3 | 691 |
| venue_site | 671 | 306 | 179 | 72 | 114 |
| dice | 647 | 148 | 214 | 44 | 241 |
| nycjazzrecord | 636 | 505 | 3 | 124 | 4 |
| songkick | 504 | 97 | 13 | 45 | 349 |
| eventbrite | 434 | 4 | 126 | 13 | 291 |
| resident_advisor | 257 | 1 | 149 | 1 | 106 |
| clubfreetime | 206 | 1 | 0 | 111 | 94 |
| ohmyrockness | 144 | 44 | 63 | 8 | 29 |
| nycnoise | 134 | 57 | 17 | 43 | 17 |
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
| allevents | 230 | 185 | 117 | 154 | 686 |
| amny_events | 2 | 0 | 0 | 1 | 9 |
| brooklynpaper_events | 0 | 1 | 2 | 1 | 11 |
| classicalvoice | 0 | 2 | 1 | 0 | 0 |
| clubfreetime | 69 | 79 | 33 | 0 | 25 |
| dice | 103 | 136 | 56 | 155 | 197 |
| donyc | 474 | 573 | 116 | 136 | 380 |
| eventbrite | 29 | 11 | 6 | 50 | 338 |
| eventbrite_api | 11 | 1 | 3 | 322 | 369 |
| humanitix | 0 | 0 | 0 | 0 | 2 |
| humanitix_events | 0 | 1 | 0 | 0 | 5 |
| jambase | 1 | 4 | 3 | 0 | 0 |
| nyc_permitted_events | 0 | 8 | 2 | 0 | 3 |
| nycgovparks_events | 2 | 0 | 0 | 0 | 3 |
| nycjazzrecord | 7 | 384 | 245 | 0 | 0 |
| nycnoise | 14 | 25 | 75 | 16 | 4 |
| ohmyrockness | 80 | 8 | 44 | 8 | 4 |
| partiful | 2 | 0 | 0 | 1 | 3 |
| resident_advisor | 8 | 0 | 2 | 214 | 33 |
| salsavida | 12 | 0 | 1 | 0 | 3 |
| songkick | 347 | 109 | 33 | 5 | 10 |
| venue_site | 138 | 170 | 208 | 25 | 130 |

### By borough (dedupe stage; known to be unreliable outside NYC)

| borough | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| Manhattan | 4822 | 1505 | 905 | 520 | 1892 |
| Brooklyn | 2007 | 344 | 582 | 169 | 912 |
| unknown | 481 | 1 | 5 | 3 | 472 |
| Queens | 427 | 44 | 88 | 39 | 256 |
| Bronx | 64 | 2 | 3 | 13 | 46 |
| Staten Island | 51 | 2 | 2 | 2 | 45 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W50 | 2170 | 518 | 471 | 249 | 932 |
| W49 | 2059 | 467 | 451 | 199 | 942 |
| W51 | 1722 | 465 | 372 | 176 | 709 |
| W52 | 898 | 287 | 172 | 81 | 358 |
| W53 | 627 | 161 | 119 | 41 | 306 |
| no date | 376 | 0 | 0 | 0 | 376 |
