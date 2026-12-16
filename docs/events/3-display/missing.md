# Event display — missing data and map fit

Generated from `data/eventdisplay/event_display.parquet` (7,707 events). Shown = displayed at or above the field threshold; hidden = a value is stored but below threshold; missing = no candidate value from any source.

## Field coverage

| field | shown | hidden (stored) | missing | shown % |
|---|---|---|---|---|
| name | 6297 | 998 | 412 | 81.7% |
| performers | 3864 | 413 | 3430 | 50.1% |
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
| none | 3325 |
| performers | 2686 |
| name | 435 |
| name + performers + date + venue_name | 415 |
| name + performers | 369 |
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
| doors + end + room + price + age_policy + status | 457 |
| name + performers + date + start + doors + end + venue_name + room + ticket_url + info_url + price + age_policy + status | 410 |
| doors + end + room + ticket_url + price + age_policy + status | 341 |
| performers + doors + end + room + ticket_url + info_url + status | 341 |
| name + doors + end + room + ticket_url + price + age_policy + status | 285 |
| end + status | 272 |
| name + performers + doors + end + room + ticket_url + price + age_policy + status | 199 |
| doors + end + info_url + price + age_policy + status | 195 |
| room + status | 174 |
| doors + end + room + age_policy + status | 151 |
| doors + room + age_policy + status | 141 |
| doors + end + room + ticket_url + info_url + price + age_policy + status | 134 |
| performers + doors + end + room + ticket_url + price + age_policy + status | 127 |
| room + age_policy + status | 118 |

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
| displayable | 2136 |
| fit | 1189 |
| missing fields | 453 |
| missing fields + fit | 3929 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 7175 | 2134 | 1171 | 450 | 3420 |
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
| single-source | 5646 | 929 | 830 | 303 | 3584 |
| multi-source | 2061 | 1207 | 359 | 150 | 345 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 254 | 992 | 365 | 169 | 281 |
| single-source | 1161 | 819 | 413 | 595 | 2658 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| eventbrite_api | 2231 | 32 | 93 | 34 | 2072 |
| donyc | 1399 | 485 | 632 | 93 | 189 |
| venue_site | 1063 | 834 | 36 | 65 | 128 |
| allevents | 837 | 255 | 69 | 82 | 431 |
| songkick | 694 | 332 | 0 | 71 | 291 |
| dice | 451 | 130 | 153 | 39 | 129 |
| eventbrite | 237 | 6 | 79 | 2 | 150 |
| ohmyrockness | 146 | 46 | 63 | 17 | 20 |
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
| Manhattan | 4782 | 1825 | 721 | 303 | 1933 |
| Brooklyn | 1848 | 283 | 391 | 128 | 1046 |
| Queens | 478 | 28 | 68 | 8 | 374 |
| unknown | 420 | 0 | 2 | 6 | 412 |
| Bronx | 104 | 0 | 2 | 7 | 95 |
| Staten Island | 75 | 0 | 5 | 1 | 69 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W02 | 1194 | 315 | 218 | 95 | 566 |
| W01 | 1056 | 296 | 182 | 51 | 527 |
| W03 | 1053 | 327 | 152 | 80 | 494 |
| W04 | 959 | 311 | 142 | 60 | 446 |
| W06 | 659 | 195 | 107 | 46 | 311 |
| W05 | 640 | 204 | 122 | 38 | 276 |
| W53 | 585 | 141 | 90 | 25 | 329 |
| W07 | 579 | 176 | 101 | 21 | 281 |
| W08 | 572 | 171 | 75 | 37 | 289 |
| no date | 410 | 0 | 0 | 0 | 410 |
