# Event display — missing data and map fit

Generated from `data/eventdisplay/event_display.parquet` (15,599 events). Shown = displayed at or above the field threshold; hidden = a value is stored but below threshold; missing = no candidate value from any source.

## Field coverage

| field | shown | hidden (stored) | missing | shown % |
|---|---|---|---|---|
| name | 12960 | 1741 | 898 | 83.1% |
| performers | 7308 | 653 | 7638 | 46.8% |
| date | 14583 | 121 | 895 | 93.5% |
| start | 14061 | 219 | 1319 | 90.1% |
| doors | 2622 | 12 | 12965 | 16.8% |
| end | 5958 | 3339 | 6302 | 38.2% |
| venue_name | 13533 | 1015 | 1051 | 86.8% |
| room | 1753 | 0 | 13846 | 11.2% |
| ticket_url | 10680 | 1694 | 3225 | 68.5% |
| info_url | 13011 | 1074 | 1514 | 83.4% |
| price | 10097 | 47 | 5455 | 64.7% |
| age_policy | 4709 | 402 | 10488 | 30.2% |
| status | 417 | 46 | 15136 | 2.7% |

## Events by combination of missing display-rule fields (date, venue, name, performers)

| req_missing | events |
|---|---|
| none | 6720 |
| performers | 5545 |
| name + performers + date + venue_name | 928 |
| name + performers | 693 |
| name | 490 |
| name + performers + venue_name | 449 |
| performers + venue_name | 448 |
| venue_name | 191 |
| date | 71 |
| name + venue_name | 47 |
| name + performers + date | 7 |
| name + date | 4 |
| performers + date | 3 |
| performers + date + venue_name | 2 |
| date + venue_name | 1 |

## Most common combinations of all missing fields

| all_missing | events |
|---|---|
| performers + doors + room + age_policy + status | 2030 |
| performers + doors + room + status | 1705 |
| name + performers + date + start + doors + end + venue_name + room + ticket_url + info_url + price + age_policy + status | 906 |
| doors + end + room + ticket_url + price + age_policy + status | 680 |
| doors + end + room + price + age_policy + status | 638 |
| doors + end + price + age_policy + status | 463 |
| doors + end + room + age_policy + status | 458 |
| room + status | 421 |
| end + status | 420 |
| performers + doors + end + room + age_policy + status | 415 |
| doors + end + room + ticket_url + info_url + price + age_policy + status | 403 |
| doors + room + age_policy + status | 316 |
| name + performers + doors + end + room + ticket_url + price + age_policy + status | 293 |
| name + doors + end + room + ticket_url + price + age_policy + status | 282 |
| doors + end + room + ticket_url + info_url + age_policy + status | 267 |

## Map fit

| fit_class | events |
|---|---|
| fit | 3112 |
| likely_fit | 3345 |
| borderline | 1132 |
| unlikely_fit | 4442 |
| out | 3568 |

Out / unlikely_fit by category:

| fit_category | events |
|---|---|
| other | 3258 |
| DJ non-vinyl | 1051 |
| comedy | 908 |
| class/workshop | 884 |
| social/networking | 685 |
| theatre | 545 |
| talk/screening | 371 |
| exhibition/tour | 96 |
| market | 95 |
| fitness | 47 |
| musical | 40 |
| grey area | 21 |
| trivia | 9 |

## Displayable and why not

| why | events |
|---|---|
| displayable | 5165 |
| fit | 1633 |
| missing fields | 1260 |
| missing fields + fit | 7541 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 14340 | 5153 | 1610 | 1213 | 6364 |
| parent_series | 895 | 0 | 0 | 0 | 895 |
| listing_only | 243 | 0 | 1 | 28 | 214 |
| parent_festival | 121 | 12 | 22 | 19 | 68 |

Fit class by event kind:

| event_kind | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| listing_only | 35 | 15 | 13 | 131 | 49 |
| parent_festival | 5 | 9 | 22 | 42 | 43 |
| parent_series | 0 | 0 | 0 | 0 | 895 |
| performance | 1092 | 3088 | 3310 | 3395 | 3455 |

### By source mix

