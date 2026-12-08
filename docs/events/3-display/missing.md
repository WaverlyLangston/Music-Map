# Event display — missing data and map fit

Generated from `data/eventdisplay/event_display.parquet` (7,133 events). Shown = displayed at or above the field threshold; hidden = a value is stored but below threshold; missing = no candidate value from any source.

## Field coverage

| field | shown | hidden (stored) | missing | shown % |
|---|---|---|---|---|
| name | 4697 | 2101 | 335 | 65.8% |
| performers | 3791 | 482 | 2860 | 53.1% |
| date | 6726 | 75 | 332 | 94.3% |
| start | 6367 | 262 | 504 | 89.3% |
| doors | 763 | 2 | 6368 | 10.7% |
| end | 1762 | 2264 | 3107 | 24.7% |
| venue_name | 6139 | 604 | 390 | 86.1% |
| room | 0 | 0 | 7133 | 0.0% |
| ticket_url | 3484 | 1837 | 1812 | 48.8% |
| info_url | 5410 | 840 | 883 | 75.8% |
| price | 3845 | 67 | 3221 | 53.9% |
| age_policy | 979 | 848 | 5306 | 13.7% |
| status | 142 | 20 | 6971 | 2.0% |

## Events by combination of missing display-rule fields (date, venue, name, performers)

| req_missing | events |
|---|---|
| none | 2788 |
| performers | 1643 |
| name + performers | 843 |
| name | 816 |
| name + performers + venue_name | 389 |
| name + performers + date + venue_name | 358 |
| venue_name | 121 |
| performers + venue_name | 103 |
| date | 40 |
| name + venue_name | 23 |
| name + performers + date | 4 |
| name + date | 3 |
| performers + date | 2 |

## Most common combinations of all missing fields

| all_missing | events |
|---|---|
| performers + doors + room + age_policy + status | 569 |
| name + doors + end + room + ticket_url + price + age_policy + status | 455 |
| name + performers + doors + end + room + ticket_url + price + age_policy + status | 437 |
| doors + end + room + price + age_policy + status | 410 |
| name + performers + date + start + doors + end + venue_name + room + ticket_url + info_url + price + age_policy + status | 334 |
| name + performers + doors + end + room + ticket_url + age_policy + status | 310 |
| doors + end + room + ticket_url + price + age_policy + status | 299 |
| doors + end + room + ticket_url + info_url + age_policy + status | 261 |
| name + performers + doors + end + venue_name + room + ticket_url + age_policy + status | 241 |
| doors + end + room + ticket_url + info_url + price + age_policy + status | 220 |
| room + age_policy + status | 220 |
| doors + end + room + ticket_url + age_policy + status | 207 |
| doors + room + age_policy + status | 179 |
| doors + end + room + age_policy + status | 179 |
| performers + room + age_policy + status | 166 |

## Map fit

| fit_class | events |
|---|---|
| fit | 1418 |
| likely_fit | 787 |
| borderline | 1449 |
| unlikely_fit | 2415 |
| out | 1064 |

Out / unlikely_fit by category:

| fit_category | events |
|---|---|
| other | 1799 |
| DJ non-vinyl | 507 |
| comedy | 256 |
| outside NYC | 225 |
| class/workshop | 184 |
| theatre | 110 |
| grey area | 77 |
| market | 69 |
| social/networking | 66 |
| talk/screening | 64 |
| musical | 41 |
| exhibition/tour | 29 |
| fitness | 28 |
| karaoke | 15 |
| trivia | 8 |
| dueling pianos | 1 |

## Displayable and why not

| why | events |
|---|---|
| displayable | 1399 |
| fit | 1389 |
| missing fields | 806 |
| missing fields + fit | 3539 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 6577 | 1397 | 1367 | 787 | 3026 |
| parent_series | 332 | 0 | 0 | 0 | 332 |
| listing_only | 143 | 0 | 3 | 6 | 134 |
| parent_festival | 81 | 2 | 19 | 13 | 47 |

Fit class by event kind:

| event_kind | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| listing_only | 46 | 0 | 6 | 45 | 46 |
| parent_festival | 9 | 13 | 2 | 24 | 33 |
| parent_series | 0 | 0 | 0 | 0 | 332 |
| performance | 1394 | 1405 | 779 | 995 | 2004 |

