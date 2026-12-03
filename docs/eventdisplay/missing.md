# Event display — missing data and map fit

Generated from `data/eventdisplay/event_display.parquet` (6,956 events). Shown = displayed at or above the field threshold; hidden = a value is stored but below threshold; missing = no candidate value from any source.

## Field coverage

| field | shown | hidden (stored) | missing | shown % |
|---|---|---|---|---|
| name | 4517 | 2120 | 319 | 64.9% |
| performers | 3727 | 538 | 2691 | 53.6% |
| date | 6582 | 58 | 316 | 94.6% |
| start | 4896 | 1555 | 505 | 70.4% |
| doors | 763 | 2 | 6191 | 11.0% |
| end | 1713 | 2157 | 3086 | 24.6% |
| venue_name | 5990 | 592 | 374 | 86.1% |
| room | 0 | 0 | 6956 | 0.0% |
| ticket_url | 3483 | 1698 | 1775 | 50.1% |
| info_url | 5410 | 682 | 864 | 77.8% |
| price | 2158 | 1633 | 3165 | 31.0% |
| age_policy | 977 | 849 | 5130 | 14.0% |
| status | 121 | 19 | 6816 | 1.7% |

## Events by combination of missing display-rule fields (date, venue, name, performers)

| req_missing | events |
|---|---|
| none | 2708 |
| performers | 1540 |
| name + performers | 865 |
| name | 827 |
| name + performers + venue_name | 391 |
| name + performers + date + venue_name | 324 |
| venue_name | 123 |
| performers + venue_name | 103 |
| date | 41 |
| name + venue_name | 25 |
| name + performers + date | 4 |
| name + date | 3 |
| performers + date | 2 |

## Most common combinations of all missing fields

| all_missing | events |
|---|---|
| name + performers + start + doors + end + room + ticket_url + price + age_policy + status | 702 |
| performers + doors + room + age_policy + status | 566 |
| doors + end + room + price + age_policy + status | 505 |
| name + doors + end + room + ticket_url + price + age_policy + status | 498 |
| doors + end + room + ticket_url + price + age_policy + status | 488 |
| start + doors + end + room + ticket_url + info_url + price + age_policy + status | 412 |
| name + performers + date + start + doors + end + venue_name + room + ticket_url + info_url + price + age_policy + status | 317 |
| room + age_policy + status | 209 |
| name + performers + doors + end + venue_name + room + ticket_url + price + age_policy + status | 200 |
| doors + room + age_policy + status | 175 |
| performers + room + age_policy + status | 162 |
| name + performers + start + doors + end + venue_name + room + ticket_url + price + age_policy + status | 122 |
| doors + end + room + info_url + price + status | 105 |
| performers + doors + end + room + ticket_url + price + age_policy + status | 97 |
| performers + doors + room + status | 95 |

## Map fit

| fit_class | events |
|---|---|
| fit | 1430 |
| likely_fit | 771 |
| borderline | 1442 |
| unlikely_fit | 2369 |
| out | 944 |

Out / unlikely_fit by category:

| fit_category | events |
|---|---|
| other | 1808 |
| DJ non-vinyl | 503 |
| outside NYC | 201 |
| comedy | 200 |
| class/workshop | 171 |
| theatre | 110 |
| market | 67 |
| social/networking | 66 |
| talk/screening | 65 |
| musical | 41 |
| exhibition/tour | 29 |
| fitness | 28 |
| karaoke | 15 |
| trivia | 8 |
| dueling pianos | 1 |

## Displayable and why not

| why | events |
|---|---|
| displayable | 1332 |
| fit | 1376 |
| missing fields | 869 |
| missing fields + fit | 3379 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 6417 | 1330 | 1354 | 850 | 2883 |
| parent_series | 316 | 0 | 0 | 0 | 316 |
| listing_only | 143 | 0 | 3 | 7 | 133 |
| parent_festival | 80 | 2 | 19 | 12 | 47 |

Fit class by event kind:

