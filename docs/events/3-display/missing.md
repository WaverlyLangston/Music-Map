# Event display — missing data and map fit

Generated from `data/eventdisplay/event_display.parquet` (15,456 events). Shown = displayed at or above the field threshold; hidden = a value is stored but below threshold; missing = no candidate value from any source.

## Field coverage

| field | shown | hidden (stored) | missing | shown % |
|---|---|---|---|---|
| name | 12794 | 1765 | 897 | 82.8% |
| performers | 7186 | 681 | 7589 | 46.5% |
| date | 14444 | 118 | 894 | 93.5% |
| start | 13916 | 222 | 1318 | 90.0% |
| doors | 2528 | 12 | 12916 | 16.4% |
| end | 5961 | 3333 | 6162 | 38.6% |
| venue_name | 13390 | 1016 | 1050 | 86.6% |
| room | 1704 | 0 | 13752 | 11.0% |
| ticket_url | 10645 | 1710 | 3101 | 68.9% |
| info_url | 12866 | 1092 | 1498 | 83.2% |
| price | 9999 | 47 | 5410 | 64.7% |
| age_policy | 4682 | 402 | 10372 | 30.3% |
| status | 414 | 46 | 14996 | 2.7% |

## Events by combination of missing display-rule fields (date, venue, name, performers)

| req_missing | events |
|---|---|
| none | 6442 |
| performers | 5669 |
| name + performers + date + venue_name | 927 |
| name + performers | 699 |
| name | 498 |
| name + performers + venue_name | 454 |
| performers + venue_name | 448 |
| venue_name | 191 |
| date | 68 |
| name + venue_name | 43 |
| name + performers + date | 7 |
| name + date | 4 |
| performers + date | 3 |
| performers + date + venue_name | 2 |
| date + venue_name | 1 |

## Most common combinations of all missing fields

| all_missing | events |
|---|---|
| performers + doors + room + age_policy + status | 2049 |
| performers + doors + room + status | 1716 |
| name + performers + date + start + doors + end + venue_name + room + ticket_url + info_url + price + age_policy + status | 905 |
| doors + end + room + ticket_url + price + age_policy + status | 639 |
| doors + end + room + price + age_policy + status | 621 |
| performers + doors + end + room + age_policy + status | 467 |
| doors + end + price + age_policy + status | 460 |
| room + status | 424 |
| end + status | 418 |
| doors + end + room + ticket_url + info_url + price + age_policy + status | 413 |
| doors + end + room + age_policy + status | 395 |
| doors + room + age_policy + status | 304 |
| name + performers + doors + end + room + ticket_url + price + age_policy + status | 294 |
| name + doors + end + room + ticket_url + price + age_policy + status | 284 |
| doors + end + room + ticket_url + info_url + age_policy + status | 275 |

## Map fit

| fit_class | events |
|---|---|
| fit | 2914 |
| likely_fit | 3363 |
| borderline | 1172 |
| unlikely_fit | 4974 |
| out | 3033 |

Out / unlikely_fit by category:

| fit_category | events |
|---|---|
| other | 3197 |
| DJ non-vinyl | 1051 |
| comedy | 967 |
| class/workshop | 897 |
| social/networking | 688 |
| theatre | 482 |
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
| displayable | 4804 |
| fit | 1675 |
| missing fields | 1450 |
| missing fields + fit | 7527 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 14167 | 4766 | 1650 | 1400 | 6351 |
| parent_series | 894 | 0 | 0 | 0 | 894 |
| listing_only | 243 | 0 | 2 | 28 | 213 |
| parent_festival | 152 | 38 | 23 | 22 | 69 |

Fit class by event kind:

| event_kind | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| listing_only | 36 | 15 | 13 | 131 | 48 |
| parent_festival | 6 | 19 | 42 | 41 | 44 |
| parent_series | 0 | 0 | 0 | 0 | 894 |
| performance | 1130 | 2880 | 3308 | 2861 | 3988 |

### By source mix

