# Event display — missing data and map fit

Generated from `data/eventdisplay/event_display.parquet` (8,517 events). Shown = displayed at or above the field threshold; hidden = a value is stored but below threshold; missing = no candidate value from any source.

## Field coverage

| field | shown | hidden (stored) | missing | shown % |
|---|---|---|---|---|
| name | 7154 | 914 | 449 | 84.0% |
| performers | 4458 | 358 | 3701 | 52.3% |
| date | 8015 | 55 | 447 | 94.1% |
| start | 7801 | 154 | 562 | 91.6% |
| doors | 1828 | 7 | 6682 | 21.5% |
| end | 2747 | 2011 | 3759 | 32.3% |
| venue_name | 7687 | 376 | 454 | 90.3% |
| room | 1317 | 0 | 7200 | 15.5% |
| ticket_url | 6093 | 1060 | 1364 | 71.5% |
| info_url | 7447 | 621 | 449 | 87.4% |
| price | 4971 | 8 | 3538 | 58.4% |
| age_policy | 2324 | 321 | 5872 | 27.3% |
| status | 93 | 1 | 8423 | 1.1% |

## Events by combination of missing display-rule fields (date, venue, name, performers)

| req_missing | events |
|---|---|
| none | 4058 |
| performers | 2864 |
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
| doors + end + room + price + age_policy + status | 633 |
| name + performers + date + start + doors + end + venue_name + room + ticket_url + info_url + price + age_policy + status | 447 |
| end + status | 415 |
| performers + doors + end + room + age_policy + status | 369 |
| doors + end + room + ticket_url + price + age_policy + status | 353 |
| room + status | 285 |
| doors + end + room + ticket_url + info_url + price + age_policy + status | 279 |
| doors + end + price + age_policy + status | 262 |
| name + doors + end + room + ticket_url + price + age_policy + status | 238 |
| doors + end + age_policy + status | 207 |
| name + performers + doors + end + room + ticket_url + price + age_policy + status | 189 |
| doors + end + room + age_policy + status | 182 |
| doors + room + age_policy + status | 134 |

## Map fit

| fit_class | events |
|---|---|
| fit | 1960 |
| likely_fit | 1222 |
| borderline | 1431 |
| unlikely_fit | 2986 |
| out | 918 |

Out / unlikely_fit by category:

| fit_category | events |
|---|---|
| other | 1742 |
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
| displayable | 2809 |
| fit | 1282 |
| missing fields | 376 |
| missing fields + fit | 4050 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 7947 | 2806 | 1264 | 372 | 3505 |
| parent_series | 447 | 0 | 0 | 0 | 447 |
| parent_festival | 73 | 3 | 18 | 4 | 48 |
| listing_only | 50 | 0 | 0 | 0 | 50 |

Fit class by event kind:

| event_kind | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| listing_only | 28 | 0 | 0 | 9 | 13 |
| parent_festival | 21 | 1 | 6 | 26 | 19 |
| parent_series | 0 | 0 | 0 | 0 | 447 |
| performance | 1382 | 1959 | 1216 | 883 | 2507 |

### By source mix

| multi | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| single-source | 6255 | 1368 | 900 | 268 | 3719 |
| multi-source | 2262 | 1441 | 382 | 108 | 331 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 239 | 1101 | 450 | 180 | 292 |
| single-source | 1192 | 859 | 772 | 738 | 2694 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| eventbrite_api | 2232 | 67 | 96 | 10 | 2059 |
| venue_site | 1843 | 1282 | 160 | 97 | 304 |
| donyc | 1402 | 588 | 596 | 50 | 168 |
| allevents | 837 | 286 | 63 | 82 | 406 |
| songkick | 686 | 359 | 14 | 49 | 264 |
| dice | 451 | 157 | 147 | 20 | 127 |
| eventbrite | 237 | 7 | 80 | 3 | 147 |
| ohmyrockness | 143 | 47 | 62 | 15 | 19 |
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
| allevents | 117 | 257 | 111 | 57 | 295 |
| amny_events | 2 | 0 | 0 | 1 | 9 |
| brooklynpaper_events | 0 | 0 | 0 | 0 | 7 |
| classicalvoice | 0 | 5 | 0 | 0 | 0 |
| clubfreetime | 44 | 11 | 10 | 0 | 6 |
| dice | 72 | 119 | 59 | 43 | 158 |
| donyc | 458 | 451 | 188 | 12 | 293 |
| eventbrite | 22 | 6 | 4 | 29 | 176 |
| eventbrite_api | 163 | 69 | 8 | 657 | 1335 |
| humanitix_events | 0 | 0 | 0 | 0 | 1 |
| nyc_permitted_events | 0 | 4 | 0 | 0 | 0 |
| nycnoise | 1 | 11 | 23 | 2 | 7 |
| ohmyrockness | 62 | 24 | 38 | 17 | 2 |
| resident_advisor | 4 | 2 | 0 | 69 | 20 |
| songkick | 255 | 309 | 107 | 4 | 11 |
| venue_site | 231 | 692 | 674 | 27 | 219 |

### By borough (dedupe stage; known to be unreliable outside NYC)

| borough | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| Manhattan | 5352 | 2407 | 712 | 221 | 2012 |
| Brooklyn | 2021 | 368 | 488 | 114 | 1051 |
| Queens | 506 | 33 | 73 | 27 | 373 |
| unknown | 457 | 0 | 2 | 6 | 449 |
| Bronx | 106 | 1 | 2 | 7 | 96 |
| Staten Island | 75 | 0 | 5 | 1 | 69 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W02 | 1306 | 422 | 229 | 76 | 579 |
| W01 | 1167 | 388 | 195 | 43 | 541 |
| W03 | 1160 | 431 | 167 | 56 | 506 |
| W04 | 1054 | 388 | 161 | 53 | 452 |
| W06 | 737 | 256 | 114 | 35 | 332 |
| W05 | 711 | 269 | 120 | 31 | 291 |
| W07 | 661 | 238 | 108 | 36 | 279 |
| W08 | 646 | 233 | 95 | 23 | 295 |
| W53 | 628 | 184 | 93 | 23 | 328 |
| no date | 447 | 0 | 0 | 0 | 447 |
