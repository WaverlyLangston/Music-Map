# Event display — missing data and map fit

Generated from `data/eventdisplay/event_display.parquet` (8,521 events). Shown = displayed at or above the field threshold; hidden = a value is stored but below threshold; missing = no candidate value from any source.

## Field coverage

| field | shown | hidden (stored) | missing | shown % |
|---|---|---|---|---|
| name | 7161 | 911 | 449 | 84.0% |
| performers | 4459 | 358 | 3704 | 52.3% |
| date | 8019 | 55 | 447 | 94.1% |
| start | 7829 | 130 | 562 | 91.9% |
| doors | 1875 | 7 | 6639 | 22.0% |
| end | 2747 | 2008 | 3766 | 32.2% |
| venue_name | 7691 | 376 | 454 | 90.3% |
| room | 1343 | 0 | 7178 | 15.8% |
| ticket_url | 6109 | 1048 | 1364 | 71.7% |
| info_url | 7454 | 618 | 449 | 87.5% |
| price | 5019 | 8 | 3494 | 58.9% |
| age_policy | 2353 | 317 | 5851 | 27.6% |
| status | 95 | 1 | 8425 | 1.1% |

## Events by combination of missing display-rule fields (date, venue, name, performers)

| req_missing | events |
|---|---|
| none | 4064 |
| performers | 2867 |
| name + performers + date + venue_name | 452 |
| name + performers | 366 |
| name | 344 |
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
| end + status | 415 |
| performers + doors + end + room + age_policy + status | 369 |
| doors + end + room + ticket_url + price + age_policy + status | 351 |
| room + status | 285 |
| doors + end + room + ticket_url + info_url + price + age_policy + status | 278 |
| doors + end + price + age_policy + status | 262 |
| name + doors + end + room + ticket_url + price + age_policy + status | 234 |
| doors + end + age_policy + status | 215 |
| name + performers + doors + end + room + ticket_url + price + age_policy + status | 189 |
| doors + end + room + age_policy + status | 184 |
| doors + room + age_policy + status | 134 |

## Map fit

| fit_class | events |
|---|---|
| fit | 1965 |
| likely_fit | 1375 |
| borderline | 1373 |
| unlikely_fit | 2891 |
| out | 917 |

Out / unlikely_fit by category:

| fit_category | events |
|---|---|
| other | 1649 |
| class/workshop | 522 |
| comedy | 459 |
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
| displayable | 2962 |
| fit | 1135 |
| missing fields | 378 |
| missing fields + fit | 4046 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 7950 | 2957 | 1118 | 374 | 3501 |
| parent_series | 447 | 0 | 0 | 0 | 447 |
| parent_festival | 74 | 5 | 17 | 4 | 48 |
| listing_only | 50 | 0 | 0 | 0 | 50 |

Fit class by event kind:

| event_kind | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| listing_only | 28 | 0 | 0 | 9 | 13 |
| parent_festival | 20 | 2 | 7 | 26 | 19 |
| parent_series | 0 | 0 | 0 | 0 | 447 |
| performance | 1325 | 1963 | 1368 | 882 | 2412 |

### By source mix

| multi | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| single-source | 6248 | 1469 | 794 | 269 | 3716 |
| multi-source | 2273 | 1493 | 341 | 109 | 330 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 198 | 1105 | 501 | 179 | 290 |
| single-source | 1175 | 860 | 874 | 738 | 2601 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| eventbrite_api | 2231 | 65 | 96 | 11 | 2059 |
| venue_site | 1849 | 1382 | 60 | 98 | 309 |
| donyc | 1403 | 618 | 568 | 49 | 168 |
| allevents | 837 | 290 | 59 | 83 | 405 |
| songkick | 686 | 362 | 14 | 50 | 260 |
| dice | 451 | 173 | 131 | 21 | 126 |
| eventbrite | 237 | 7 | 80 | 3 | 147 |
| ohmyrockness | 141 | 49 | 60 | 13 | 19 |
| resident_advisor | 95 | 1 | 63 | 1 | 30 |
| clubfreetime | 71 | 0 | 0 | 21 | 50 |
| nycnoise | 44 | 15 | 4 | 19 | 6 |
| amny_events | 12 | 0 | 0 | 0 | 12 |
| brooklynpaper_events | 7 | 0 | 0 | 0 | 7 |
| classicalvoice | 5 | 0 | 0 | 5 | 0 |
| nyc_permitted_events | 4 | 0 | 0 | 4 | 0 |
| humanitix_events | 1 | 0 | 0 | 0 | 1 |

Fit class by first source:

| first_source | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| allevents | 111 | 255 | 119 | 56 | 296 |
| amny_events | 2 | 0 | 0 | 1 | 9 |
| brooklynpaper_events | 0 | 0 | 0 | 0 | 7 |
| classicalvoice | 0 | 5 | 0 | 0 | 0 |
| clubfreetime | 44 | 11 | 10 | 0 | 6 |
| dice | 57 | 119 | 77 | 43 | 155 |
| donyc | 432 | 455 | 213 | 12 | 291 |
| eventbrite | 22 | 6 | 4 | 29 | 176 |
| eventbrite_api | 163 | 68 | 8 | 657 | 1335 |
| humanitix_events | 0 | 0 | 0 | 0 | 1 |
| nyc_permitted_events | 0 | 4 | 0 | 0 | 0 |
| nycnoise | 4 | 11 | 23 | 2 | 4 |
| ohmyrockness | 60 | 25 | 37 | 17 | 2 |
| resident_advisor | 4 | 1 | 1 | 69 | 20 |
| songkick | 249 | 311 | 111 | 4 | 11 |
| venue_site | 225 | 694 | 772 | 27 | 131 |

### By borough (dedupe stage; known to be unreliable outside NYC)

| borough | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| Manhattan | 5353 | 2439 | 682 | 223 | 2009 |
| Brooklyn | 2024 | 484 | 376 | 114 | 1050 |
| Queens | 506 | 38 | 68 | 27 | 373 |
| unknown | 457 | 0 | 2 | 6 | 449 |
| Bronx | 106 | 1 | 2 | 7 | 96 |
| Staten Island | 75 | 0 | 5 | 1 | 69 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W02 | 1306 | 445 | 206 | 78 | 577 |
| W01 | 1168 | 409 | 175 | 43 | 541 |
| W03 | 1160 | 457 | 142 | 55 | 506 |
| W04 | 1054 | 409 | 144 | 53 | 448 |
| W06 | 737 | 272 | 98 | 35 | 332 |
| W05 | 711 | 281 | 108 | 30 | 292 |
| W07 | 662 | 249 | 97 | 37 | 279 |
| W08 | 647 | 242 | 86 | 24 | 295 |
| W53 | 629 | 198 | 79 | 23 | 329 |
| no date | 447 | 0 | 0 | 0 | 447 |
