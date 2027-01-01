# Event display — missing data and map fit

Generated from `data/eventdisplay/event_display.parquet` (18,475 events). Shown = displayed at or above the field threshold; hidden = a value is stored but below threshold; missing = no candidate value from any source.

## Field coverage

| field | shown | hidden (stored) | missing | shown % |
|---|---|---|---|---|
| name | 15663 | 1740 | 1072 | 84.8% |
| performers | 7801 | 746 | 9928 | 42.2% |
| date | 17311 | 95 | 1069 | 93.7% |
| start | 16821 | 238 | 1416 | 91.0% |
| doors | 2942 | 13 | 15520 | 15.9% |
| end | 8151 | 3954 | 6370 | 44.1% |
| venue_name | 15918 | 1318 | 1239 | 86.2% |
| room | 1852 | 0 | 16623 | 10.0% |
| ticket_url | 13120 | 1639 | 3716 | 71.0% |
| info_url | 15707 | 1084 | 1684 | 85.0% |
| price | 12394 | 90 | 5991 | 67.1% |
| age_policy | 5959 | 403 | 12113 | 32.3% |
| status | 566 | 156 | 17753 | 3.1% |

## Events by combination of missing display-rule fields (date, venue, name, performers)

| req_missing | events |
|---|---|
| performers | 7299 |
| none | 7219 |
| name + performers + date + venue_name | 1088 |
| performers + venue_name | 884 |
| name + performers | 819 |
| name | 508 |
| name + performers + venue_name | 319 |
| venue_name | 213 |
| date | 60 |
| name + venue_name | 50 |
| name + performers + date | 7 |
| performers + date | 3 |
| name + date | 3 |
| performers + date + venue_name | 2 |
| date + venue_name | 1 |

## Most common combinations of all missing fields

| all_missing | events |
|---|---|
| performers + doors + room + age_policy + status | 2551 |
| performers + doors + room + status | 2454 |
| name + performers + date + start + doors + end + venue_name + room + ticket_url + info_url + price + age_policy + status | 1069 |
| doors + end + room + ticket_url + price + age_policy + status | 702 |
| doors + end + room + price + age_policy + status | 646 |
| performers + doors + venue_name + room + age_policy + status | 558 |
| doors + end + room + age_policy + status | 515 |
| room + status | 480 |
| doors + end + price + age_policy + status | 467 |
| doors + end + room + ticket_url + info_url + price + age_policy + status | 423 |
| end + status | 416 |
| doors + room + age_policy + status | 399 |
| performers + doors + end + room + age_policy + status | 396 |
| name + performers + doors + end + room + ticket_url + price + age_policy + status | 357 |
| name + doors + end + room + ticket_url + price + age_policy + status | 290 |

## Map fit

| fit_class | events |
|---|---|
| fit | 3244 |
| likely_fit | 3545 |
| borderline | 1095 |
| unlikely_fit | 4478 |
| out | 6113 |

Out / unlikely_fit by category:

| fit_category | events |
|---|---|
| other | 4979 |
| DJ non-vinyl | 1723 |
| comedy | 1071 |
| class/workshop | 853 |
| social/networking | 654 |
| talk/screening | 452 |
| theatre | 314 |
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
| displayable | 5459 |
| fit | 1837 |
| missing fields | 1292 |
| missing fields + fit | 9887 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 17025 | 5448 | 1810 | 1246 | 8521 |
| parent_series | 1069 | 0 | 0 | 0 | 1069 |
| listing_only | 270 | 0 | 1 | 27 | 242 |
| parent_festival | 111 | 11 | 26 | 19 | 55 |

Fit class by event kind:

| event_kind | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| listing_only | 33 | 13 | 14 | 174 | 36 |
| parent_festival | 3 | 8 | 22 | 47 | 31 |
| parent_series | 0 | 0 | 0 | 0 | 1069 |
| performance | 1059 | 3223 | 3509 | 5892 | 3342 |

### By source mix

