# Event display — missing data and map fit

Generated from `data/eventdisplay/event_display.parquet` (15,499 events). Shown = displayed at or above the field threshold; hidden = a value is stored but below threshold; missing = no candidate value from any source.

## Field coverage

| field | shown | hidden (stored) | missing | shown % |
|---|---|---|---|---|
| name | 12842 | 1757 | 900 | 82.9% |
| performers | 7201 | 683 | 7615 | 46.5% |
| date | 14484 | 118 | 897 | 93.5% |
| start | 13959 | 218 | 1322 | 90.1% |
| doors | 2559 | 12 | 12928 | 16.5% |
| end | 5959 | 3334 | 6206 | 38.4% |
| venue_name | 13429 | 1017 | 1053 | 86.6% |
| room | 1706 | 0 | 13793 | 11.0% |
| ticket_url | 10675 | 1712 | 3112 | 68.9% |
| info_url | 12903 | 1093 | 1503 | 83.3% |
| price | 10037 | 44 | 5418 | 64.8% |
| age_policy | 4726 | 393 | 10380 | 30.5% |
| status | 424 | 46 | 15029 | 2.7% |

## Events by combination of missing display-rule fields (date, venue, name, performers)

| req_missing | events |
|---|---|
| none | 6464 |
| performers | 5694 |
| name + performers + date + venue_name | 930 |
| name + performers | 698 |
| name | 491 |
| name + performers + venue_name | 455 |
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
| performers + doors + room + age_policy + status | 2047 |
| performers + doors + room + status | 1708 |
| name + performers + date + start + doors + end + venue_name + room + ticket_url + info_url + price + age_policy + status | 908 |
| doors + end + room + ticket_url + price + age_policy + status | 641 |
| doors + end + room + price + age_policy + status | 620 |
| performers + doors + end + room + age_policy + status | 470 |
| doors + end + price + age_policy + status | 460 |
| room + status | 431 |
| end + status | 415 |
| doors + end + room + ticket_url + info_url + price + age_policy + status | 414 |
| doors + end + room + age_policy + status | 398 |
| doors + room + age_policy + status | 302 |
| name + performers + doors + end + room + ticket_url + price + age_policy + status | 293 |
| name + doors + end + room + ticket_url + price + age_policy + status | 278 |
| doors + end + room + ticket_url + info_url + age_policy + status | 275 |

## Map fit

| fit_class | events |
|---|---|
| fit | 3087 |
| likely_fit | 3244 |
| borderline | 1133 |
| unlikely_fit | 4436 |
| out | 3599 |

Out / unlikely_fit by category:

| fit_category | events |
|---|---|
| other | 3250 |
| DJ non-vinyl | 1066 |
| comedy | 913 |
| class/workshop | 884 |
| social/networking | 683 |
| theatre | 544 |
| talk/screening | 371 |
| exhibition/tour | 96 |
| market | 94 |
| fitness | 47 |
| musical | 40 |
| grey area | 21 |
| dueling pianos | 9 |
| trivia | 9 |
| karaoke | 8 |

## Displayable and why not

| why | events |
|---|---|
| displayable | 4858 |
| fit | 1644 |
| missing fields | 1443 |
| missing fields + fit | 7554 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 14207 | 4822 | 1619 | 1390 | 6376 |
| parent_series | 897 | 0 | 0 | 0 | 897 |
| listing_only | 243 | 0 | 2 | 28 | 213 |
| parent_festival | 152 | 36 | 23 | 25 | 68 |

Fit class by event kind:

| event_kind | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| listing_only | 35 | 15 | 13 | 131 | 49 |
| parent_festival | 5 | 19 | 43 | 42 | 43 |
| parent_series | 0 | 0 | 0 | 0 | 897 |
| performance | 1093 | 3053 | 3188 | 3426 | 3447 |

### By source mix

