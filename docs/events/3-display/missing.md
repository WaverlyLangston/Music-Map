# Event display — missing data and map fit

Generated from `data/eventdisplay/event_display.parquet` (8,233 events). Shown = displayed at or above the field threshold; hidden = a value is stored but below threshold; missing = no candidate value from any source.

## Field coverage

| field | shown | hidden (stored) | missing | shown % |
|---|---|---|---|---|
| name | 6839 | 949 | 445 | 83.1% |
| performers | 4257 | 359 | 3617 | 51.7% |
| date | 7735 | 55 | 443 | 94.0% |
| start | 7511 | 169 | 553 | 91.2% |
| doors | 1646 | 8 | 6579 | 20.0% |
| end | 2747 | 1980 | 3506 | 33.4% |
| venue_name | 7403 | 380 | 450 | 89.9% |
| room | 1219 | 0 | 7014 | 14.8% |
| ticket_url | 5958 | 1070 | 1205 | 72.4% |
| info_url | 7336 | 452 | 445 | 89.1% |
| price | 4766 | 21 | 3446 | 57.9% |
| age_policy | 2106 | 368 | 5759 | 25.6% |
| status | 72 | 1 | 8160 | 0.9% |

## Events by combination of missing display-rule fields (date, venue, name, performers)

| req_missing | events |
|---|---|
| none | 3831 |
| performers | 2779 |
| name + performers + date + venue_name | 448 |
| name | 372 |
| name + performers | 371 |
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
| performers + doors + room + status | 678 |
| doors + end + room + price + age_policy + status | 656 |
| name + performers + date + start + doors + end + venue_name + room + ticket_url + info_url + price + age_policy + status | 443 |
| end + status | 404 |
| performers + doors + end + room + age_policy + status | 369 |
| doors + end + room + ticket_url + price + age_policy + status | 361 |
| doors + end + price + age_policy + status | 262 |
| name + doors + end + room + ticket_url + price + age_policy + status | 250 |
| room + status | 227 |
| doors + end + room + age_policy + status | 215 |
| name + performers + doors + end + room + ticket_url + price + age_policy + status | 195 |
| doors + end + age_policy + status | 194 |
| room + age_policy + status | 160 |
| doors + room + age_policy + status | 134 |

## Map fit

| fit_class | events |
|---|---|
| fit | 1922 |
| likely_fit | 1126 |
| borderline | 1418 |
| unlikely_fit | 2869 |
| out | 898 |

Out / unlikely_fit by category:

| fit_category | events |
|---|---|
| other | 1627 |
| class/workshop | 521 |
| comedy | 461 |
| DJ non-vinyl | 354 |
| talk/screening | 233 |
| social/networking | 194 |
| theatre | 86 |
| fitness | 76 |
| market | 65 |
| exhibition/tour | 63 |
| grey area | 59 |
| musical | 20 |
| trivia | 8 |

## Displayable and why not

| why | events |
|---|---|
| displayable | 2676 |
| fit | 1188 |
| missing fields | 373 |
| missing fields + fit | 3996 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 7667 | 2674 | 1170 | 369 | 3454 |
| parent_series | 443 | 0 | 0 | 0 | 443 |
| parent_festival | 73 | 2 | 18 | 4 | 49 |
| listing_only | 50 | 0 | 0 | 0 | 50 |

Fit class by event kind:

| event_kind | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| listing_only | 28 | 0 | 0 | 9 | 13 |
| parent_festival | 22 | 1 | 5 | 26 | 19 |
| parent_series | 0 | 0 | 0 | 0 | 443 |
| performance | 1368 | 1921 | 1121 | 863 | 2394 |

### By source mix

| multi | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| single-source | 6029 | 1280 | 813 | 268 | 3668 |
| multi-source | 2204 | 1396 | 375 | 105 | 328 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 243 | 1089 | 416 | 177 | 279 |
| single-source | 1175 | 833 | 710 | 721 | 2590 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| eventbrite_api | 2232 | 65 | 96 | 12 | 2059 |
| venue_site | 1563 | 1194 | 53 | 89 | 227 |
| donyc | 1401 | 585 | 592 | 49 | 175 |
| allevents | 837 | 275 | 69 | 79 | 414 |
| songkick | 686 | 344 | 15 | 52 | 275 |
| dice | 451 | 143 | 157 | 24 | 127 |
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
| allevents | 126 | 254 | 101 | 56 | 300 |
| amny_events | 2 | 0 | 0 | 1 | 9 |
| brooklynpaper_events | 0 | 0 | 0 | 0 | 7 |
| classicalvoice | 0 | 5 | 0 | 0 | 0 |
| clubfreetime | 44 | 11 | 10 | 0 | 6 |
| dice | 81 | 118 | 51 | 43 | 158 |
| donyc | 463 | 448 | 187 | 11 | 292 |
| eventbrite | 22 | 6 | 4 | 29 | 176 |
| eventbrite_api | 163 | 69 | 8 | 657 | 1335 |
| humanitix_events | 0 | 0 | 0 | 0 | 1 |
| nyc_permitted_events | 0 | 4 | 0 | 0 | 0 |
| nycnoise | 1 | 11 | 23 | 2 | 7 |
| ohmyrockness | 63 | 26 | 36 | 17 | 2 |
| resident_advisor | 4 | 2 | 0 | 69 | 20 |
| songkick | 266 | 310 | 95 | 4 | 11 |
| venue_site | 183 | 658 | 611 | 9 | 102 |

### By borough (dedupe stage; known to be unreliable outside NYC)

| borough | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| Manhattan | 5187 | 2297 | 705 | 217 | 1968 |
| Brooklyn | 1911 | 347 | 402 | 115 | 1047 |
| Queens | 501 | 31 | 72 | 27 | 371 |
| unknown | 453 | 0 | 2 | 6 | 445 |
| Bronx | 106 | 1 | 2 | 7 | 96 |
| Staten Island | 75 | 0 | 5 | 1 | 69 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W02 | 1259 | 394 | 212 | 79 | 574 |
| W01 | 1117 | 365 | 180 | 41 | 531 |
| W03 | 1112 | 414 | 143 | 54 | 501 |
| W04 | 1019 | 368 | 152 | 52 | 447 |
| W06 | 715 | 248 | 108 | 35 | 324 |
| W05 | 689 | 257 | 116 | 31 | 285 |
| W07 | 642 | 227 | 100 | 38 | 277 |
| W08 | 626 | 225 | 89 | 21 | 291 |
| W53 | 611 | 178 | 88 | 22 | 323 |
| no date | 443 | 0 | 0 | 0 | 443 |