| multi | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| single-source | 13421 | 2270 | 1228 | 1089 | 8834 |
| multi-source | 5054 | 3189 | 609 | 203 | 1053 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 285 | 2203 | 1199 | 831 | 536 |
| single-source | 810 | 1041 | 2346 | 5282 | 3942 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| eventbrite_api | 6468 | 53 | 292 | 64 | 6059 |
| venue_site | 2333 | 1459 | 207 | 132 | 535 |
| donyc | 1865 | 902 | 668 | 82 | 213 |
| allevents | 1632 | 549 | 108 | 148 | 827 |
| nycjazzrecord | 1003 | 789 | 3 | 185 | 26 |
| eventbrite | 925 | 117 | 193 | 42 | 573 |
| dice | 857 | 417 | 141 | 25 | 274 |
| songkick | 808 | 357 | 42 | 349 | 60 |
| ticketweb_events | 524 | 449 | 70 | 0 | 5 |
| resident_advisor | 322 | 164 | 65 | 56 | 37 |
| ohmyrockness | 158 | 105 | 20 | 29 | 4 |
| brooklynpaper_events | 158 | 22 | 19 | 16 | 101 |
| clubfreetime | 127 | 0 | 0 | 104 | 23 |
| nycnoise | 96 | 50 | 5 | 36 | 5 |
| amny_events | 49 | 0 | 2 | 0 | 47 |
| jambase | 28 | 25 | 0 | 3 | 0 |
| salsavida | 17 | 0 | 0 | 4 | 13 |
| humanitix_events | 10 | 0 | 2 | 2 | 6 |
| partiful | 9 | 1 | 0 | 1 | 7 |
| nyc_permitted_events | 8 | 0 | 0 | 8 | 0 |
| classicalvoice | 6 | 0 | 0 | 6 | 0 |
| nycgovparks_events | 3 | 0 | 0 | 0 | 3 |

Fit class by first source:

| first_source | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| allevents | 149 | 439 | 259 | 280 | 505 |
| amny_events | 7 | 0 | 0 | 8 | 34 |
| brooklynpaper_events | 12 | 25 | 13 | 17 | 91 |
| classicalvoice | 0 | 5 | 1 | 0 | 0 |
| clubfreetime | 8 | 22 | 82 | 4 | 11 |
| dice | 42 | 174 | 269 | 192 | 180 |
| donyc | 351 | 501 | 495 | 100 | 418 |
| eventbrite | 56 | 121 | 38 | 377 | 333 |
| eventbrite_api | 242 | 93 | 26 | 4532 | 1575 |
| humanitix_events | 2 | 1 | 1 | 0 | 6 |
| jambase | 0 | 13 | 15 | 0 | 0 |
| nyc_permitted_events | 0 | 8 | 0 | 0 | 0 |
| nycgovparks_events | 0 | 0 | 0 | 0 | 3 |
| nycjazzrecord | 24 | 627 | 350 | 2 | 0 |
| nycnoise | 1 | 30 | 58 | 4 | 3 |
| ohmyrockness | 9 | 24 | 111 | 13 | 1 |
| partiful | 0 | 0 | 2 | 2 | 5 |
| resident_advisor | 2 | 1 | 219 | 89 | 11 |
| salsavida | 11 | 0 | 4 | 1 | 1 |
| songkick | 62 | 267 | 455 | 16 | 8 |
| ticketweb_events | 41 | 320 | 129 | 1 | 33 |
| venue_site | 76 | 573 | 1018 | 475 | 191 |

### By borough (dedupe stage; known to be unreliable outside NYC)

| borough | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| Manhattan | 10584 | 3993 | 1108 | 867 | 4616 |
| Brooklyn | 4363 | 1306 | 568 | 290 | 2199 |
| Queens | 1766 | 120 | 152 | 90 | 1404 |
| unknown | 1477 | 2 | 4 | 11 | 1460 |
| Bronx | 190 | 30 | 5 | 30 | 125 |
| Staten Island | 95 | 8 | 0 | 4 | 83 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W53 | 2746 | 654 | 378 | 143 | 1571 |
| W02 | 2698 | 889 | 294 | 275 | 1240 |
| W01 | 2362 | 722 | 280 | 165 | 1195 |
| W03 | 2307 | 785 | 211 | 180 | 1131 |
| W04 | 2120 | 720 | 202 | 155 | 1043 |
| W06 | 1335 | 425 | 125 | 107 | 678 |
| W05 | 1326 | 428 | 131 | 89 | 678 |
| W07 | 1237 | 402 | 98 | 85 | 652 |
| W08 | 1178 | 366 | 115 | 85 | 612 |
| no date | 1069 | 0 | 0 | 0 | 1069 |
| W52 | 97 | 68 | 3 | 8 | 18 |