| multi | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| single-source | 10180 | 1943 | 1058 | 1189 | 5990 |
| multi-source | 5319 | 2915 | 586 | 254 | 1564 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 273 | 2116 | 1061 | 1079 | 790 |
| single-source | 860 | 971 | 2183 | 2520 | 3646 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| eventbrite_api | 3767 | 87 | 126 | 63 | 3491 |
| donyc | 1894 | 921 | 663 | 118 | 192 |
| allevents | 1793 | 507 | 122 | 183 | 981 |
| eventbrite | 1761 | 39 | 320 | 35 | 1367 |
| venue_site | 1666 | 1121 | 105 | 224 | 216 |
| nycjazzrecord | 1013 | 792 | 4 | 191 | 26 |
| songkick | 791 | 363 | 29 | 343 | 56 |
| dice | 594 | 313 | 104 | 35 | 142 |
| ticketweb_events | 524 | 426 | 88 | 0 | 10 |
| resident_advisor | 236 | 117 | 40 | 52 | 27 |
| ohmyrockness | 152 | 99 | 25 | 27 | 1 |
| brooklynpaper_events | 107 | 22 | 10 | 13 | 62 |
| clubfreetime | 106 | 0 | 0 | 88 | 18 |
| nycnoise | 98 | 39 | 5 | 48 | 6 |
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
| allevents | 162 | 430 | 260 | 300 | 641 |
| amny_events | 8 | 1 | 1 | 5 | 28 |
| brooklynpaper_events | 6 | 22 | 13 | 4 | 62 |
| classicalvoice | 0 | 5 | 1 | 0 | 0 |
| clubfreetime | 8 | 20 | 68 | 0 | 10 |
| dice | 37 | 170 | 179 | 62 | 146 |
| donyc | 369 | 524 | 521 | 28 | 452 |
| eventbrite | 94 | 31 | 43 | 871 | 722 |
| eventbrite_api | 234 | 129 | 22 | 2159 | 1223 |
| humanitix_events | 1 | 0 | 1 | 0 | 4 |
| jambase | 0 | 9 | 4 | 0 | 0 |
| nyc_permitted_events | 0 | 8 | 0 | 0 | 0 |
| nycgovparks_events | 0 | 0 | 0 | 2 | 1 |
| nycjazzrecord | 27 | 632 | 352 | 2 | 0 |
| nycnoise | 1 | 29 | 59 | 6 | 3 |
| ohmyrockness | 12 | 23 | 104 | 12 | 1 |
| partiful | 0 | 0 | 1 | 0 | 3 |
| resident_advisor | 2 | 0 | 170 | 53 | 11 |
| salsavida | 11 | 0 | 4 | 1 | 1 |
| songkick | 58 | 274 | 448 | 6 | 5 |
| ticketweb_events | 28 | 307 | 120 | 1 | 68 |
| venue_site | 75 | 473 | 873 | 87 | 158 |

### By borough (dedupe stage; known to be unreliable outside NYC)

| borough | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| Manhattan | 9505 | 3859 | 1048 | 939 | 3659 |
| Brooklyn | 3393 | 902 | 485 | 371 | 1635 |
| Queens | 1459 | 92 | 97 | 92 | 1178 |
| unknown | 913 | 1 | 4 | 7 | 901 |
| Bronx | 139 | 2 | 4 | 29 | 104 |
| Staten Island | 90 | 2 | 6 | 5 | 77 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W53 | 2631 | 596 | 364 | 195 | 1476 |
| W02 | 2156 | 776 | 256 | 291 | 833 |
| W01 | 1872 | 630 | 237 | 180 | 825 |
| W03 | 1821 | 669 | 175 | 205 | 772 |
| W04 | 1618 | 617 | 169 | 169 | 663 |
| W06 | 1117 | 396 | 106 | 105 | 510 |
| W05 | 1099 | 389 | 110 | 96 | 504 |
| W07 | 1027 | 368 | 97 | 88 | 474 |
| W08 | 974 | 336 | 108 | 85 | 445 |
| no date | 897 | 0 | 0 | 0 | 897 |
| W52 | 287 | 81 | 22 | 29 | 155 |
