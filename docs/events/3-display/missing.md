# Event display — missing data and map fit

Generated from `data/eventdisplay/event_display.parquet` (15,599 events). Shown = displayed at or above the field threshold; hidden = a value is stored but below threshold; missing = no candidate value from any source.

## Field coverage

| field | shown | hidden (stored) | missing | shown % |
|---|---|---|---|---|
| name | 12943 | 1758 | 898 | 83.0% |
| performers | 7316 | 682 | 7601 | 46.9% |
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
| none | 6729 |
| performers | 5529 |
| name + performers + date + venue_name | 928 |
| name + performers | 697 |
| name | 493 |
| name + performers + venue_name | 453 |
| performers + venue_name | 448 |
| venue_name | 191 |
| date | 71 |
| name + venue_name | 43 |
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
| doors + end + room + ticket_url + price + age_policy + status | 679 |
| doors + end + room + price + age_policy + status | 640 |
| doors + end + price + age_policy + status | 464 |
| doors + end + room + age_policy + status | 456 |
| room + status | 421 |
| end + status | 420 |
| performers + doors + end + room + age_policy + status | 414 |
| doors + end + room + ticket_url + info_url + price + age_policy + status | 403 |
| doors + room + age_policy + status | 316 |
| name + performers + doors + end + room + ticket_url + price + age_policy + status | 293 |
| name + doors + end + room + ticket_url + price + age_policy + status | 282 |
| doors + end + room + ticket_url + info_url + age_policy + status | 270 |

## Map fit

| fit_class | events |
|---|---|
| fit | 3090 |
| likely_fit | 3338 |
| borderline | 1180 |
| unlikely_fit | 4956 |
| out | 3035 |

Out / unlikely_fit by category:

| fit_category | events |
|---|---|
| other | 3188 |
| DJ non-vinyl | 1054 |
| comedy | 957 |
| class/workshop | 897 |
| social/networking | 690 |
| theatre | 479 |
| talk/screening | 373 |
| exhibition/tour | 96 |
| market | 95 |
| grey area | 66 |
| fitness | 47 |
| musical | 40 |
| trivia | 9 |

## Displayable and why not

| why | events |
|---|---|
| displayable | 5126 |
| fit | 1656 |
| missing fields | 1274 |
| missing fields + fit | 7543 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 14308 | 5087 | 1630 | 1225 | 6366 |
| parent_series | 895 | 0 | 0 | 0 | 895 |
| listing_only | 243 | 0 | 2 | 28 | 213 |
| parent_festival | 153 | 39 | 24 | 21 | 69 |

Fit class by event kind:

| event_kind | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| listing_only | 36 | 15 | 13 | 131 | 48 |
| parent_festival | 6 | 19 | 43 | 41 | 44 |
| parent_series | 0 | 0 | 0 | 0 | 895 |
| performance | 1138 | 3056 | 3282 | 2863 | 3969 |

### By source mix

| multi | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| single-source | 10254 | 2146 | 1066 | 1065 | 5977 |
| multi-source | 5345 | 2980 | 590 | 209 | 1566 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 288 | 2108 | 1089 | 1078 | 782 |
| single-source | 892 | 982 | 2249 | 1957 | 4174 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| eventbrite_api | 3760 | 86 | 126 | 59 | 3489 |
| donyc | 1907 | 938 | 664 | 109 | 196 |
| allevents | 1793 | 543 | 121 | 151 | 978 |
| venue_site | 1765 | 1320 | 115 | 121 | 209 |
| eventbrite | 1762 | 44 | 318 | 32 | 1368 |
| nycjazzrecord | 1019 | 799 | 5 | 208 | 7 |
| songkick | 789 | 360 | 28 | 345 | 56 |
| dice | 593 | 324 | 104 | 22 | 143 |
| ticketweb_events | 515 | 413 | 92 | 0 | 10 |
| resident_advisor | 237 | 115 | 43 | 51 | 28 |
| ohmyrockness | 153 | 103 | 20 | 26 | 4 |
| brooklynpaper_events | 107 | 22 | 10 | 13 | 62 |
| clubfreetime | 106 | 0 | 0 | 77 | 29 |
| nycnoise | 98 | 47 | 7 | 37 | 7 |
| amny_events | 43 | 0 | 2 | 2 | 39 |
| salsavida | 17 | 0 | 0 | 4 | 13 |
| jambase | 13 | 11 | 0 | 2 | 0 |
| nyc_permitted_events | 8 | 0 | 0 | 8 | 0 |
| humanitix_events | 6 | 0 | 1 | 1 | 4 |
| classicalvoice | 6 | 0 | 0 | 6 | 0 |
| partiful | 4 | 1 | 0 | 0 | 3 |
| nycgovparks_events | 3 | 0 | 0 | 0 | 3 |

Fit class by first source:

| first_source | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| allevents | 159 | 427 | 267 | 298 | 642 |
| amny_events | 8 | 1 | 1 | 5 | 28 |
| brooklynpaper_events | 7 | 22 | 13 | 4 | 61 |
| classicalvoice | 0 | 5 | 1 | 0 | 0 |
| clubfreetime | 19 | 20 | 57 | 0 | 10 |
| dice | 36 | 168 | 179 | 62 | 148 |
| donyc | 370 | 531 | 524 | 28 | 454 |
| eventbrite | 98 | 32 | 44 | 872 | 716 |
| eventbrite_api | 265 | 121 | 24 | 1627 | 1723 |
| humanitix_events | 1 | 0 | 1 | 0 | 4 |
| jambase | 0 | 9 | 4 | 0 | 0 |
| nyc_permitted_events | 0 | 8 | 0 | 0 | 0 |
| nycgovparks_events | 0 | 0 | 0 | 2 | 1 |
| nycjazzrecord | 8 | 637 | 371 | 2 | 1 |
| nycnoise | 2 | 29 | 58 | 6 | 3 |
| ohmyrockness | 10 | 26 | 104 | 12 | 1 |
| partiful | 0 | 0 | 1 | 0 | 3 |
| resident_advisor | 2 | 1 | 167 | 53 | 14 |
| salsavida | 11 | 0 | 4 | 1 | 1 |
| songkick | 59 | 264 | 457 | 4 | 5 |
| ticketweb_events | 31 | 296 | 118 | 1 | 69 |
| venue_site | 94 | 493 | 943 | 58 | 177 |

### By borough (dedupe stage; known to be unreliable outside NYC)

| borough | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| Manhattan | 9479 | 3908 | 1057 | 878 | 3636 |
| Brooklyn | 3488 | 1087 | 487 | 272 | 1642 |
| Queens | 1457 | 98 | 97 | 84 | 1178 |
| unknown | 911 | 1 | 4 | 7 | 899 |
| Bronx | 174 | 30 | 5 | 28 | 111 |
| Staten Island | 90 | 2 | 6 | 5 | 77 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W53 | 2637 | 609 | 367 | 180 | 1481 |
| W02 | 2174 | 819 | 258 | 271 | 826 |
| W01 | 1887 | 665 | 242 | 159 | 821 |
| W03 | 1840 | 720 | 173 | 175 | 772 |
| W04 | 1637 | 657 | 172 | 147 | 661 |
| W06 | 1124 | 419 | 107 | 86 | 512 |
| W05 | 1103 | 410 | 110 | 82 | 501 |
| W07 | 1030 | 386 | 98 | 74 | 472 |
| W08 | 982 | 355 | 107 | 74 | 446 |
| no date | 895 | 0 | 0 | 0 | 895 |
| W52 | 290 | 86 | 22 | 26 | 156 |
