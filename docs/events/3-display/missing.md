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
| none | 6286 |
| performers | 5670 |
| name + performers + date + venue_name | 916 |
| name + performers | 713 |
| name | 504 |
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
| fit | 3057 |
| likely_fit | 3192 |
| borderline | 1147 |
| unlikely_fit | 4877 |
| out | 3030 |

Out / unlikely_fit by category:

| fit_category | events |
|---|---|
| other | 3106 |
| DJ non-vinyl | 1051 |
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
| displayable | 4771 |
| fit | 1553 |
| missing fields | 1459 |
| missing fields + fit | 7520 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 14024 | 4734 | 1528 | 1408 | 6354 |
| parent_series | 883 | 0 | 0 | 0 | 883 |
| listing_only | 244 | 0 | 2 | 29 | 213 |
| parent_festival | 152 | 37 | 23 | 22 | 70 |

Fit class by event kind:

| event_kind | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| listing_only | 36 | 16 | 13 | 131 | 48 |
| parent_festival | 6 | 19 | 41 | 41 | 45 |
| parent_series | 0 | 0 | 0 | 0 | 883 |
| performance | 1105 | 3022 | 3138 | 2858 | 3901 |

### By source mix

| multi | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| single-source | 10410 | 2263 | 977 | 1210 | 5960 |
| multi-source | 4893 | 2508 | 576 | 249 | 1560 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 270 | 1796 | 966 | 1078 | 783 |
| single-source | 877 | 1261 | 2226 | 1952 | 4094 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| eventbrite_api | 3762 | 84 | 126 | 63 | 3489 |
| venue_site | 2001 | 1477 | 106 | 222 | 196 |
| donyc | 1903 | 916 | 661 | 128 | 198 |
| allevents | 1793 | 509 | 118 | 179 | 987 |
| eventbrite | 1761 | 37 | 319 | 35 | 1370 |
| nycjazzrecord | 1017 | 798 | 4 | 208 | 7 |
| songkick | 789 | 351 | 30 | 351 | 57 |
| dice | 594 | 313 | 104 | 34 | 143 |
| resident_advisor | 237 | 115 | 44 | 51 | 27 |
| ohmyrockness | 152 | 98 | 25 | 28 | 1 |
| brooklynpaper_events | 107 | 22 | 8 | 13 | 64 |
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
| allevents | 159 | 426 | 262 | 298 | 648 |
| amny_events | 8 | 1 | 1 | 5 | 28 |
| brooklynpaper_events | 7 | 22 | 13 | 4 | 61 |
| classicalvoice | 0 | 5 | 1 | 0 | 0 |
| clubfreetime | 19 | 20 | 57 | 0 | 10 |
| dice | 36 | 169 | 179 | 62 | 148 |
| donyc | 371 | 530 | 520 | 28 | 454 |
| eventbrite | 98 | 32 | 40 | 872 | 719 |
| eventbrite_api | 265 | 122 | 25 | 1627 | 1723 |
| humanitix_events | 1 | 0 | 1 | 0 | 4 |
| jambase | 0 | 9 | 4 | 0 | 0 |
| nyc_permitted_events | 0 | 8 | 0 | 0 | 0 |
| nycgovparks_events | 0 | 0 | 0 | 2 | 1 |
| nycjazzrecord | 8 | 634 | 372 | 2 | 1 |
| nycnoise | 2 | 29 | 58 | 6 | 3 |
| ohmyrockness | 12 | 22 | 105 | 12 | 1 |
| partiful | 0 | 0 | 1 | 0 | 3 |
| resident_advisor | 2 | 1 | 167 | 53 | 14 |
| salsavida | 11 | 0 | 4 | 1 | 1 |
| songkick | 58 | 262 | 453 | 4 | 12 |
| venue_site | 90 | 765 | 929 | 54 | 163 |

### By borough (dedupe stage; known to be unreliable outside NYC)

| borough | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| Manhattan | 9431 | 3816 | 1017 | 957 | 3641 |
| Brooklyn | 3287 | 860 | 426 | 368 | 1633 |
| Queens | 1457 | 90 | 96 | 93 | 1178 |
| unknown | 899 | 1 | 4 | 7 | 887 |
| Bronx | 139 | 2 | 4 | 29 | 104 |
| Staten Island | 90 | 2 | 6 | 5 | 77 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W53 | 2597 | 574 | 355 | 196 | 1472 |
| W02 | 2134 | 765 | 243 | 299 | 827 |
| W01 | 1845 | 624 | 220 | 180 | 821 |
| W03 | 1800 | 658 | 164 | 207 | 771 |
| W04 | 1599 | 608 | 159 | 171 | 661 |
| W06 | 1099 | 388 | 96 | 104 | 511 |
| W05 | 1084 | 381 | 103 | 99 | 501 |
| W07 | 1010 | 361 | 89 | 88 | 472 |
| W08 | 966 | 331 | 102 | 88 | 445 |
| no date | 883 | 0 | 0 | 0 | 883 |
| W52 | 286 | 81 | 22 | 27 | 156 |