| event_kind | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| listing_only | 45 | 0 | 7 | 44 | 47 |
| parent_festival | 9 | 13 | 1 | 24 | 33 |
| parent_series | 0 | 0 | 0 | 0 | 316 |
| performance | 1388 | 1417 | 763 | 876 | 1973 |

### By source mix

| multi | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| single-source | 5136 | 589 | 965 | 597 | 2985 |
| multi-source | 1820 | 743 | 411 | 272 | 394 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 305 | 813 | 202 | 229 | 271 |
| single-source | 1137 | 617 | 569 | 715 | 2098 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| donyc | 1680 | 505 | 660 | 178 | 337 |
| allevents | 1372 | 145 | 134 | 156 | 937 |
| dice | 646 | 142 | 213 | 49 | 242 |
| nycjazzrecord | 630 | 430 | 2 | 186 | 12 |
| eventbrite_api | 566 | 1 | 11 | 3 | 551 |
| songkick | 502 | 0 | 0 | 106 | 396 |
| eventbrite | 433 | 4 | 126 | 13 | 290 |
| resident_advisor | 258 | 1 | 150 | 1 | 106 |
| clubfreetime | 206 | 1 | 0 | 113 | 92 |
| ohmyrockness | 144 | 42 | 64 | 9 | 29 |
| nycnoise | 135 | 56 | 16 | 45 | 18 |
| salsavida | 16 | 0 | 0 | 1 | 15 |
| brooklynpaper_events | 15 | 0 | 0 | 3 | 12 |
| amny_events | 12 | 0 | 0 | 0 | 12 |
| jambase | 8 | 5 | 0 | 2 | 1 |
| humanitix_events | 6 | 0 | 0 | 1 | 5 |
| partiful | 6 | 0 | 0 | 0 | 6 |
| classicalvoice | 3 | 0 | 0 | 3 | 0 |
| humanitix | 2 | 0 | 0 | 0 | 2 |

Fit class by first source:

| first_source | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| allevents | 228 | 182 | 119 | 146 | 697 |
| amny_events | 2 | 0 | 0 | 1 | 9 |
| brooklynpaper_events | 0 | 1 | 2 | 1 | 11 |
| classicalvoice | 0 | 2 | 1 | 0 | 0 |
| clubfreetime | 67 | 81 | 33 | 0 | 25 |
| dice | 105 | 136 | 55 | 155 | 195 |
| donyc | 484 | 558 | 125 | 132 | 381 |
| eventbrite | 29 | 11 | 6 | 47 | 340 |
| eventbrite_api | 11 | 1 | 3 | 241 | 310 |
| humanitix | 0 | 0 | 0 | 0 | 2 |
| humanitix_events | 0 | 1 | 0 | 0 | 5 |
| jambase | 1 | 4 | 3 | 0 | 0 |
| nycjazzrecord | 14 | 365 | 251 | 0 | 0 |
| nycnoise | 17 | 25 | 76 | 6 | 11 |
| ohmyrockness | 81 | 8 | 43 | 7 | 5 |
| partiful | 2 | 0 | 0 | 1 | 3 |
| resident_advisor | 8 | 0 | 2 | 202 | 46 |
| salsavida | 12 | 0 | 1 | 0 | 3 |
| songkick | 381 | 55 | 51 | 5 | 10 |

### By borough (dedupe stage; known to be unreliable outside NYC)

| borough | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| Manhattan | 4307 | 993 | 758 | 681 | 1875 |
| Brooklyn | 1780 | 292 | 522 | 136 | 830 |
| Queens | 405 | 42 | 86 | 41 | 236 |
| unknown | 389 | 1 | 5 | 3 | 380 |
| Bronx | 48 | 2 | 3 | 5 | 38 |
| Staten Island | 27 | 2 | 2 | 3 | 20 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W50 | 1977 | 401 | 416 | 264 | 896 |
| W49 | 1905 | 363 | 420 | 223 | 899 |
| W51 | 1529 | 321 | 328 | 225 | 655 |
| W52 | 697 | 152 | 122 | 109 | 314 |
| W53 | 532 | 95 | 90 | 48 | 299 |
| no date | 316 | 0 | 0 | 0 | 316 |