### By source mix

| multi | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| single-source | 5289 | 629 | 964 | 552 | 3144 |
| multi-source | 1844 | 770 | 425 | 254 | 395 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 315 | 821 | 203 | 244 | 261 |
| single-source | 1134 | 597 | 584 | 820 | 2154 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| donyc | 1680 | 523 | 667 | 156 | 334 |
| allevents | 1372 | 149 | 135 | 150 | 938 |
| eventbrite_api | 706 | 1 | 11 | 3 | 691 |
| dice | 646 | 143 | 213 | 47 | 243 |
| nycjazzrecord | 637 | 475 | 7 | 148 | 7 |
| songkick | 500 | 0 | 0 | 104 | 396 |
| eventbrite | 433 | 4 | 126 | 13 | 290 |
| resident_advisor | 258 | 1 | 150 | 1 | 106 |
| clubfreetime | 206 | 1 | 0 | 111 | 94 |
| ohmyrockness | 143 | 41 | 64 | 9 | 29 |
| nycnoise | 134 | 56 | 16 | 44 | 18 |
| salsavida | 16 | 0 | 0 | 1 | 15 |
| brooklynpaper_events | 15 | 0 | 0 | 3 | 12 |
| nyc_permitted_events | 13 | 0 | 0 | 10 | 3 |
| amny_events | 12 | 0 | 0 | 0 | 12 |
| jambase | 8 | 5 | 0 | 2 | 1 |
| partiful | 6 | 0 | 0 | 0 | 6 |
| humanitix_events | 6 | 0 | 0 | 1 | 5 |
| nycgovparks_events | 5 | 0 | 0 | 0 | 5 |
| classicalvoice | 3 | 0 | 0 | 3 | 0 |
| humanitix | 2 | 0 | 0 | 0 | 2 |

Fit class by first source:

| first_source | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| allevents | 230 | 182 | 117 | 155 | 688 |
| amny_events | 2 | 0 | 0 | 1 | 9 |
| brooklynpaper_events | 0 | 1 | 2 | 1 | 11 |
| classicalvoice | 0 | 2 | 1 | 0 | 0 |
| clubfreetime | 69 | 79 | 33 | 0 | 25 |
| dice | 106 | 136 | 54 | 155 | 195 |
| donyc | 487 | 558 | 121 | 136 | 378 |
| eventbrite | 29 | 11 | 6 | 49 | 338 |
| eventbrite_api | 11 | 1 | 3 | 322 | 369 |
| humanitix | 0 | 0 | 0 | 0 | 2 |
| humanitix_events | 0 | 1 | 0 | 0 | 5 |
| jambase | 1 | 4 | 3 | 0 | 0 |
| nyc_permitted_events | 0 | 8 | 2 | 0 | 3 |
| nycgovparks_events | 2 | 0 | 0 | 0 | 3 |
| nycjazzrecord | 14 | 348 | 275 | 0 | 0 |
| nycnoise | 14 | 25 | 75 | 16 | 4 |
| ohmyrockness | 81 | 7 | 43 | 8 | 4 |
| partiful | 2 | 0 | 0 | 1 | 3 |
| resident_advisor | 8 | 0 | 2 | 215 | 33 |
| salsavida | 12 | 0 | 1 | 0 | 3 |
| songkick | 381 | 55 | 49 | 5 | 10 |

### By borough (dedupe stage; known to be unreliable outside NYC)

| borough | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| Manhattan | 4360 | 1060 | 771 | 610 | 1919 |
| Brooklyn | 1800 | 292 | 522 | 137 | 849 |
| unknown | 437 | 1 | 5 | 3 | 428 |
| Queens | 421 | 42 | 86 | 41 | 252 |
| Bronx | 64 | 2 | 3 | 13 | 46 |
| Staten Island | 51 | 2 | 2 | 2 | 45 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W50 | 2019 | 411 | 418 | 258 | 932 |
| W49 | 1940 | 386 | 422 | 199 | 933 |
| W51 | 1572 | 342 | 334 | 200 | 696 |
| W52 | 734 | 163 | 126 | 101 | 344 |
| W53 | 536 | 97 | 89 | 48 | 302 |
| no date | 332 | 0 | 0 | 0 | 332 |
