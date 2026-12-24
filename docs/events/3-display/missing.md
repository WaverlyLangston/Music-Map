# Event display — missing data and map fit

Generated from `data/eventdisplay/event_display.parquet` (8,524 events). Shown = displayed at or above the field threshold; hidden = a value is stored but below threshold; missing = no candidate value from any source.

## Field coverage

| field | shown | hidden (stored) | missing | shown % |
|---|---|---|---|---|
| name | 7160 | 915 | 449 | 84.0% |
| performers | 4459 | 358 | 3707 | 52.3% |
| date | 8022 | 55 | 447 | 94.1% |
| start | 7820 | 142 | 562 | 91.7% |
| doors | 1855 | 7 | 6662 | 21.8% |
| end | 2747 | 2006 | 3771 | 32.2% |
| venue_name | 7694 | 376 | 454 | 90.3% |
| room | 1343 | 0 | 7181 | 15.8% |
| ticket_url | 6100 | 1060 | 1364 | 71.6% |
| info_url | 7454 | 621 | 449 | 87.4% |
| price | 4997 | 8 | 3519 | 58.6% |
| age_policy | 2352 | 317 | 5855 | 27.6% |
| status | 93 | 1 | 8430 | 1.1% |

## Events by combination of missing display-rule fields (date, venue, name, performers)

| req_missing | events |
|---|---|
| none | 4059 |
| performers | 2870 |
| name + performers + date + venue_name | 452 |
| name + performers | 366 |
| name | 349 |
| name + performers + venue_name | 174 |
| performers + venue_name | 149 |
| date | 46 |
| venue_name | 44 |
| name + venue_name | 11 |
| name + performers + date | 2 |
| performers + date | 2 |

## Most common combinations of all missing fields

| all_missing | events |
|---|---|
| performers + doors + room + age_policy + status | 1011 |
| performers + doors + room + status | 677 |
| doors + end + room + price + age_policy + status | 610 |
| name + performers + date + start + doors + end + venue_name + room + ticket_url + info_url + price + age_policy + status | 447 |
| end + status | 416 |
| performers + doors + end + room + age_policy + status | 369 |
| doors + end + room + ticket_url + price + age_policy + status | 352 |
| room + status | 285 |
| doors + end + room + ticket_url + info_url + price + age_policy + status | 278 |
| doors + end + price + age_policy + status | 262 |
| name + doors + end + room + ticket_url + price + age_policy + status | 239 |
| doors + end + age_policy + status | 215 |
| name + performers + doors + end + room + ticket_url + price + age_policy + status | 189 |
| doors + end + room + age_policy + status | 183 |
| doors + room + age_policy + status | 134 |

## Map fit

| fit_class | events |
|---|---|
| fit | 1960 |
| likely_fit | 1235 |
| borderline | 1420 |
| unlikely_fit | 2992 |
| out | 917 |

Out / unlikely_fit by category:

| fit_category | events |
|---|---|
| other | 1747 |
| class/workshop | 522 |
| comedy | 462 |
| DJ non-vinyl | 370 |
| talk/screening | 233 |
| social/networking | 194 |
| theatre | 87 |
| fitness | 76 |
| market | 66 |
| exhibition/tour | 63 |
| grey area | 60 |
| musical | 21 |
| trivia | 8 |

## Displayable and why not

| why | events |
|---|---|
| displayable | 2821 |
| fit | 1271 |
| missing fields | 376 |
| missing fields + fit | 4056 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 7954 | 2818 | 1253 | 372 | 3511 |
| parent_series | 447 | 0 | 0 | 0 | 447 |
| parent_festival | 73 | 3 | 18 | 4 | 48 |
| listing_only | 50 | 0 | 0 | 0 | 50 |

Fit class by event kind:

| event_kind | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| listing_only | 28 | 0 | 0 | 9 | 13 |
| parent_festival | 21 | 1 | 6 | 26 | 19 |
| parent_series | 0 | 0 | 0 | 0 | 447 |
| performance | 1371 | 1959 | 1229 | 882 | 2513 |

### By source mix

| multi | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| single-source | 6257 | 1372 | 894 | 267 | 3724 |
| multi-source | 2267 | 1449 | 377 | 109 | 332 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 232 | 1099 | 462 | 179 | 295 |
| single-source | 1188 | 861 | 773 | 738 | 2697 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| eventbrite_api | 2231 | 66 | 96 | 10 | 2059 |
| venue_site | 1852 | 1285 | 160 | 97 | 310 |
| donyc | 1401 | 598 | 586 | 49 | 168 |
| allevents | 837 | 287 | 62 | 82 | 406 |
| songkick | 685 | 357 | 15 | 49 | 264 |
| dice | 451 | 157 | 147 | 20 | 127 |
| eventbrite | 237 | 7 | 80 | 3 | 147 |
| ohmyrockness | 144 | 48 | 61 | 16 | 19 |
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
| allevents | 115 | 257 | 113 | 56 | 296 |
| amny_events | 2 | 0 | 0 | 1 | 9 |
| brooklynpaper_events | 0 | 0 | 0 | 0 | 7 |
| classicalvoice | 0 | 5 | 0 | 0 | 0 |
| clubfreetime | 44 | 11 | 10 | 0 | 6 |
| dice | 72 | 119 | 59 | 43 | 158 |
| donyc | 448 | 450 | 198 | 12 | 293 |
| eventbrite | 22 | 6 | 4 | 29 | 176 |
| eventbrite_api | 163 | 68 | 8 | 657 | 1335 |
| humanitix_events | 0 | 0 | 0 | 0 | 1 |
| nyc_permitted_events | 0 | 4 | 0 | 0 | 0 |
| nycnoise | 1 | 11 | 23 | 2 | 7 |
| ohmyrockness | 61 | 25 | 39 | 17 | 2 |
| resident_advisor | 4 | 1 | 1 | 69 | 20 |
| songkick | 255 | 309 | 106 | 4 | 11 |
| venue_site | 233 | 694 | 674 | 27 | 224 |

### By borough (dedupe stage; known to be unreliable outside NYC)

| borough | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| Manhattan | 5353 | 2409 | 712 | 220 | 2012 |
| Brooklyn | 2027 | 378 | 477 | 115 | 1057 |
| Queens | 506 | 33 | 73 | 27 | 373 |
| unknown | 457 | 0 | 2 | 6 | 449 |
| Bronx | 106 | 1 | 2 | 7 | 96 |
| Staten Island | 75 | 0 | 5 | 1 | 69 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W02 | 1306 | 426 | 224 | 77 | 579 |
| W01 | 1168 | 388 | 196 | 42 | 542 |
| W03 | 1160 | 432 | 166 | 56 | 506 |
| W04 | 1057 | 391 | 159 | 53 | 454 |
| W06 | 737 | 256 | 114 | 35 | 332 |
| W05 | 711 | 270 | 119 | 31 | 291 |
| W07 | 662 | 238 | 108 | 36 | 280 |
| W08 | 647 | 235 | 93 | 23 | 296 |
| W53 | 629 | 185 | 92 | 23 | 329 |
| no date | 447 | 0 | 0 | 0 | 447 |
