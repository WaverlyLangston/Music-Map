# Event display — missing data and map fit

Generated from `data/eventdisplay/event_display.parquet` (18,479 events). Shown = displayed at or above the field threshold; hidden = a value is stored but below threshold; missing = no candidate value from any source.

## Field coverage

| field | shown | hidden (stored) | missing | shown % |
|---|---|---|---|---|
| name | 15659 | 1752 | 1068 | 84.7% |
| performers | 7617 | 575 | 10287 | 41.2% |
| date | 17319 | 95 | 1065 | 93.7% |
| start | 16828 | 238 | 1413 | 91.1% |
| doors | 2953 | 12 | 15514 | 16.0% |
| end | 8155 | 3958 | 6366 | 44.1% |
| venue_name | 15927 | 1317 | 1235 | 86.2% |
| room | 1897 | 0 | 16582 | 10.3% |
| ticket_url | 13131 | 1632 | 3716 | 71.1% |
| info_url | 15712 | 1083 | 1684 | 85.0% |
| price | 12413 | 89 | 5977 | 67.2% |
| age_policy | 6045 | 395 | 12039 | 32.7% |
| status | 569 | 156 | 17754 | 3.1% |

## Events by combination of missing display-rule fields (date, venue, name, performers)

| req_missing | events |
|---|---|
| performers | 7458 |
| none | 7056 |
| name + performers + date + venue_name | 1084 |
| performers + venue_name | 896 |
| name + performers | 825 |
| name | 515 |
| name + performers + venue_name | 321 |
| venue_name | 200 |
| date | 59 |
| name + venue_name | 48 |
| name + performers + date | 7 |
| performers + date | 4 |
| name + date | 3 |
| performers + date + venue_name | 2 |
| date + venue_name | 1 |

## Most common combinations of all missing fields

| all_missing | events |
|---|---|
| performers + doors + room + age_policy + status | 2607 |
| performers + doors + room + status | 2489 |
| name + performers + date + start + doors + end + venue_name + room + ticket_url + info_url + price + age_policy + status | 1065 |
| doors + end + room + ticket_url + price + age_policy + status | 700 |
| doors + end + room + price + age_policy + status | 630 |
| performers + doors + venue_name + room + age_policy + status | 563 |
| doors + end + room + age_policy + status | 499 |
| room + status | 485 |
| doors + end + price + age_policy + status | 467 |
| doors + end + room + ticket_url + info_url + price + age_policy + status | 422 |
| end + status | 417 |
| performers + doors + end + room + age_policy + status | 401 |
| name + performers + doors + end + room + ticket_url + price + age_policy + status | 356 |
| doors + room + age_policy + status | 340 |
| name + doors + end + room + ticket_url + price + age_policy + status | 286 |

## Map fit

| fit_class | events |
|---|---|
| fit | 3240 |
| likely_fit | 3532 |
| borderline | 1093 |
| unlikely_fit | 4476 |
| out | 6138 |

Out / unlikely_fit by category:

| fit_category | events |
|---|---|
| other | 5003 |
| DJ non-vinyl | 1722 |
| comedy | 1072 |
| class/workshop | 853 |
| social/networking | 654 |
| talk/screening | 452 |
| theatre | 313 |
| karaoke | 149 |
| fitness | 126 |
| market | 89 |
| exhibition/tour | 77 |
| musical | 38 |
| trivia | 32 |
| dueling pianos | 22 |
| grey area | 12 |

## Displayable and why not

| why | events |
|---|---|
| displayable | 5424 |
| fit | 1711 |
| missing fields | 1308 |
| missing fields + fit | 10036 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 17024 | 5416 | 1689 | 1260 | 8659 |
| parent_series | 1065 | 0 | 0 | 0 | 1065 |
| listing_only | 279 | 0 | 1 | 26 | 252 |
| parent_festival | 111 | 8 | 21 | 22 | 60 |

Fit class by event kind:

| event_kind | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| listing_only | 33 | 13 | 13 | 183 | 37 |
| parent_festival | 3 | 9 | 21 | 48 | 30 |
| parent_series | 0 | 0 | 0 | 0 | 1065 |
| performance | 1057 | 3218 | 3498 | 5907 | 3344 |

### By source mix

