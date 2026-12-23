# Event display — missing data and map fit

Generated from `data/eventdisplay/event_display.parquet` (8,294 events). Shown = displayed at or above the field threshold; hidden = a value is stored but below threshold; missing = no candidate value from any source.

## Field coverage

| field | shown | hidden (stored) | missing | shown % |
|---|---|---|---|---|
| name | 6912 | 933 | 449 | 83.3% |
| performers | 4296 | 355 | 3643 | 51.8% |
| date | 7792 | 55 | 447 | 93.9% |
| start | 7581 | 156 | 557 | 91.4% |
| doors | 1784 | 8 | 6502 | 21.5% |
| end | 2747 | 2011 | 3536 | 33.1% |
| venue_name | 7460 | 380 | 454 | 89.9% |
| room | 1219 | 0 | 7075 | 14.7% |
| ticket_url | 6019 | 1069 | 1206 | 72.6% |
| info_url | 7383 | 462 | 449 | 89.0% |
| price | 4861 | 11 | 3422 | 58.6% |
| age_policy | 2265 | 336 | 5693 | 27.3% |
| status | 85 | 1 | 8208 | 1.0% |

## Events by combination of missing display-rule fields (date, venue, name, performers)

| req_missing | events |
|---|---|
| none | 3881 |
| performers | 2798 |
| name + performers + date + venue_name | 452 |
| name + performers | 368 |
| name | 363 |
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
| performers + doors + room + age_policy + status | 1011 |
| performers + doors + room + status | 677 |
| doors + end + room + price + age_policy + status | 642 |
| name + performers + date + start + doors + end + venue_name + room + ticket_url + info_url + price + age_policy + status | 447 |
| end + status | 401 |
| performers + doors + end + room + age_policy + status | 369 |
| doors + end + room + ticket_url + price + age_policy + status | 354 |
| room + status | 267 |
| doors + end + price + age_policy + status | 262 |
| name + doors + end + room + ticket_url + price + age_policy + status | 246 |
| doors + end + age_policy + status | 194 |
| name + performers + doors + end + room + ticket_url + price + age_policy + status | 192 |
| doors + end + room + age_policy + status | 184 |
| doors + room + age_policy + status | 135 |
| room + age_policy + status | 127 |

## Map fit

| fit_class | events |
|---|---|
| fit | 1926 |
| likely_fit | 1162 |
| borderline | 1412 |
| unlikely_fit | 2894 |
| out | 900 |

Out / unlikely_fit by category:

| fit_category | events |
|---|---|
| other | 1652 |
| class/workshop | 521 |
| comedy | 461 |
| DJ non-vinyl | 355 |
| talk/screening | 233 |
| social/networking | 194 |
| theatre | 86 |
| fitness | 76 |
| market | 65 |
| exhibition/tour | 63 |
| grey area | 60 |
| musical | 20 |
| trivia | 8 |

## Displayable and why not

| why | events |
|---|---|
| displayable | 2724 |
| fit | 1190 |
| missing fields | 367 |
| missing fields + fit | 4013 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 7724 | 2722 | 1172 | 363 | 3467 |
| parent_series | 447 | 0 | 0 | 0 | 447 |
| parent_festival | 73 | 2 | 18 | 4 | 49 |
| listing_only | 50 | 0 | 0 | 0 | 50 |

Fit class by event kind:

| event_kind | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| listing_only | 28 | 0 | 0 | 9 | 13 |
| parent_festival | 22 | 1 | 5 | 26 | 19 |
| parent_series | 0 | 0 | 0 | 0 | 447 |
| performance | 1362 | 1925 | 1157 | 865 | 2415 |

### By source mix

| multi | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| single-source | 6070 | 1304 | 816 | 266 | 3684 |
| multi-source | 2224 | 1420 | 374 | 101 | 329 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 235 | 1094 | 430 | 177 | 288 |
| single-source | 1177 | 832 | 732 | 723 | 2606 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| eventbrite_api | 2231 | 65 | 96 | 11 | 2059 |
| venue_site | 1623 | 1217 | 65 | 92 | 249 |
| donyc | 1403 | 588 | 593 | 49 | 173 |
| allevents | 837 | 284 | 65 | 78 | 410 |
| songkick | 682 | 348 | 13 | 49 | 272 |
| dice | 451 | 153 | 151 | 20 | 127 |
| eventbrite | 237 | 7 | 80 | 3 | 147 |
| ohmyrockness | 144 | 46 | 63 | 15 | 20 |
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
| allevents | 118 | 256 | 107 | 56 | 300 |
| amny_events | 2 | 0 | 0 | 1 | 9 |
| brooklynpaper_events | 0 | 0 | 0 | 0 | 7 |
| classicalvoice | 0 | 5 | 0 | 0 | 0 |
| clubfreetime | 44 | 11 | 10 | 0 | 6 |
| dice | 76 | 119 | 55 | 43 | 158 |
| donyc | 462 | 452 | 186 | 11 | 292 |
| eventbrite | 22 | 6 | 4 | 29 | 176 |
| eventbrite_api | 163 | 68 | 8 | 657 | 1335 |
| humanitix_events | 0 | 0 | 0 | 0 | 1 |
| nyc_permitted_events | 0 | 4 | 0 | 0 | 0 |
| nycnoise | 1 | 11 | 23 | 2 | 7 |
| ohmyrockness | 64 | 25 | 36 | 17 | 2 |
| resident_advisor | 4 | 1 | 1 | 69 | 20 |
| songkick | 262 | 307 | 98 | 4 | 11 |
| venue_site | 194 | 661 | 634 | 11 | 123 |

### By borough (dedupe stage; known to be unreliable outside NYC)

| borough | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| Manhattan | 5216 | 2325 | 704 | 212 | 1975 |
| Brooklyn | 1935 | 365 | 404 | 114 | 1052 |
| Queens | 505 | 33 | 73 | 27 | 372 |
| unknown | 457 | 0 | 2 | 6 | 449 |
| Bronx | 106 | 1 | 2 | 7 | 96 |
| Staten Island | 75 | 0 | 5 | 1 | 69 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W02 | 1268 | 403 | 213 | 76 | 576 |
| W01 | 1128 | 372 | 178 | 41 | 537 |
| W03 | 1124 | 420 | 149 | 53 | 502 |
| W04 | 1030 | 376 | 152 | 53 | 449 |
| W06 | 716 | 251 | 106 | 35 | 324 |
| W05 | 692 | 262 | 115 | 30 | 285 |
| W07 | 645 | 231 | 100 | 36 | 278 |
| W08 | 630 | 228 | 89 | 21 | 292 |
| W53 | 614 | 181 | 88 | 22 | 323 |
| no date | 447 | 0 | 0 | 0 | 447 |
