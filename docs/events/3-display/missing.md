# Event display — missing data and map fit

Generated from `data/eventdisplay/event_display.parquet` (15,303 events). Shown = displayed at or above the field threshold; hidden = a value is stored but below threshold; missing = no candidate value from any source.

## Field coverage

| field | shown | hidden (stored) | missing | shown % |
|---|---|---|---|---|
| name | 12635 | 1782 | 886 | 82.6% |
| performers | 7029 | 676 | 7598 | 45.9% |
| date | 14307 | 113 | 883 | 93.5% |
| start | 13771 | 223 | 1309 | 90.0% |
| doors | 2527 | 12 | 12764 | 16.5% |
| end | 5961 | 3295 | 6047 | 39.0% |
| venue_name | 13250 | 1014 | 1039 | 86.6% |
| room | 1704 | 0 | 13599 | 11.1% |
| ticket_url | 10487 | 1720 | 3096 | 68.5% |
| info_url | 12721 | 1093 | 1489 | 83.1% |
| price | 9998 | 46 | 5259 | 65.3% |
| age_policy | 4679 | 401 | 10223 | 30.6% |
| status | 387 | 46 | 14870 | 2.5% |

## Events by combination of missing display-rule fields (date, venue, name, performers)

| req_missing | events |
|---|---|
| none | 6283 |
| performers | 5672 |
| name + performers + date + venue_name | 916 |
| name + performers | 713 |
| name | 505 |
| name + performers + venue_name | 454 |
| performers + venue_name | 448 |
| venue_name | 189 |
| date | 65 |
| name + venue_name | 43 |
| name + performers + date | 7 |
| performers + date | 3 |
| name + date | 2 |
| performers + date + venue_name | 2 |
| date + venue_name | 1 |

## Most common combinations of all missing fields

| all_missing | events |
|---|---|
| performers + doors + room + age_policy + status | 2047 |
| performers + doors + room + status | 1717 |
| name + performers + date + start + doors + end + venue_name + room + ticket_url + info_url + price + age_policy + status | 894 |
| doors + end + room + ticket_url + price + age_policy + status | 640 |
| doors + end + room + price + age_policy + status | 488 |
| performers + doors + end + room + age_policy + status | 469 |
| doors + end + price + age_policy + status | 468 |
| room + status | 424 |
| end + status | 423 |
| doors + end + room + ticket_url + info_url + price + age_policy + status | 413 |
| doors + end + room + age_policy + status | 380 |
| doors + room + age_policy + status | 305 |
| name + performers + doors + end + room + ticket_url + price + age_policy + status | 298 |
| name + doors + end + room + ticket_url + price + age_policy + status | 293 |
| doors + end + room + ticket_url + info_url + age_policy + status | 275 |

## Map fit

| fit_class | events |
|---|---|
| fit | 3035 |
| likely_fit | 3164 |
| borderline | 1196 |
| unlikely_fit | 4878 |
| out | 3030 |

Out / unlikely_fit by category:

| fit_category | events |
|---|---|
| other | 3106 |
| DJ non-vinyl | 1052 |
| comedy | 964 |
| class/workshop | 897 |
| social/networking | 685 |
| theatre | 479 |
| talk/screening | 373 |
| exhibition/tour | 96 |
| market | 94 |
| grey area | 66 |
| fitness | 47 |
| musical | 40 |
| trivia | 9 |

## Displayable and why not

| why | events |
|---|---|
| displayable | 4740 |
| fit | 1581 |
| missing fields | 1442 |
| missing fields + fit | 7540 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 14024 | 4703 | 1556 | 1391 | 6374 |
| parent_series | 883 | 0 | 0 | 0 | 883 |
| listing_only | 244 | 0 | 2 | 29 | 213 |
| parent_festival | 152 | 37 | 23 | 22 | 70 |

Fit class by event kind:

| event_kind | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| listing_only | 36 | 16 | 13 | 131 | 48 |
| parent_festival | 6 | 19 | 41 | 41 | 45 |
| parent_series | 0 | 0 | 0 | 0 | 883 |
| performance | 1154 | 3000 | 3110 | 2858 | 3902 |