| multi | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| single-source | 13427 | 2257 | 1209 | 1097 | 8864 |
| multi-source | 5052 | 3167 | 502 | 211 | 1172 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 288 | 2196 | 1192 | 839 | 537 |
| single-source | 805 | 1044 | 2340 | 5299 | 3939 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| eventbrite_api | 6470 | 53 | 276 | 64 | 6077 |
| venue_site | 2333 | 1453 | 213 | 132 | 535 |
| donyc | 1867 | 902 | 665 | 83 | 217 |
| allevents | 1632 | 541 | 87 | 149 | 855 |
| nycjazzrecord | 1003 | 786 | 3 | 188 | 26 |
| eventbrite | 925 | 110 | 116 | 47 | 652 |
| dice | 860 | 413 | 133 | 28 | 286 |
| songkick | 808 | 356 | 47 | 349 | 56 |
| ticketweb_events | 525 | 445 | 62 | 2 | 16 |
| resident_advisor | 322 | 162 | 63 | 57 | 40 |
| ohmyrockness | 158 | 105 | 20 | 29 | 4 |
| brooklynpaper_events | 158 | 22 | 18 | 16 | 102 |
| clubfreetime | 127 | 0 | 0 | 104 | 23 |
| nycnoise | 96 | 50 | 5 | 36 | 5 |
| amny_events | 49 | 0 | 2 | 0 | 47 |
| jambase | 28 | 25 | 0 | 3 | 0 |
| salsavida | 17 | 0 | 0 | 4 | 13 |
| humanitix_events | 10 | 0 | 1 | 2 | 7 |
| partiful | 9 | 1 | 0 | 1 | 7 |
| nyc_permitted_events | 8 | 0 | 0 | 8 | 0 |
| classicalvoice | 6 | 0 | 0 | 6 | 0 |
| nycgovparks_events | 3 | 0 | 0 | 0 | 3 |

Fit class by first source:

| first_source | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| allevents | 152 | 435 | 256 | 280 | 509 |
| amny_events | 7 | 0 | 0 | 8 | 34 |
| brooklynpaper_events | 12 | 25 | 13 | 17 | 91 |
| classicalvoice | 0 | 5 | 1 | 0 | 0 |
| clubfreetime | 8 | 22 | 82 | 4 | 11 |
| dice | 42 | 174 | 268 | 194 | 182 |
| donyc | 349 | 501 | 495 | 101 | 421 |
| eventbrite | 56 | 120 | 37 | 383 | 329 |
| eventbrite_api | 242 | 93 | 26 | 4534 | 1575 |
| humanitix_events | 2 | 1 | 1 | 0 | 6 |
| jambase | 0 | 12 | 16 | 0 | 0 |
| nyc_permitted_events | 0 | 8 | 0 | 0 | 0 |
| nycgovparks_events | 0 | 0 | 0 | 0 | 3 |
| nycjazzrecord | 24 | 625 | 352 | 2 | 0 |
| nycnoise | 1 | 30 | 58 | 4 | 3 |
| ohmyrockness | 9 | 24 | 111 | 13 | 1 |
| partiful | 0 | 0 | 2 | 2 | 5 |
| resident_advisor | 2 | 0 | 219 | 90 | 11 |
| salsavida | 11 | 0 | 4 | 1 | 1 |
| songkick | 62 | 268 | 453 | 17 | 8 |
| ticketweb_events | 41 | 323 | 127 | 1 | 33 |
| venue_site | 73 | 574 | 1011 | 487 | 188 |

### By borough (dedupe stage; known to be unreliable outside NYC)

| borough | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| Manhattan | 10592 | 3971 | 1041 | 876 | 4704 |
| Brooklyn | 4363 | 1297 | 529 | 294 | 2243 |
| Queens | 1766 | 116 | 134 | 93 | 1423 |
| unknown | 1473 | 2 | 4 | 11 | 1456 |
| Bronx | 190 | 30 | 3 | 30 | 127 |
| Staten Island | 95 | 8 | 0 | 4 | 83 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W53 | 2752 | 647 | 332 | 144 | 1629 |
| W02 | 2699 | 884 | 268 | 277 | 1270 |
| W01 | 2365 | 719 | 261 | 170 | 1215 |
| W03 | 2307 | 779 | 199 | 183 | 1146 |
| W04 | 2120 | 717 | 197 | 156 | 1050 |
| W06 | 1335 | 422 | 121 | 109 | 683 |
| W05 | 1325 | 423 | 129 | 90 | 683 |
| W07 | 1237 | 402 | 90 | 85 | 660 |
| W08 | 1177 | 363 | 112 | 86 | 616 |
| no date | 1065 | 0 | 0 | 0 | 1065 |
| W52 | 97 | 68 | 2 | 8 | 19 |