| multi | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| single-source | 10149 | 1919 | 1071 | 1196 | 5963 |
| multi-source | 5307 | 2885 | 604 | 254 | 1564 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 282 | 1960 | 1188 | 1078 | 799 |
| single-source | 890 | 954 | 2175 | 1955 | 4175 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| eventbrite_api | 3766 | 88 | 126 | 63 | 3489 |
| donyc | 1897 | 919 | 662 | 120 | 196 |
| allevents | 1793 | 503 | 127 | 183 | 980 |
| eventbrite | 1761 | 37 | 319 | 35 | 1370 |
| venue_site | 1622 | 1092 | 116 | 221 | 193 |
| nycjazzrecord | 1013 | 793 | 5 | 208 | 7 |
| songkick | 789 | 355 | 31 | 347 | 56 |
| dice | 594 | 313 | 104 | 34 | 143 |
| ticketweb_events | 526 | 417 | 99 | 0 | 10 |
| resident_advisor | 237 | 115 | 43 | 51 | 28 |
| ohmyrockness | 153 | 99 | 25 | 28 | 1 |
| brooklynpaper_events | 107 | 22 | 10 | 13 | 62 |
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
| allevents | 160 | 413 | 274 | 298 | 648 |
| amny_events | 8 | 1 | 1 | 5 | 28 |
| brooklynpaper_events | 7 | 22 | 13 | 4 | 61 |
| classicalvoice | 0 | 5 | 1 | 0 | 0 |
| clubfreetime | 19 | 20 | 57 | 0 | 10 |
| dice | 36 | 169 | 179 | 62 | 148 |
| donyc | 370 | 526 | 519 | 28 | 454 |
| eventbrite | 98 | 32 | 40 | 872 | 719 |
| eventbrite_api | 265 | 126 | 25 | 1627 | 1723 |
| humanitix_events | 1 | 0 | 1 | 0 | 4 |
| jambase | 0 | 9 | 4 | 0 | 0 |
| nyc_permitted_events | 0 | 8 | 0 | 0 | 0 |
| nycgovparks_events | 0 | 0 | 0 | 2 | 1 |
| nycjazzrecord | 8 | 632 | 370 | 2 | 1 |
| nycnoise | 2 | 29 | 58 | 6 | 3 |
| ohmyrockness | 12 | 24 | 104 | 12 | 1 |
| partiful | 0 | 0 | 1 | 0 | 3 |
| resident_advisor | 2 | 0 | 168 | 53 | 14 |
| salsavida | 11 | 0 | 4 | 1 | 1 |
| songkick | 58 | 265 | 451 | 4 | 11 |
| ticketweb_events | 29 | 171 | 247 | 3 | 76 |
| venue_site | 86 | 462 | 846 | 54 | 174 |

### By borough (dedupe stage; known to be unreliable outside NYC)

| borough | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| Manhattan | 9480 | 3812 | 1082 | 949 | 3637 |
| Brooklyn | 3380 | 897 | 483 | 367 | 1633 |
| Queens | 1457 | 90 | 96 | 93 | 1178 |
| unknown | 910 | 1 | 4 | 7 | 898 |
| Bronx | 139 | 2 | 4 | 29 | 104 |
| Staten Island | 90 | 2 | 6 | 5 | 77 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W53 | 2619 | 578 | 371 | 195 | 1475 |
| W02 | 2152 | 766 | 264 | 297 | 825 |
| W01 | 1864 | 624 | 242 | 178 | 820 |
| W03 | 1817 | 663 | 178 | 205 | 771 |
| W04 | 1615 | 607 | 176 | 172 | 660 |
| W06 | 1116 | 395 | 107 | 105 | 509 |
| W05 | 1095 | 387 | 110 | 97 | 501 |
| W07 | 1024 | 367 | 98 | 88 | 471 |
| W08 | 973 | 336 | 107 | 85 | 445 |
| no date | 894 | 0 | 0 | 0 | 894 |
| W52 | 287 | 81 | 22 | 28 | 156 |
