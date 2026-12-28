# Event display — missing data and map fit

Generated from `data/eventdisplay/event_display.parquet` (15,306 events). Shown = displayed at or above the field threshold; hidden = a value is stored but below threshold; missing = no candidate value from any source.

## Field coverage

| field | shown | hidden (stored) | missing | shown % |
|---|---|---|---|---|
| name | 12638 | 1782 | 886 | 82.6% |
| performers | 7030 | 677 | 7599 | 45.9% |
| date | 14268 | 155 | 883 | 93.2% |
| start | 13775 | 222 | 1309 | 90.0% |
| doors | 2527 | 12 | 12767 | 16.5% |
| end | 5957 | 3300 | 6049 | 38.9% |
| venue_name | 13252 | 1015 | 1039 | 86.6% |
| room | 1704 | 0 | 13602 | 11.1% |
| ticket_url | 10487 | 1721 | 3098 | 68.5% |
| info_url | 12722 | 1093 | 1491 | 83.1% |
| price | 9999 | 46 | 5261 | 65.3% |
| age_policy | 4682 | 402 | 10222 | 30.6% |
| status | 387 | 46 | 14873 | 2.5% |

## Events by combination of missing display-rule fields (date, venue, name, performers)

| req_missing | events |
|---|---|
| none | 6257 |
| performers | 5669 |
| name + performers + date + venue_name | 916 |
| name + performers | 715 |
| name | 494 |
| name + performers + venue_name | 455 |
| performers + venue_name | 448 |
| venue_name | 187 |
| date | 92 |
| name + venue_name | 43 |
| name + date | 13 |
| name + performers + date | 7 |
| performers + date | 5 |
| date + venue_name | 3 |
| performers + date + venue_name | 2 |

## Most common combinations of all missing fields

| all_missing | events |
|---|---|
| performers + doors + room + age_policy + status | 2053 |
| performers + doors + room + status | 1707 |
| name + performers + date + start + doors + end + venue_name + room + ticket_url + info_url + price + age_policy + status | 894 |
| doors + end + room + ticket_url + price + age_policy + status | 634 |
| doors + end + room + price + age_policy + status | 488 |
| performers + doors + end + room + age_policy + status | 461 |
| doors + end + price + age_policy + status | 460 |
| room + status | 424 |
| end + status | 421 |
| doors + end + room + ticket_url + info_url + price + age_policy + status | 413 |
| doors + end + room + age_policy + status | 380 |
| doors + room + age_policy + status | 305 |
| name + performers + doors + end + room + ticket_url + price + age_policy + status | 298 |
| name + doors + end + room + ticket_url + price + age_policy + status | 288 |
| doors + end + room + ticket_url + info_url + age_policy + status | 275 |

## Map fit

| fit_class | events |
|---|---|
| fit | 3037 |
| likely_fit | 3162 |
| borderline | 1199 |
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
| displayable | 4716 |
| fit | 1579 |
| missing fields | 1466 |
| missing fields + fit | 7545 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 14027 | 4681 | 1553 | 1413 | 6380 |
| parent_series | 883 | 0 | 0 | 0 | 883 |
| listing_only | 244 | 0 | 3 | 29 | 212 |
| parent_festival | 152 | 35 | 23 | 24 | 70 |

Fit class by event kind:

| event_kind | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| listing_only | 36 | 16 | 13 | 131 | 48 |
| parent_festival | 6 | 19 | 41 | 41 | 45 |
| parent_series | 0 | 0 | 0 | 0 | 883 |
| performance | 1157 | 3002 | 3108 | 2858 | 3902 |

### By source mix

