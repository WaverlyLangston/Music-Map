# Event display — missing data and map fit

Generated from `data/eventdisplay/event_display.parquet` (7,714 events). Shown = displayed at or above the field threshold; hidden = a value is stored but below threshold; missing = no candidate value from any source.

## Field coverage

| field | shown | hidden (stored) | missing | shown % |
|---|---|---|---|---|
| name | 6324 | 979 | 411 | 82.0% |
| performers | 3922 | 373 | 3419 | 50.8% |
| date | 7224 | 81 | 409 | 93.6% |
| start | 7047 | 152 | 515 | 91.4% |
| doors | 1410 | 8 | 6296 | 18.3% |
| end | 965 | 3730 | 3019 | 12.5% |
| venue_name | 6902 | 396 | 416 | 89.5% |
| room | 1132 | 0 | 6582 | 14.7% |
| ticket_url | 5610 | 999 | 1105 | 72.7% |
| info_url | 6918 | 385 | 411 | 89.7% |
| price | 4518 | 27 | 3169 | 58.6% |
| age_policy | 1732 | 771 | 5211 | 22.5% |
| status | 66 | 0 | 7648 | 0.9% |

## Events by combination of missing display-rule fields (date, venue, name, performers)

| req_missing | events |
|---|---|
| none | 3423 |
| performers | 2632 |
| name + performers + date + venue_name | 414 |
| name | 403 |
| name + performers | 368 |
| name + performers + venue_name | 178 |
| performers + venue_name | 163 |
| venue_name | 47 |
| date | 44 |
| performers + date | 30 |
| name + venue_name | 10 |
| name + performers + date | 2 |

## Most common combinations of all missing fields

| all_missing | events |
|---|---|
| performers + doors + end + room + age_policy + status | 1548 |
| doors + end + room + price + age_policy + status | 527 |
| name + performers + date + start + doors + end + venue_name + room + ticket_url + info_url + price + age_policy + status | 409 |
| end + status | 376 |
| doors + end + room + ticket_url + price + age_policy + status | 359 |
| performers + doors + end + room + status | 352 |
| doors + end + room + age_policy + status | 290 |
| name + doors + end + room + ticket_url + price + age_policy + status | 267 |
| room + status | 252 |
| doors + end + price + age_policy + status | 241 |
| name + performers + doors + end + room + ticket_url + price + age_policy + status | 199 |
| doors + end + age_policy + status | 190 |
| performers + doors + end + room + ticket_url + price + age_policy + status | 126 |
| room + age_policy + status | 116 |
| doors + end + room + ticket_url + info_url + price + age_policy + status | 116 |

## Map fit

| fit_class | events |
|---|---|
| fit | 1843 |
| likely_fit | 779 |
| borderline | 1435 |
| unlikely_fit | 2762 |
| out | 895 |

Out / unlikely_fit by category:

| fit_category | events |
|---|---|
| other | 1547 |
| class/workshop | 519 |
| comedy | 461 |
| DJ non-vinyl | 351 |
| talk/screening | 231 |
| social/networking | 194 |
| fitness | 76 |
| theatre | 65 |
| market | 65 |
| exhibition/tour | 63 |
| grey area | 59 |
| musical | 18 |
| trivia | 8 |

## Displayable and why not

| why | events |
|---|---|
| displayable | 2265 |
| fit | 1193 |
| missing fields | 359 |
| missing fields + fit | 3897 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 7183 | 2263 | 1175 | 355 | 3390 |
| parent_series | 409 | 0 | 0 | 0 | 409 |
| parent_festival | 73 | 2 | 18 | 4 | 49 |
| listing_only | 49 | 0 | 0 | 0 | 49 |

Fit class by event kind:

| event_kind | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| listing_only | 27 | 0 | 0 | 9 | 13 |
| parent_festival | 22 | 1 | 5 | 26 | 19 |
| parent_series | 0 | 0 | 0 | 0 | 409 |
| performance | 1386 | 1842 | 774 | 860 | 2321 |

### By source mix

| multi | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| single-source | 5655 | 1005 | 827 | 249 | 3574 |
| multi-source | 2059 | 1260 | 366 | 110 | 323 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 238 | 1008 | 366 | 178 | 269 |
| single-source | 1197 | 835 | 413 | 717 | 2493 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| eventbrite_api | 2232 | 47 | 91 | 23 | 2071 |
| donyc | 1403 | 531 | 634 | 50 | 188 |
| venue_site | 1072 | 872 | 22 | 52 | 126 |
| allevents | 837 | 270 | 68 | 83 | 416 |
| songkick | 692 | 337 | 14 | 56 | 285 |
| dice | 451 | 140 | 158 | 27 | 126 |
| eventbrite | 237 | 7 | 80 | 3 | 147 |
| ohmyrockness | 142 | 45 | 62 | 15 | 20 |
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
| allevents | 129 | 254 | 99 | 57 | 298 |
| amny_events | 2 | 0 | 0 | 1 | 9 |
| brooklynpaper_events | 0 | 0 | 0 | 0 | 7 |
| classicalvoice | 0 | 5 | 0 | 0 | 0 |
| clubfreetime | 44 | 11 | 10 | 0 | 6 |
| dice | 81 | 118 | 51 | 43 | 158 |
| donyc | 519 | 428 | 155 | 11 | 290 |
| eventbrite | 22 | 6 | 4 | 29 | 176 |
| eventbrite_api | 170 | 69 | 1 | 657 | 1335 |
| humanitix_events | 0 | 0 | 0 | 0 | 1 |
| nyc_permitted_events | 0 | 4 | 0 | 0 | 0 |
| nycnoise | 1 | 11 | 23 | 2 | 7 |
| ohmyrockness | 63 | 23 | 37 | 17 | 2 |
| resident_advisor | 4 | 1 | 1 | 69 | 20 |
| songkick | 276 | 314 | 87 | 4 | 11 |
| venue_site | 124 | 599 | 311 | 5 | 33 |

### By borough (dedupe stage; known to be unreliable outside NYC)

| borough | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| Manhattan | 4784 | 1905 | 712 | 236 | 1931 |
| Brooklyn | 1854 | 330 | 400 | 101 | 1023 |
| Queens | 478 | 29 | 72 | 9 | 368 |
| unknown | 419 | 0 | 2 | 6 | 411 |
| Bronx | 104 | 1 | 2 | 6 | 95 |
| Staten Island | 75 | 0 | 5 | 1 | 69 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W02 | 1196 | 338 | 213 | 86 | 559 |
| W01 | 1058 | 307 | 181 | 42 | 528 |
| W03 | 1055 | 343 | 151 | 65 | 496 |
| W04 | 959 | 323 | 145 | 49 | 442 |
| W06 | 659 | 211 | 107 | 32 | 309 |
| W05 | 640 | 219 | 121 | 26 | 274 |
| W53 | 585 | 153 | 86 | 25 | 321 |
| W07 | 581 | 185 | 104 | 17 | 275 |
| W08 | 572 | 186 | 85 | 17 | 284 |
| no date | 409 | 0 | 0 | 0 | 409 |
