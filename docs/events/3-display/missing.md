# Event display — missing data and map fit

Generated from `data/eventdisplay/event_display.parquet` (6,418 events). Shown = displayed at or above the field threshold; hidden = a value is stored but below threshold; missing = no candidate value from any source.

## Field coverage

| field | shown | hidden (stored) | missing | shown % |
|---|---|---|---|---|
| name | 5063 | 1030 | 325 | 78.9% |
| performers | 3715 | 397 | 2306 | 57.9% |
| date | 6039 | 56 | 323 | 94.1% |
| start | 5821 | 153 | 444 | 90.7% |
| doors | 1250 | 8 | 5160 | 19.5% |
| end | 947 | 2563 | 2908 | 14.8% |
| venue_name | 5761 | 327 | 330 | 89.8% |
| room | 1126 | 0 | 5292 | 17.5% |
| ticket_url | 3356 | 2068 | 994 | 52.3% |
| info_url | 4098 | 1995 | 325 | 63.9% |
| price | 3255 | 26 | 3137 | 50.7% |
| age_policy | 1293 | 484 | 4641 | 20.1% |
| status | 60 | 0 | 6358 | 0.9% |

## Events by combination of missing display-rule fields (date, venue, name, performers)

| req_missing | events |
|---|---|
| none | 3184 |
| performers | 1689 |
| name | 434 |
| name + performers | 403 |
| name + performers + date + venue_name | 328 |
| name + performers + venue_name | 177 |
| performers + venue_name | 97 |
| venue_name | 44 |
| date | 42 |
| name + venue_name | 11 |
| performers + date | 7 |
| name + performers + date | 2 |

## Most common combinations of all missing fields

| all_missing | events |
|---|---|
| performers + doors + end + room + ticket_url + info_url + age_policy + status | 743 |
| doors + end + room + price + age_policy + status | 454 |
| doors + end + room + ticket_url + price + age_policy + status | 341 |
| name + performers + date + start + doors + end + venue_name + room + ticket_url + info_url + price + age_policy + status | 323 |
| name + doors + end + room + ticket_url + price + age_policy + status | 283 |
| end + status | 272 |
| name + performers + doors + end + room + ticket_url + price + age_policy + status | 224 |
| doors + end + info_url + price + age_policy + status | 196 |
| room + status | 169 |
| doors + end + room + age_policy + status | 162 |
| doors + room + age_policy + status | 137 |
| name + performers + doors + end + room + ticket_url + age_policy + status | 131 |
| performers + doors + end + room + ticket_url + price + age_policy + status | 127 |
| performers + doors + room + age_policy + status | 124 |
| room + age_policy + status | 119 |

## Map fit

| fit_class | events |
|---|---|
| fit | 1674 |
| likely_fit | 749 |
| borderline | 1315 |
| unlikely_fit | 2101 |
| out | 579 |

Out / unlikely_fit by category:

| fit_category | events |
|---|---|
| other | 1505 |
| DJ non-vinyl | 363 |
| comedy | 245 |
| class/workshop | 202 |
| social/networking | 87 |
| talk/screening | 87 |
| grey area | 59 |
| theatre | 57 |
| fitness | 25 |
| market | 19 |
| exhibition/tour | 16 |
| trivia | 8 |
| musical | 7 |

## Displayable and why not

| why | events |
|---|---|
| displayable | 2007 |
| fit | 1177 |
| missing fields | 416 |
| missing fields + fit | 2818 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 6010 | 2005 | 1159 | 412 | 2434 |
| parent_series | 323 | 0 | 0 | 0 | 323 |
| parent_festival | 53 | 2 | 18 | 4 | 29 |
| listing_only | 32 | 0 | 0 | 0 | 32 |

Fit class by event kind:

| event_kind | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| listing_only | 10 | 0 | 0 | 17 | 5 |
| parent_festival | 2 | 1 | 5 | 17 | 28 |
| parent_series | 0 | 0 | 0 | 0 | 323 |
| performance | 1303 | 1673 | 744 | 545 | 1745 |

### By source mix

| multi | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| single-source | 4525 | 816 | 840 | 276 | 2593 |
| multi-source | 1893 | 1191 | 337 | 140 | 225 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 219 | 969 | 362 | 140 | 203 |
| single-source | 1096 | 705 | 387 | 439 | 1898 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| donyc | 1400 | 483 | 636 | 93 | 188 |
| eventbrite_api | 1110 | 0 | 73 | 1 | 1036 |
| venue_site | 985 | 754 | 30 | 66 | 135 |
| allevents | 837 | 246 | 75 | 80 | 436 |
| songkick | 692 | 329 | 0 | 71 | 292 |
| dice | 451 | 131 | 153 | 37 | 130 |
| eventbrite | 237 | 3 | 83 | 2 | 149 |
| ohmyrockness | 144 | 45 | 63 | 16 | 20 |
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
| allevents | 135 | 230 | 96 | 48 | 328 |
| amny_events | 2 | 0 | 0 | 1 | 9 |
| brooklynpaper_events | 0 | 0 | 0 | 0 | 7 |
| classicalvoice | 0 | 5 | 0 | 0 | 0 |
| clubfreetime | 44 | 11 | 10 | 0 | 6 |
| dice | 81 | 116 | 52 | 43 | 159 |
| donyc | 523 | 417 | 159 | 11 | 290 |
| eventbrite | 16 | 3 | 2 | 9 | 207 |
| eventbrite_api | 42 | 0 | 1 | 371 | 696 |
| humanitix_events | 0 | 0 | 0 | 0 | 1 |
| nyc_permitted_events | 0 | 4 | 0 | 0 | 0 |
| nycnoise | 1 | 11 | 23 | 2 | 7 |
| ohmyrockness | 64 | 25 | 36 | 17 | 2 |
| resident_advisor | 4 | 2 | 0 | 69 | 20 |
| songkick | 277 | 314 | 86 | 4 | 11 |
| venue_site | 126 | 536 | 284 | 4 | 35 |

### By borough (dedupe stage; known to be unreliable outside NYC)

| borough | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| Manhattan | 4184 | 1697 | 724 | 286 | 1477 |
| Brooklyn | 1487 | 282 | 376 | 108 | 721 |
| unknown | 333 | 0 | 2 | 6 | 325 |
| Queens | 303 | 28 | 68 | 8 | 199 |
| Staten Island | 70 | 0 | 5 | 1 | 64 |
| Bronx | 41 | 0 | 2 | 7 | 32 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W02 | 1001 | 299 | 219 | 87 | 396 |
| W01 | 885 | 289 | 179 | 50 | 367 |
| W03 | 882 | 314 | 149 | 75 | 344 |
| W04 | 784 | 293 | 144 | 54 | 293 |
| W06 | 557 | 180 | 104 | 43 | 230 |
| W05 | 537 | 187 | 120 | 34 | 196 |
| W53 | 504 | 131 | 89 | 19 | 265 |
| W07 | 475 | 159 | 99 | 19 | 198 |
| W08 | 470 | 155 | 74 | 35 | 206 |
| no date | 323 | 0 | 0 | 0 | 323 |
