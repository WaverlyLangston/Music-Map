# Event display — missing data and map fit

Generated from `data/eventdisplay/event_display.parquet` (8,378 events). Shown = displayed at or above the field threshold; hidden = a value is stored but below threshold; missing = no candidate value from any source.

## Field coverage

| field | shown | hidden (stored) | missing | shown % |
|---|---|---|---|---|
| name | 6996 | 933 | 449 | 83.5% |
| performers | 4375 | 356 | 3647 | 52.2% |
| date | 7876 | 55 | 447 | 94.0% |
| start | 7656 | 157 | 565 | 91.4% |
| doors | 1790 | 8 | 6580 | 21.4% |
| end | 2747 | 2010 | 3621 | 32.8% |
| venue_name | 7543 | 381 | 454 | 90.0% |
| room | 1219 | 0 | 7159 | 14.6% |
| ticket_url | 6025 | 1068 | 1285 | 71.9% |
| info_url | 7389 | 540 | 449 | 88.2% |
| price | 4872 | 9 | 3497 | 58.2% |
| age_policy | 2290 | 334 | 5754 | 27.3% |
| status | 85 | 1 | 8292 | 1.0% |

## Events by combination of missing display-rule fields (date, venue, name, performers)

| req_missing | events |
|---|---|
| none | 3959 |
| performers | 2804 |
| name + performers + date + venue_name | 452 |
| name + performers | 368 |
| name | 362 |
| name + performers + venue_name | 176 |
| performers + venue_name | 150 |
| date | 46 |
| venue_name | 44 |
| name + venue_name | 13 |
| name + performers + date | 2 |
| performers + date | 2 |

## Most common combinations of all missing fields

| all_missing | events |
|---|---|
| performers + doors + room + age_policy + status | 1012 |
| performers + doors + room + status | 677 |
| doors + end + room + price + age_policy + status | 642 |
| name + performers + date + start + doors + end + venue_name + room + ticket_url + info_url + price + age_policy + status | 447 |
| end + status | 404 |
| performers + doors + end + room + age_policy + status | 369 |
| doors + end + room + ticket_url + price + age_policy + status | 354 |
| room + status | 280 |
| doors + end + price + age_policy + status | 262 |
| name + doors + end + room + ticket_url + price + age_policy + status | 245 |
| doors + end + room + ticket_url + info_url + price + age_policy + status | 194 |
| doors + end + age_policy + status | 194 |
| name + performers + doors + end + room + ticket_url + price + age_policy + status | 192 |
| doors + end + room + age_policy + status | 184 |
| doors + room + age_policy + status | 134 |

## Map fit

| fit_class | events |
|---|---|
| fit | 1955 |
| likely_fit | 1204 |
| borderline | 1411 |
| unlikely_fit | 2898 |
| out | 910 |

Out / unlikely_fit by category:

| fit_category | events |
|---|---|
| other | 1656 |
| class/workshop | 521 |
| comedy | 462 |
| DJ non-vinyl | 363 |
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
| displayable | 2791 |
| fit | 1201 |
| missing fields | 370 |
| missing fields + fit | 4016 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 7808 | 2789 | 1183 | 366 | 3470 |
| parent_series | 447 | 0 | 0 | 0 | 447 |
| parent_festival | 73 | 2 | 18 | 4 | 49 |
| listing_only | 50 | 0 | 0 | 0 | 50 |

Fit class by event kind:

| event_kind | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| listing_only | 28 | 0 | 0 | 9 | 13 |
| parent_festival | 22 | 1 | 5 | 26 | 19 |
| parent_series | 0 | 0 | 0 | 0 | 447 |
| performance | 1361 | 1954 | 1199 | 875 | 2419 |

### By source mix

| multi | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| single-source | 6151 | 1367 | 829 | 267 | 3688 |
| multi-source | 2227 | 1424 | 372 | 103 | 328 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 232 | 1096 | 434 | 178 | 287 |
| single-source | 1179 | 859 | 770 | 732 | 2611 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| eventbrite_api | 2231 | 66 | 96 | 10 | 2059 |
| venue_site | 1705 | 1280 | 78 | 94 | 253 |
| donyc | 1402 | 587 | 593 | 49 | 173 |
| allevents | 837 | 283 | 65 | 79 | 410 |
| songkick | 685 | 351 | 14 | 49 | 271 |
| dice | 451 | 155 | 149 | 20 | 127 |
| eventbrite | 237 | 7 | 80 | 3 | 147 |
| ohmyrockness | 144 | 46 | 62 | 16 | 20 |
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
| allevents | 117 | 255 | 108 | 57 | 300 |
| amny_events | 2 | 0 | 0 | 1 | 9 |
| brooklynpaper_events | 0 | 0 | 0 | 0 | 7 |
| classicalvoice | 0 | 5 | 0 | 0 | 0 |
| clubfreetime | 44 | 11 | 10 | 0 | 6 |
| dice | 74 | 119 | 57 | 43 | 158 |
| donyc | 462 | 450 | 187 | 11 | 292 |
| eventbrite | 22 | 6 | 4 | 29 | 176 |
| eventbrite_api | 163 | 68 | 8 | 657 | 1335 |
| humanitix_events | 0 | 0 | 0 | 0 | 1 |
| nyc_permitted_events | 0 | 4 | 0 | 0 | 0 |
| nycnoise | 1 | 11 | 23 | 2 | 7 |
| ohmyrockness | 63 | 25 | 37 | 17 | 2 |
| resident_advisor | 4 | 1 | 1 | 69 | 20 |
| songkick | 261 | 310 | 99 | 4 | 11 |
| venue_site | 198 | 690 | 670 | 20 | 127 |

### By borough (dedupe stage; known to be unreliable outside NYC)

| borough | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| Manhattan | 5299 | 2393 | 715 | 214 | 1977 |
| Brooklyn | 1935 | 364 | 404 | 115 | 1052 |
| Queens | 506 | 33 | 73 | 27 | 373 |
| unknown | 457 | 0 | 2 | 6 | 449 |
| Bronx | 106 | 1 | 2 | 7 | 96 |
| Staten Island | 75 | 0 | 5 | 1 | 69 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W02 | 1281 | 417 | 212 | 76 | 576 |
| W01 | 1148 | 385 | 184 | 42 | 537 |
| W03 | 1134 | 429 | 150 | 53 | 502 |
| W04 | 1042 | 384 | 156 | 53 | 449 |
| W06 | 721 | 255 | 106 | 35 | 325 |
| W05 | 700 | 268 | 115 | 30 | 287 |
| W07 | 651 | 236 | 100 | 37 | 278 |
| W08 | 635 | 233 | 89 | 21 | 292 |
| W53 | 619 | 184 | 89 | 23 | 323 |
| no date | 447 | 0 | 0 | 0 | 447 |
