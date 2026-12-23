# Event display — missing data and map fit

Generated from `data/eventdisplay/event_display.parquet` (8,388 events). Shown = displayed at or above the field threshold; hidden = a value is stored but below threshold; missing = no candidate value from any source.

## Field coverage

| field | shown | hidden (stored) | missing | shown % |
|---|---|---|---|---|
| name | 7012 | 927 | 449 | 83.6% |
| performers | 4374 | 357 | 3657 | 52.1% |
| date | 7886 | 55 | 447 | 94.0% |
| start | 7668 | 156 | 564 | 91.4% |
| doors | 1826 | 8 | 6554 | 21.8% |
| end | 2747 | 2011 | 3630 | 32.7% |
| venue_name | 7554 | 380 | 454 | 90.1% |
| room | 1255 | 0 | 7133 | 15.0% |
| ticket_url | 6037 | 1068 | 1283 | 72.0% |
| info_url | 7401 | 538 | 449 | 88.2% |
| price | 4906 | 9 | 3473 | 58.5% |
| age_policy | 2312 | 327 | 5749 | 27.6% |
| status | 85 | 1 | 8302 | 1.0% |

## Events by combination of missing display-rule fields (date, venue, name, performers)

| req_missing | events |
|---|---|
| none | 3963 |
| performers | 2816 |
| name + performers + date + venue_name | 452 |
| name + performers | 367 |
| name | 358 |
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
| doors + end + room + ticket_url + price + age_policy + status | 354 |
| room + status | 280 |
| doors + end + price + age_policy + status | 262 |
| name + doors + end + room + ticket_url + price + age_policy + status | 245 |
| doors + end + room + ticket_url + info_url + price + age_policy + status | 195 |
| doors + end + age_policy + status | 194 |
| name + performers + doors + end + room + ticket_url + price + age_policy + status | 191 |
| doors + end + room + age_policy + status | 183 |
| doors + room + age_policy + status | 134 |

## Map fit

| fit_class | events |
|---|---|
| fit | 1961 |
| likely_fit | 1204 |
| borderline | 1406 |
| unlikely_fit | 2903 |
| out | 914 |

Out / unlikely_fit by category:

| fit_category | events |
|---|---|
| other | 1660 |
| class/workshop | 521 |
| comedy | 462 |
| DJ non-vinyl | 368 |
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
| displayable | 2796 |
| fit | 1200 |
| missing fields | 372 |
| missing fields + fit | 4020 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 7818 | 2793 | 1182 | 368 | 3475 |
| parent_series | 447 | 0 | 0 | 0 | 447 |
| parent_festival | 73 | 3 | 18 | 4 | 48 |
| listing_only | 50 | 0 | 0 | 0 | 50 |

Fit class by event kind:

| event_kind | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| listing_only | 28 | 0 | 0 | 9 | 13 |
| parent_festival | 21 | 1 | 6 | 26 | 19 |
| parent_series | 0 | 0 | 0 | 0 | 447 |
| performance | 1357 | 1960 | 1198 | 879 | 2424 |

### By source mix

| multi | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| single-source | 6153 | 1368 | 826 | 267 | 3692 |
| multi-source | 2235 | 1428 | 374 | 105 | 328 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 232 | 1098 | 438 | 178 | 289 |
| single-source | 1174 | 863 | 766 | 736 | 2614 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| eventbrite_api | 2232 | 66 | 96 | 11 | 2059 |
| venue_site | 1716 | 1282 | 78 | 94 | 262 |
| donyc | 1402 | 589 | 594 | 49 | 170 |
| allevents | 837 | 284 | 64 | 81 | 408 |
| songkick | 683 | 350 | 13 | 49 | 271 |
| dice | 451 | 155 | 149 | 20 | 127 |
| eventbrite | 237 | 7 | 80 | 3 | 147 |
| ohmyrockness | 144 | 47 | 62 | 15 | 20 |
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
| allevents | 116 | 257 | 109 | 56 | 299 |
| amny_events | 2 | 0 | 0 | 1 | 9 |
| brooklynpaper_events | 0 | 0 | 0 | 0 | 7 |
| classicalvoice | 0 | 5 | 0 | 0 | 0 |
| clubfreetime | 44 | 11 | 10 | 0 | 6 |
| dice | 74 | 119 | 57 | 43 | 158 |
| donyc | 459 | 452 | 187 | 12 | 292 |
| eventbrite | 22 | 6 | 4 | 29 | 176 |
| eventbrite_api | 163 | 69 | 8 | 657 | 1335 |
| humanitix_events | 0 | 0 | 0 | 0 | 1 |
| nyc_permitted_events | 0 | 4 | 0 | 0 | 0 |
| nycnoise | 1 | 11 | 23 | 2 | 7 |
| ohmyrockness | 63 | 25 | 37 | 17 | 2 |
| resident_advisor | 4 | 2 | 0 | 69 | 20 |
| songkick | 261 | 307 | 100 | 4 | 11 |
| venue_site | 197 | 693 | 669 | 24 | 133 |

### By borough (dedupe stage; known to be unreliable outside NYC)

| borough | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| Manhattan | 5309 | 2398 | 714 | 216 | 1981 |
| Brooklyn | 1935 | 364 | 404 | 115 | 1052 |
| Queens | 506 | 33 | 73 | 27 | 373 |
| unknown | 457 | 0 | 2 | 6 | 449 |
| Bronx | 106 | 1 | 2 | 7 | 96 |
| Staten Island | 75 | 0 | 5 | 1 | 69 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W02 | 1283 | 419 | 212 | 76 | 576 |
| W01 | 1149 | 386 | 183 | 42 | 538 |
| W03 | 1136 | 430 | 150 | 55 | 501 |
| W04 | 1044 | 385 | 155 | 53 | 451 |
| W06 | 723 | 255 | 106 | 36 | 326 |
| W05 | 700 | 268 | 115 | 30 | 287 |
| W07 | 651 | 236 | 100 | 36 | 279 |
| W08 | 636 | 233 | 90 | 21 | 292 |
| W53 | 619 | 184 | 89 | 23 | 323 |
| no date | 447 | 0 | 0 | 0 | 447 |