| multi | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| single-source | 10254 | 2161 | 1055 | 1059 | 5979 |
| multi-source | 5345 | 3004 | 578 | 201 | 1562 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 277 | 2129 | 1082 | 1078 | 779 |
| single-source | 855 | 983 | 2263 | 2490 | 3663 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| eventbrite_api | 3760 | 86 | 126 | 59 | 3489 |
| donyc | 1907 | 942 | 662 | 107 | 196 |
| allevents | 1793 | 546 | 119 | 150 | 978 |
| venue_site | 1765 | 1331 | 106 | 124 | 204 |
| eventbrite | 1762 | 45 | 317 | 33 | 1367 |
| nycjazzrecord | 1019 | 803 | 6 | 184 | 26 |
| songkick | 789 | 360 | 28 | 345 | 56 |
| dice | 593 | 329 | 104 | 18 | 142 |
| ticketweb_events | 515 | 418 | 88 | 0 | 9 |
| resident_advisor | 237 | 118 | 40 | 52 | 27 |
| ohmyrockness | 153 | 105 | 18 | 26 | 4 |
| brooklynpaper_events | 107 | 22 | 10 | 13 | 62 |
| clubfreetime | 106 | 0 | 0 | 88 | 18 |
| nycnoise | 98 | 48 | 6 | 38 | 6 |
| amny_events | 43 | 0 | 2 | 2 | 39 |
| salsavida | 17 | 0 | 0 | 4 | 13 |
| jambase | 13 | 11 | 0 | 2 | 0 |
| nyc_permitted_events | 8 | 0 | 0 | 8 | 0 |
| classicalvoice | 6 | 0 | 0 | 6 | 0 |
| humanitix_events | 6 | 0 | 1 | 1 | 4 |
| partiful | 4 | 1 | 0 | 0 | 3 |
| nycgovparks_events | 3 | 0 | 0 | 0 | 3 |

Fit class by first source:

| first_source | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| allevents | 161 | 432 | 264 | 298 | 638 |
| amny_events | 8 | 1 | 1 | 5 | 28 |
| brooklynpaper_events | 6 | 22 | 13 | 4 | 62 |
| classicalvoice | 0 | 5 | 1 | 0 | 0 |
| clubfreetime | 8 | 20 | 68 | 0 | 10 |
| dice | 37 | 169 | 179 | 62 | 146 |
| donyc | 369 | 530 | 526 | 30 | 452 |
| eventbrite | 93 | 32 | 46 | 872 | 719 |
| eventbrite_api | 234 | 124 | 21 | 2158 | 1223 |
| humanitix_events | 1 | 0 | 1 | 0 | 4 |
| jambase | 0 | 9 | 4 | 0 | 0 |
| nyc_permitted_events | 0 | 8 | 0 | 0 | 0 |
| nycgovparks_events | 0 | 0 | 0 | 2 | 1 |
| nycjazzrecord | 27 | 638 | 352 | 2 | 0 |
| nycnoise | 1 | 29 | 59 | 6 | 3 |
| ohmyrockness | 8 | 26 | 106 | 12 | 1 |
| partiful | 0 | 0 | 1 | 0 | 3 |
| resident_advisor | 2 | 1 | 170 | 53 | 11 |
| salsavida | 11 | 0 | 4 | 1 | 1 |
| songkick | 58 | 274 | 448 | 4 | 5 |
| ticketweb_events | 28 | 299 | 119 | 1 | 68 |
| venue_site | 80 | 493 | 962 | 58 | 172 |

### By borough (dedupe stage; known to be unreliable outside NYC)

| borough | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| Manhattan | 9479 | 3933 | 1040 | 863 | 3643 |
| Brooklyn | 3488 | 1100 | 482 | 272 | 1634 |
| Queens | 1457 | 99 | 96 | 85 | 1177 |
| unknown | 911 | 1 | 4 | 7 | 899 |
| Bronx | 174 | 30 | 5 | 28 | 111 |
| Staten Island | 90 | 2 | 6 | 5 | 77 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W53 | 2637 | 624 | 356 | 179 | 1478 |
| W02 | 2174 | 824 | 255 | 264 | 831 |
| W01 | 1887 | 669 | 239 | 158 | 821 |
| W03 | 1840 | 724 | 172 | 173 | 771 |
| W04 | 1637 | 666 | 167 | 143 | 661 |
| W06 | 1124 | 419 | 107 | 87 | 511 |
| W05 | 1103 | 410 | 110 | 82 | 501 |
| W07 | 1030 | 387 | 97 | 74 | 472 |
| W08 | 982 | 355 | 108 | 74 | 445 |
| no date | 895 | 0 | 0 | 0 | 895 |
| W52 | 290 | 87 | 22 | 26 | 155 |
