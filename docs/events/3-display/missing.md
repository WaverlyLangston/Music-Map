# Event display — missing data and map fit

Generated from `data/eventdisplay/event_display.parquet` (15,599 events). Shown = displayed at or above the field threshold; hidden = a value is stored but below threshold; missing = no candidate value from any source.

## Field coverage

| field | shown | hidden (stored) | missing | shown % |
|---|---|---|---|---|
| name | 12960 | 1741 | 898 | 83.1% |
| performers | 7314 | 683 | 7602 | 46.9% |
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
| none | 6732 |
| performers | 5533 |
| name + performers + date + venue_name | 928 |
| name + performers | 693 |
| name | 490 |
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
| performers + doors + end + room + age_policy + status | 417 |
| doors + end + room + ticket_url + info_url + price + age_policy + status | 403 |
| doors + room + age_policy + status | 316 |
| name + performers + doors + end + room + ticket_url + price + age_policy + status | 293 |
| name + doors + end + room + ticket_url + price + age_policy + status | 282 |
| doors + end + room + ticket_url + info_url + age_policy + status | 270 |

## Map fit

| fit_class | events |
|---|---|
| fit | 3090 |
| likely_fit | 3355 |
| borderline | 1168 |
| unlikely_fit | 4951 |
| out | 3035 |

Out / unlikely_fit by category:

| fit_category | events |
|---|---|
| other | 3185 |
| DJ non-vinyl | 1052 |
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
| displayable | 5148 |
| fit | 1645 |
| missing fields | 1266 |
| missing fields + fit | 7540 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 14339 | 5135 | 1621 | 1220 | 6363 |
| parent_series | 895 | 0 | 0 | 0 | 895 |
| listing_only | 243 | 0 | 2 | 28 | 213 |
| parent_festival | 122 | 13 | 22 | 18 | 69 |

Fit class by event kind:

| event_kind | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| listing_only | 36 | 15 | 13 | 131 | 48 |
| parent_festival | 6 | 10 | 21 | 41 | 44 |
| parent_series | 0 | 0 | 0 | 0 | 895 |
| performance | 1126 | 3065 | 3321 | 2863 | 3964 |

### By source mix

| multi | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| single-source | 10254 | 2151 | 1061 | 1065 | 5977 |
| multi-source | 5345 | 2997 | 584 | 201 | 1563 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 284 | 2108 | 1095 | 1078 | 780 |
| single-source | 884 | 982 | 2260 | 1957 | 4171 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| eventbrite_api | 3760 | 86 | 126 | 59 | 3489 |
| donyc | 1907 | 940 | 662 | 109 | 196 |
| allevents | 1793 | 545 | 120 | 150 | 978 |
| venue_site | 1765 | 1325 | 110 | 121 | 209 |
| eventbrite | 1762 | 44 | 318 | 32 | 1368 |
| nycjazzrecord | 1019 | 801 | 7 | 204 | 7 |
| songkick | 789 | 360 | 28 | 345 | 56 |
| dice | 593 | 329 | 104 | 18 | 142 |
| ticketweb_events | 515 | 415 | 91 | 0 | 9 |
| resident_advisor | 237 | 116 | 42 | 51 | 28 |
| ohmyrockness | 153 | 105 | 18 | 26 | 4 |
| brooklynpaper_events | 107 | 22 | 10 | 13 | 62 |
| clubfreetime | 106 | 0 | 0 | 77 | 29 |
| nycnoise | 98 | 48 | 6 | 38 | 6 |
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
| allevents | 158 | 427 | 268 | 298 | 642 |
| amny_events | 8 | 1 | 1 | 5 | 28 |
| brooklynpaper_events | 7 | 22 | 13 | 4 | 61 |
| classicalvoice | 0 | 5 | 1 | 0 | 0 |
| clubfreetime | 19 | 20 | 57 | 0 | 10 |
| dice | 36 | 168 | 180 | 62 | 147 |
| donyc | 371 | 531 | 525 | 28 | 452 |
| eventbrite | 98 | 32 | 44 | 872 | 716 |
| eventbrite_api | 265 | 121 | 24 | 1627 | 1723 |
| humanitix_events | 1 | 0 | 1 | 0 | 4 |
| jambase | 0 | 9 | 4 | 0 | 0 |
| nyc_permitted_events | 0 | 8 | 0 | 0 | 0 |
| nycgovparks_events | 0 | 0 | 0 | 2 | 1 |
| nycjazzrecord | 8 | 637 | 371 | 2 | 1 |
| nycnoise | 1 | 29 | 59 | 6 | 3 |
| ohmyrockness | 8 | 26 | 106 | 12 | 1 |
| partiful | 0 | 0 | 1 | 0 | 3 |
| resident_advisor | 2 | 1 | 167 | 53 | 14 |
| salsavida | 11 | 0 | 4 | 1 | 1 |
| songkick | 59 | 264 | 457 | 4 | 5 |
| ticketweb_events | 30 | 296 | 119 | 1 | 69 |
| venue_site | 86 | 493 | 953 | 58 | 175 |

### By borough (dedupe stage; known to be unreliable outside NYC)

| borough | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| Manhattan | 9479 | 3919 | 1051 | 874 | 3635 |
| Brooklyn | 3488 | 1097 | 483 | 267 | 1641 |
| Queens | 1457 | 99 | 96 | 85 | 1177 |
| unknown | 911 | 1 | 4 | 7 | 899 |
| Bronx | 174 | 30 | 5 | 28 | 111 |
| Staten Island | 90 | 2 | 6 | 5 | 77 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W53 | 2637 | 623 | 358 | 178 | 1478 |
| W02 | 2174 | 820 | 259 | 269 | 826 |
| W01 | 1887 | 667 | 240 | 159 | 821 |
| W03 | 1840 | 721 | 173 | 174 | 772 |
| W04 | 1637 | 661 | 171 | 144 | 661 |
| W06 | 1124 | 419 | 107 | 86 | 512 |
| W05 | 1103 | 410 | 110 | 82 | 501 |
| W07 | 1030 | 386 | 98 | 74 | 472 |
| W08 | 982 | 355 | 107 | 74 | 446 |
| no date | 895 | 0 | 0 | 0 | 895 |
| W52 | 290 | 86 | 22 | 26 | 156 |