| multi | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| single-source | 10427 | 2258 | 983 | 1207 | 5979 |
| multi-source | 4879 | 2458 | 596 | 259 | 1566 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 299 | 1764 | 959 | 1074 | 783 |
| single-source | 900 | 1273 | 2203 | 1956 | 4095 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| eventbrite_api | 3767 | 87 | 127 | 63 | 3490 |
| venue_site | 2017 | 1481 | 112 | 228 | 196 |
| donyc | 1890 | 897 | 661 | 124 | 208 |
| allevents | 1793 | 495 | 126 | 184 | 988 |
| eventbrite | 1761 | 37 | 321 | 33 | 1370 |
| nycjazzrecord | 1010 | 772 | 11 | 211 | 16 |
| songkick | 789 | 347 | 31 | 352 | 59 |
| dice | 594 | 313 | 104 | 34 | 143 |
| resident_advisor | 237 | 115 | 44 | 51 | 27 |
| ohmyrockness | 153 | 99 | 25 | 26 | 3 |
| brooklynpaper_events | 107 | 21 | 9 | 13 | 64 |
| clubfreetime | 106 | 0 | 0 | 77 | 29 |
| nycnoise | 98 | 39 | 5 | 47 | 7 |
| amny_events | 43 | 0 | 2 | 2 | 39 |
| salsavida | 17 | 0 | 0 | 4 | 13 |
| jambase | 14 | 12 | 0 | 2 | 0 |
| nyc_permitted_events | 8 | 0 | 0 | 8 | 0 |
| classicalvoice | 6 | 0 | 0 | 6 | 0 |
| humanitix_events | 6 | 0 | 1 | 1 | 4 |
| partiful | 4 | 1 | 0 | 0 | 3 |
| nycgovparks_events | 3 | 0 | 0 | 0 | 3 |

Fit class by first source:

| first_source | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| allevents | 168 | 419 | 260 | 299 | 647 |
| amny_events | 8 | 1 | 1 | 5 | 28 |
| brooklynpaper_events | 8 | 21 | 13 | 4 | 61 |
| classicalvoice | 0 | 5 | 1 | 0 | 0 |
| clubfreetime | 19 | 20 | 57 | 0 | 10 |
| dice | 36 | 169 | 179 | 62 | 148 |
| donyc | 381 | 517 | 509 | 28 | 455 |
| eventbrite | 102 | 31 | 39 | 870 | 719 |
| eventbrite_api | 265 | 126 | 25 | 1628 | 1723 |
| humanitix_events | 1 | 0 | 1 | 0 | 4 |
| jambase | 0 | 10 | 4 | 0 | 0 |
| nyc_permitted_events | 0 | 8 | 0 | 0 | 0 |
| nycgovparks_events | 0 | 0 | 0 | 2 | 1 |
| nycjazzrecord | 24 | 622 | 361 | 2 | 1 |
| nycnoise | 2 | 29 | 58 | 6 | 3 |
| ohmyrockness | 14 | 23 | 103 | 12 | 1 |
| partiful | 0 | 0 | 1 | 0 | 3 |
| resident_advisor | 2 | 1 | 167 | 53 | 14 |
| salsavida | 11 | 0 | 4 | 1 | 1 |
| songkick | 62 | 259 | 452 | 4 | 12 |
| venue_site | 96 | 776 | 927 | 54 | 164 |

### By borough (dedupe stage; known to be unreliable outside NYC)

| borough | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| Manhattan | 9434 | 3771 | 1035 | 970 | 3658 |
| Brooklyn | 3287 | 850 | 434 | 363 | 1640 |
| Queens | 1457 | 90 | 96 | 92 | 1179 |
| unknown | 899 | 1 | 4 | 7 | 887 |
| Bronx | 139 | 2 | 4 | 29 | 104 |
| Staten Island | 90 | 2 | 6 | 5 | 77 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W53 | 2598 | 564 | 364 | 197 | 1473 |
| W02 | 2134 | 750 | 251 | 298 | 835 |
| W01 | 1847 | 621 | 221 | 179 | 826 |
| W03 | 1800 | 652 | 168 | 203 | 777 |
| W04 | 1599 | 593 | 161 | 182 | 663 |
| W06 | 1099 | 387 | 97 | 102 | 513 |
| W05 | 1084 | 377 | 103 | 102 | 502 |
| W07 | 1010 | 360 | 90 | 88 | 472 |
| W08 | 966 | 331 | 102 | 88 | 445 |
| no date | 883 | 0 | 0 | 0 | 883 |
| W52 | 286 | 81 | 22 | 27 | 156 |
