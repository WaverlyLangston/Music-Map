# Event display — missing data and map fit

Generated from `data/eventdisplay/event_display.parquet` (7,717 events). Shown = displayed at or above the field threshold; hidden = a value is stored but below threshold; missing = no candidate value from any source.

## Field coverage

| field | shown | hidden (stored) | missing | shown % |
|---|---|---|---|---|
| name | 5458 | 1888 | 371 | 70.7% |
| performers | 4214 | 510 | 2993 | 54.6% |
| date | 7261 | 88 | 368 | 94.1% |
| start | 6988 | 219 | 510 | 90.6% |
| doors | 1194 | 3 | 6520 | 15.5% |
| end | 1764 | 2277 | 3676 | 22.9% |
| venue_name | 6686 | 603 | 428 | 86.6% |
| room | 695 | 0 | 7022 | 9.0% |
| ticket_url | 3741 | 2000 | 1976 | 48.5% |
| info_url | 5426 | 1565 | 726 | 70.3% |
| price | 4017 | 53 | 3647 | 52.1% |
| age_policy | 1221 | 823 | 5673 | 15.8% |
| status | 187 | 20 | 7510 | 2.4% |

## Events by combination of missing display-rule fields (date, venue, name, performers)

| req_missing | events |
|---|---|
| none | 3405 |
| performers | 1774 |
| name + performers | 833 |
| name | 612 |
| name + performers + date + venue_name | 394 |
| name + performers + venue_name | 389 |
| venue_name | 122 |
| performers + venue_name | 103 |
| date | 48 |
| name + venue_name | 23 |
| performers + date | 6 |
| name + performers + date | 4 |
| name + date | 4 |

## Most common combinations of all missing fields

| all_missing | events |
|---|---|
| performers + doors + room + age_policy + status | 569 |
| name + performers + doors + end + room + ticket_url + price + age_policy + status | 437 |
| doors + end + room + price + age_policy + status | 377 |
| name + performers + date + start + doors + end + venue_name + room + ticket_url + info_url + price + age_policy + status | 370 |
| doors + end + room + ticket_url + info_url + age_policy + status | 352 |
| name + doors + end + room + ticket_url + price + age_policy + status | 347 |
| name + performers + doors + end + room + ticket_url + age_policy + status | 301 |
| doors + end + room + ticket_url + info_url + price + age_policy + status | 298 |
| doors + end + room + ticket_url + price + age_policy + status | 252 |
| name + performers + doors + end + venue_name + room + ticket_url + age_policy + status | 241 |
| room + age_policy + status | 222 |
| doors + room + age_policy + status | 180 |
| performers + doors + end + room + ticket_url + info_url + age_policy + status | 175 |
| performers + room + age_policy + status | 166 |
| doors + end + room + age_policy + status | 131 |

## Map fit

| fit_class | events |
|---|---|
| fit | 1676 |
| likely_fit | 922 |
| borderline | 1525 |
| unlikely_fit | 2526 |
| out | 1068 |

Out / unlikely_fit by category:

| fit_category | events |
|---|---|
| other | 1902 |
| DJ non-vinyl | 509 |
| comedy | 256 |
| outside NYC | 225 |
| class/workshop | 187 |
| theatre | 112 |
| grey area | 77 |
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
| displayable | 1862 |
| fit | 1543 |
| missing fields | 736 |
| missing fields + fit | 3576 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 7108 | 1858 | 1521 | 702 | 3027 |
| parent_series | 368 | 0 | 0 | 0 | 368 |
| listing_only | 148 | 0 | 3 | 11 | 134 |
| parent_festival | 93 | 4 | 19 | 23 | 47 |

Fit class by event kind:

| event_kind | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| listing_only | 46 | 0 | 11 | 45 | 46 |
| parent_festival | 9 | 23 | 4 | 24 | 33 |
| parent_series | 0 | 0 | 0 | 0 | 368 |
| performance | 1470 | 1653 | 907 | 999 | 2079 |

### By source mix

| multi | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| single-source | 5400 | 656 | 1067 | 494 | 3183 |
| multi-source | 2317 | 1206 | 476 | 242 | 393 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 357 | 1168 | 280 | 242 | 270 |
| single-source | 1168 | 508 | 642 | 826 | 2256 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| donyc | 1682 | 570 | 668 | 121 | 323 |
| allevents | 1372 | 160 | 140 | 142 | 930 |
| eventbrite_api | 706 | 1 | 11 | 3 | 691 |
| dice | 646 | 143 | 213 | 47 | 243 |
| nycjazzrecord | 637 | 505 | 4 | 124 | 4 |
| venue_site | 535 | 280 | 137 | 56 | 62 |
| songkick | 509 | 92 | 14 | 47 | 356 |
| eventbrite | 434 | 4 | 126 | 13 | 291 |
| resident_advisor | 258 | 1 | 150 | 1 | 106 |
| clubfreetime | 206 | 1 | 0 | 111 | 94 |
| ohmyrockness | 144 | 43 | 64 | 8 | 29 |
| nycnoise | 134 | 57 | 16 | 43 | 18 |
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
| allevents | 230 | 182 | 120 | 154 | 686 |
| amny_events | 2 | 0 | 0 | 1 | 9 |
| brooklynpaper_events | 0 | 1 | 2 | 1 | 11 |
| classicalvoice | 0 | 2 | 1 | 0 | 0 |
| clubfreetime | 69 | 79 | 33 | 0 | 25 |
| dice | 106 | 136 | 54 | 155 | 195 |
| donyc | 478 | 575 | 116 | 136 | 377 |
| eventbrite | 29 | 11 | 6 | 50 | 338 |
| eventbrite_api | 11 | 1 | 3 | 322 | 369 |
| humanitix | 0 | 0 | 0 | 0 | 2 |
| humanitix_events | 0 | 1 | 0 | 0 | 5 |
| jambase | 1 | 4 | 3 | 0 | 0 |
| nyc_permitted_events | 0 | 8 | 2 | 0 | 3 |
| nycgovparks_events | 2 | 0 | 0 | 0 | 3 |
| nycjazzrecord | 8 | 379 | 250 | 0 | 0 |
| nycnoise | 14 | 25 | 75 | 16 | 4 |
| ohmyrockness | 81 | 8 | 43 | 8 | 4 |
| partiful | 2 | 0 | 0 | 1 | 3 |
| resident_advisor | 8 | 0 | 2 | 215 | 33 |
| salsavida | 12 | 0 | 1 | 0 | 3 |
| songkick | 355 | 105 | 34 | 5 | 10 |
| venue_site | 117 | 159 | 177 | 4 | 78 |

### By borough (dedupe stage; known to be unreliable outside NYC)

| borough | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| Manhattan | 4750 | 1478 | 879 | 518 | 1875 |
| Brooklyn | 1954 | 336 | 568 | 160 | 890 |
| unknown | 473 | 1 | 5 | 3 | 464 |
| Queens | 425 | 43 | 86 | 40 | 256 |
| Bronx | 64 | 2 | 3 | 13 | 46 |
| Staten Island | 51 | 2 | 2 | 2 | 45 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W50 | 2132 | 498 | 460 | 250 | 924 |
| W49 | 2030 | 452 | 444 | 198 | 936 |
| W51 | 1703 | 468 | 366 | 173 | 696 |
| W52 | 874 | 285 | 163 | 76 | 350 |
| W53 | 610 | 159 | 110 | 39 | 302 |
| no date | 368 | 0 | 0 | 0 | 368 |
