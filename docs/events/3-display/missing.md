# Event display — missing data and map fit

Generated from `data/eventdisplay/event_display.parquet` (8,109 events). Shown = displayed at or above the field threshold; hidden = a value is stored but below threshold; missing = no candidate value from any source.

## Field coverage

| field | shown | hidden (stored) | missing | shown % |
|---|---|---|---|---|
| name | 6718 | 952 | 439 | 82.8% |
| performers | 4165 | 354 | 3590 | 51.4% |
| date | 7617 | 55 | 437 | 93.9% |
| start | 7393 | 169 | 547 | 91.2% |
| doors | 1532 | 8 | 6569 | 18.9% |
| end | 2748 | 1906 | 3455 | 33.9% |
| venue_name | 7287 | 378 | 444 | 89.9% |
| room | 1192 | 0 | 6917 | 14.7% |
| ticket_url | 5926 | 994 | 1189 | 73.1% |
| info_url | 7183 | 487 | 439 | 88.6% |
| price | 4628 | 21 | 3460 | 57.1% |
| age_policy | 2086 | 366 | 5657 | 25.7% |
| status | 72 | 1 | 8036 | 0.9% |

## Events by combination of missing display-rule fields (date, venue, name, performers)

| req_missing | events |
|---|---|
| none | 3737 |
| performers | 2753 |
| name + performers + date + venue_name | 442 |
| name | 376 |
| name + performers | 371 |
| name + performers + venue_name | 176 |
| performers + venue_name | 150 |
| date | 46 |
| venue_name | 43 |
| name + venue_name | 11 |
| name + performers + date | 2 |
| performers + date | 2 |

## Most common combinations of all missing fields

| all_missing | events |
|---|---|
| performers + doors + room + age_policy + status | 1013 |
| performers + doors + room + status | 678 |
| doors + end + room + price + age_policy + status | 677 |
| name + performers + date + start + doors + end + venue_name + room + ticket_url + info_url + price + age_policy + status | 437 |
| end + status | 403 |
| doors + end + room + ticket_url + price + age_policy + status | 361 |
| performers + doors + end + room + age_policy + status | 350 |
| doors + end + price + age_policy + status | 261 |
| name + doors + end + room + ticket_url + price + age_policy + status | 253 |
| room + status | 227 |
| doors + end + room + age_policy + status | 207 |
| name + performers + doors + end + room + ticket_url + price + age_policy + status | 195 |
| doors + end + age_policy + status | 194 |
| room + age_policy + status | 160 |
| doors + room + age_policy + status | 134 |

## Map fit

| fit_class | events |
|---|---|
| fit | 1900 |
| likely_fit | 1057 |
| borderline | 1407 |
| unlikely_fit | 2848 |
| out | 897 |

Out / unlikely_fit by category:

| fit_category | events |
|---|---|
| other | 1621 |
| class/workshop | 520 |
| comedy | 461 |
| DJ non-vinyl | 354 |
| talk/screening | 233 |
| social/networking | 194 |
| fitness | 76 |
| theatre | 73 |
| market | 65 |
| exhibition/tour | 63 |
| grey area | 59 |
| musical | 18 |
| trivia | 8 |

## Displayable and why not

| why | events |
|---|---|
| displayable | 2590 |
| fit | 1180 |
| missing fields | 369 |
| missing fields + fit | 3970 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 7550 | 2588 | 1162 | 365 | 3435 |
| parent_series | 437 | 0 | 0 | 0 | 437 |
| parent_festival | 73 | 2 | 18 | 4 | 49 |
| listing_only | 49 | 0 | 0 | 0 | 49 |

Fit class by event kind:

| event_kind | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| listing_only | 27 | 0 | 0 | 9 | 13 |
| parent_festival | 22 | 1 | 5 | 26 | 19 |
| parent_series | 0 | 0 | 0 | 0 | 437 |
| performance | 1358 | 1899 | 1052 | 862 | 2379 |

### By source mix

| multi | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| single-source | 5917 | 1207 | 802 | 266 | 3642 |
| multi-source | 2192 | 1383 | 378 | 103 | 328 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 248 | 1081 | 409 | 177 | 277 |
| single-source | 1159 | 819 | 648 | 720 | 2571 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| eventbrite_api | 2232 | 65 | 96 | 12 | 2059 |
| venue_site | 1443 | 1120 | 34 | 87 | 202 |
| donyc | 1400 | 571 | 604 | 48 | 177 |
| allevents | 837 | 276 | 69 | 78 | 414 |
| songkick | 689 | 345 | 14 | 52 | 278 |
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
| allevents | 126 | 252 | 103 | 56 | 300 |
| amny_events | 2 | 0 | 0 | 1 | 9 |
| brooklynpaper_events | 0 | 0 | 0 | 0 | 7 |
| classicalvoice | 0 | 5 | 0 | 0 | 0 |
| clubfreetime | 44 | 11 | 10 | 0 | 6 |
| dice | 81 | 118 | 51 | 43 | 158 |
| donyc | 469 | 434 | 186 | 11 | 300 |
| eventbrite | 22 | 6 | 4 | 29 | 176 |
| eventbrite_api | 163 | 69 | 8 | 657 | 1335 |
| humanitix_events | 0 | 0 | 0 | 0 | 1 |
| nyc_permitted_events | 0 | 4 | 0 | 0 | 0 |
| nycnoise | 1 | 11 | 23 | 2 | 7 |
| ohmyrockness | 63 | 26 | 36 | 17 | 2 |
| resident_advisor | 4 | 1 | 1 | 69 | 20 |
| songkick | 269 | 312 | 93 | 4 | 11 |
| venue_site | 163 | 651 | 542 | 8 | 79 |

### By borough (dedupe stage; known to be unreliable outside NYC)

| borough | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| Manhattan | 5069 | 2211 | 697 | 213 | 1948 |
| Brooklyn | 1911 | 347 | 402 | 115 | 1047 |
| Queens | 501 | 31 | 72 | 27 | 371 |
| unknown | 447 | 0 | 2 | 6 | 439 |
| Bronx | 106 | 1 | 2 | 7 | 96 |
| Staten Island | 75 | 0 | 5 | 1 | 69 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W02 | 1245 | 384 | 210 | 79 | 572 |
| W01 | 1104 | 356 | 175 | 41 | 532 |
| W03 | 1098 | 399 | 144 | 54 | 501 |
| W04 | 1004 | 358 | 149 | 52 | 445 |
| W06 | 701 | 243 | 107 | 33 | 318 |
| W05 | 676 | 247 | 118 | 31 | 280 |
| W07 | 631 | 214 | 101 | 38 | 278 |
| W53 | 607 | 174 | 88 | 22 | 323 |
| W08 | 606 | 215 | 88 | 19 | 284 |
| no date | 437 | 0 | 0 | 0 | 437 |