### By source mix

| multi | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| single-source | 10410 | 2254 | 986 | 1200 | 5970 |
| multi-source | 4893 | 2486 | 595 | 242 | 1570 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 298 | 1777 | 956 | 1078 | 784 |
| single-source | 898 | 1258 | 2208 | 1952 | 4094 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| eventbrite_api | 3762 | 84 | 126 | 63 | 3489 |
| venue_site | 2001 | 1475 | 108 | 222 | 196 |
| donyc | 1903 | 908 | 669 | 123 | 203 |
| allevents | 1793 | 502 | 125 | 179 | 987 |
| eventbrite | 1761 | 36 | 320 | 33 | 1372 |
| nycjazzrecord | 1017 | 788 | 11 | 202 | 16 |
| songkick | 789 | 349 | 32 | 349 | 59 |
| dice | 594 | 313 | 104 | 34 | 143 |
| resident_advisor | 237 | 115 | 44 | 51 | 27 |
| ohmyrockness | 152 | 98 | 25 | 26 | 3 |
| brooklynpaper_events | 107 | 21 | 9 | 13 | 64 |
| clubfreetime | 106 | 0 | 0 | 77 | 29 |
| nycnoise | 98 | 39 | 5 | 47 | 7 |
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
| allevents | 166 | 422 | 259 | 298 | 648 |
| amny_events | 8 | 1 | 1 | 5 | 28 |
| brooklynpaper_events | 8 | 21 | 13 | 4 | 61 |
| classicalvoice | 0 | 5 | 1 | 0 | 0 |
| clubfreetime | 19 | 20 | 57 | 0 | 10 |
| dice | 36 | 169 | 179 | 62 | 148 |
| donyc | 383 | 523 | 514 | 28 | 455 |
| eventbrite | 101 | 31 | 38 | 872 | 719 |
| eventbrite_api | 265 | 122 | 25 | 1627 | 1723 |
| humanitix_events | 1 | 0 | 1 | 0 | 4 |
| jambase | 0 | 9 | 4 | 0 | 0 |
| nyc_permitted_events | 0 | 8 | 0 | 0 | 0 |
| nycgovparks_events | 0 | 0 | 0 | 2 | 1 |
| nycjazzrecord | 24 | 627 | 363 | 2 | 1 |
| nycnoise | 2 | 29 | 58 | 6 | 3 |
| ohmyrockness | 14 | 22 | 103 | 12 | 1 |
| partiful | 0 | 0 | 1 | 0 | 3 |
| resident_advisor | 2 | 1 | 167 | 53 | 14 |
| salsavida | 11 | 0 | 4 | 1 | 1 |
| songkick | 62 | 262 | 449 | 4 | 12 |
| venue_site | 94 | 763 | 927 | 54 | 163 |

### By borough (dedupe stage; known to be unreliable outside NYC)

| borough | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| Manhattan | 9431 | 3795 | 1036 | 946 | 3654 |
| Brooklyn | 3287 | 850 | 435 | 363 | 1639 |
| Queens | 1457 | 90 | 96 | 92 | 1179 |
| unknown | 899 | 1 | 4 | 7 | 887 |
| Bronx | 139 | 2 | 4 | 29 | 104 |
| Staten Island | 90 | 2 | 6 | 5 | 77 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W53 | 2597 | 568 | 361 | 196 | 1472 |
| W02 | 2134 | 755 | 252 | 293 | 834 |
| W01 | 1845 | 621 | 223 | 177 | 824 |
| W03 | 1800 | 653 | 168 | 202 | 777 |
| W04 | 1599 | 605 | 161 | 170 | 663 |
| W06 | 1099 | 387 | 97 | 102 | 513 |
| W05 | 1084 | 379 | 105 | 99 | 501 |
| W07 | 1010 | 360 | 90 | 88 | 472 |
| W08 | 966 | 331 | 102 | 88 | 445 |
| no date | 883 | 0 | 0 | 0 | 883 |
| W52 | 286 | 81 | 22 | 27 | 156 |
