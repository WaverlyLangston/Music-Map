# Event display — missing data and map fit

Generated from `data/eventdisplay/event_display.parquet` (7,707 events). Shown = displayed at or above the field threshold; hidden = a value is stored but below threshold; missing = no candidate value from any source.

## Field coverage

| field | shown | hidden (stored) | missing | shown % |
|---|---|---|---|---|
| name | 6297 | 998 | 412 | 81.7% |
| performers | 3902 | 375 | 3430 | 50.6% |
| date | 7218 | 79 | 410 | 93.7% |
| start | 7040 | 152 | 515 | 91.3% |
| doors | 1315 | 8 | 6384 | 17.1% |
| end | 959 | 3684 | 3064 | 12.4% |
| venue_name | 6889 | 401 | 417 | 89.4% |
| room | 1132 | 0 | 6575 | 14.7% |
| ticket_url | 3375 | 3228 | 1104 | 43.8% |
| info_url | 4100 | 3195 | 412 | 53.2% |
| price | 4396 | 26 | 3285 | 57.0% |
| age_policy | 1616 | 445 | 5646 | 21.0% |
| status | 65 | 0 | 7642 | 0.8% |

## Events by combination of missing display-rule fields (date, venue, name, performers)

| req_missing | events |
|---|---|
| none | 3372 |
| performers | 2647 |
| name | 428 |
| name + performers + date + venue_name | 415 |
| name + performers | 368 |
| name + performers + venue_name | 178 |
| performers + venue_name | 163 |
| venue_name | 51 |
| date | 42 |
| performers + date | 30 |
| name + venue_name | 11 |
| name + performers + date | 2 |

## Most common combinations of all missing fields

| all_missing | events |
|---|---|
| performers + doors + end + room + ticket_url + info_url + age_policy + status | 1445 |
| doors + end + room + price + age_policy + status | 464 |
| name + performers + date + start + doors + end + venue_name + room + ticket_url + info_url + price + age_policy + status | 410 |
| doors + end + room + ticket_url + price + age_policy + status | 344 |
| performers + doors + end + room + ticket_url + info_url + status | 341 |
| name + doors + end + room + ticket_url + price + age_policy + status | 285 |
| end + status | 275 |
| name + performers + doors + end + room + ticket_url + price + age_policy + status | 199 |
| doors + end + info_url + price + age_policy + status | 195 |
| room + status | 179 |
| doors + end + room + age_policy + status | 154 |
| doors + room + age_policy + status | 143 |
| doors + end + room + ticket_url + info_url + price + age_policy + status | 134 |
| performers + doors + end + room + ticket_url + price + age_policy + status | 124 |
| room + age_policy + status | 122 |

## Map fit

| fit_class | events |
|---|---|
| fit | 1811 |
| likely_fit | 778 |
| borderline | 1415 |
| unlikely_fit | 2939 |
| out | 764 |

Out / unlikely_fit by category:

| fit_category | events |
|---|---|
| other | 1911 |
| DJ non-vinyl | 379 |
| comedy | 369 |
| class/workshop | 336 |
| talk/screening | 187 |
| social/networking | 150 |
| exhibition/tour | 107 |
| fitness | 79 |
| theatre | 77 |
| grey area | 59 |
| market | 32 |
| musical | 9 |
| trivia | 8 |

## Displayable and why not

| why | events |
|---|---|
| displayable | 2178 |
| fit | 1194 |
| missing fields | 410 |
| missing fields + fit | 3925 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 7175 | 2176 | 1176 | 407 | 3416 |
| parent_series | 410 | 0 | 0 | 0 | 410 |
| parent_festival | 73 | 2 | 18 | 3 | 50 |
| listing_only | 49 | 0 | 0 | 0 | 49 |

Fit class by event kind:

| event_kind | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| listing_only | 27 | 0 | 0 | 17 | 5 |
| parent_festival | 23 | 1 | 4 | 17 | 28 |
| parent_series | 0 | 0 | 0 | 0 | 410 |
| performance | 1365 | 1810 | 774 | 730 | 2496 |

### By source mix

| multi | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| single-source | 5646 | 931 | 830 | 301 | 3584 |
| multi-source | 2061 | 1247 | 364 | 109 | 341 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 254 | 992 | 365 | 169 | 281 |
| single-source | 1161 | 819 | 413 | 595 | 2658 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| eventbrite_api | 2231 | 32 | 93 | 34 | 2072 |
| donyc | 1399 | 512 | 633 | 66 | 188 |
| venue_site | 1063 | 836 | 36 | 63 | 128 |
| allevents | 837 | 261 | 68 | 76 | 432 |
| songkick | 694 | 333 | 0 | 70 | 291 |
| dice | 451 | 135 | 157 | 33 | 126 |
| eventbrite | 237 | 6 | 80 | 2 | 149 |
| ohmyrockness | 146 | 47 | 63 | 16 | 20 |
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
| allevents | 147 | 242 | 95 | 56 | 297 |
| amny_events | 2 | 0 | 0 | 1 | 9 |
| brooklynpaper_events | 0 | 0 | 0 | 0 | 7 |
| classicalvoice | 0 | 5 | 0 | 0 | 0 |
| clubfreetime | 44 | 11 | 10 | 0 | 6 |
| dice | 81 | 118 | 51 | 43 | 158 |
| donyc | 520 | 423 | 155 | 11 | 290 |
| eventbrite | 19 | 4 | 4 | 21 | 189 |
| eventbrite_api | 132 | 57 | 9 | 535 | 1498 |
| humanitix_events | 0 | 0 | 0 | 0 | 1 |
| nyc_permitted_events | 0 | 4 | 0 | 0 | 0 |
| nycnoise | 1 | 11 | 23 | 2 | 7 |
| ohmyrockness | 64 | 26 | 37 | 17 | 2 |
| resident_advisor | 4 | 1 | 1 | 69 | 20 |
| songkick | 276 | 315 | 88 | 4 | 11 |
| venue_site | 125 | 594 | 305 | 5 | 34 |

### By borough (dedupe stage; known to be unreliable outside NYC)

| borough | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| Manhattan | 4782 | 1854 | 721 | 274 | 1933 |
| Brooklyn | 1848 | 296 | 396 | 114 | 1042 |
| Queens | 478 | 28 | 68 | 8 | 374 |
| unknown | 420 | 0 | 2 | 6 | 412 |
| Bronx | 104 | 0 | 2 | 7 | 95 |
| Staten Island | 75 | 0 | 5 | 1 | 69 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W02 | 1194 | 325 | 217 | 85 | 567 |
| W01 | 1056 | 300 | 182 | 47 | 527 |
| W03 | 1053 | 333 | 152 | 74 | 494 |
| W04 | 959 | 317 | 144 | 53 | 445 |
| W06 | 659 | 199 | 107 | 42 | 311 |
| W05 | 640 | 207 | 122 | 35 | 276 |
| W53 | 585 | 143 | 92 | 23 | 327 |
| W07 | 579 | 178 | 101 | 19 | 281 |
| W08 | 572 | 176 | 77 | 32 | 287 |
| no date | 410 | 0 | 0 | 0 | 410 |
