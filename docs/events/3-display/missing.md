# Event display — missing data and map fit

Generated from `data/eventdisplay/event_display.parquet` (7,738 events). Shown = displayed at or above the field threshold; hidden = a value is stored but below threshold; missing = no candidate value from any source.

## Field coverage

| field | shown | hidden (stored) | missing | shown % |
|---|---|---|---|---|
| name | 5482 | 1889 | 367 | 70.8% |
| performers | 4223 | 510 | 3005 | 54.6% |
| date | 7286 | 88 | 364 | 94.2% |
| start | 7014 | 216 | 508 | 90.6% |
| doors | 1196 | 3 | 6539 | 15.5% |
| end | 1764 | 2273 | 3701 | 22.8% |
| venue_name | 6711 | 603 | 424 | 86.7% |
| room | 693 | 0 | 7045 | 9.0% |
| ticket_url | 3740 | 1994 | 2004 | 48.3% |
| info_url | 5426 | 1586 | 726 | 70.1% |
| price | 4021 | 52 | 3665 | 52.0% |
| age_policy | 1228 | 818 | 5692 | 15.9% |
| status | 177 | 20 | 7541 | 2.3% |

## Events by combination of missing display-rule fields (date, venue, name, performers)

| req_missing | events |
|---|---|
| none | 3412 |
| performers | 1790 |
| name + performers | 833 |
| name | 614 |
| name + performers + date + venue_name | 390 |
| name + performers + venue_name | 389 |
| venue_name | 122 |
| performers + venue_name | 103 |
| date | 49 |
| name + venue_name | 23 |
| performers + date | 6 |
| name + performers + date | 4 |
| name + date | 3 |

## Most common combinations of all missing fields

| all_missing | events |
|---|---|
| performers + doors + room + age_policy + status | 567 |
| name + performers + doors + end + room + ticket_url + price + age_policy + status | 437 |
| doors + end + room + price + age_policy + status | 379 |
| name + performers + date + start + doors + end + venue_name + room + ticket_url + info_url + price + age_policy + status | 366 |
| doors + end + room + ticket_url + info_url + age_policy + status | 353 |
| name + doors + end + room + ticket_url + price + age_policy + status | 347 |
| name + performers + doors + end + room + ticket_url + age_policy + status | 301 |
| doors + end + room + ticket_url + info_url + price + age_policy + status | 300 |
| doors + end + room + ticket_url + price + age_policy + status | 248 |
| name + performers + doors + end + venue_name + room + ticket_url + age_policy + status | 241 |
| room + age_policy + status | 220 |
| doors + room + age_policy + status | 181 |
| performers + doors + end + room + ticket_url + info_url + age_policy + status | 176 |
| performers + room + age_policy + status | 165 |
| doors + end + room + age_policy + status | 132 |

## Map fit

| fit_class | events |
|---|---|
| fit | 1681 |
| likely_fit | 926 |
| borderline | 1529 |
| unlikely_fit | 2535 |
| out | 1067 |

Out / unlikely_fit by category:

| fit_category | events |
|---|---|
| other | 1908 |
| DJ non-vinyl | 509 |
| comedy | 256 |
| outside NYC | 225 |
| class/workshop | 189 |
| theatre | 112 |
| grey area | 78 |
| social/networking | 70 |
| market | 68 |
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
| displayable | 1863 |
| fit | 1549 |
| missing fields | 744 |
| missing fields + fit | 3582 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 7133 | 1859 | 1527 | 710 | 3037 |
| parent_series | 364 | 0 | 0 | 0 | 364 |
| listing_only | 149 | 0 | 3 | 12 | 134 |
| parent_festival | 92 | 4 | 19 | 22 | 47 |

Fit class by event kind:

| event_kind | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| listing_only | 46 | 0 | 12 | 45 | 46 |
| parent_festival | 9 | 23 | 3 | 24 | 33 |
| parent_series | 0 | 0 | 0 | 0 | 364 |
| performance | 1474 | 1658 | 911 | 998 | 2092 |

### By source mix

| multi | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| single-source | 5416 | 663 | 1065 | 502 | 3186 |
| multi-source | 2322 | 1200 | 484 | 242 | 396 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 360 | 1163 | 279 | 243 | 277 |
| single-source | 1169 | 518 | 647 | 824 | 2258 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| donyc | 1683 | 570 | 669 | 123 | 321 |
| allevents | 1372 | 161 | 140 | 141 | 930 |
| eventbrite_api | 706 | 1 | 11 | 3 | 691 |
| dice | 646 | 143 | 214 | 48 | 241 |
| nycjazzrecord | 634 | 501 | 4 | 125 | 4 |
| venue_site | 562 | 283 | 142 | 60 | 77 |
| songkick | 511 | 93 | 14 | 48 | 356 |
| eventbrite | 433 | 4 | 126 | 13 | 290 |
| resident_advisor | 257 | 1 | 149 | 1 | 106 |
| clubfreetime | 206 | 1 | 0 | 111 | 94 |
| ohmyrockness | 144 | 43 | 64 | 8 | 29 |
| nycnoise | 134 | 57 | 16 | 43 | 18 |
| salsavida | 16 | 0 | 0 | 1 | 15 |
| brooklynpaper_events | 15 | 0 | 0 | 3 | 12 |
| nyc_permitted_events | 13 | 0 | 0 | 10 | 3 |
| amny_events | 12 | 0 | 0 | 0 | 12 |
| jambase | 8 | 5 | 0 | 2 | 1 |
| humanitix_events | 6 | 0 | 0 | 1 | 5 |
| partiful | 6 | 0 | 0 | 0 | 6 |
| nycgovparks_events | 5 | 0 | 0 | 0 | 5 |
| classicalvoice | 3 | 0 | 0 | 3 | 0 |
| humanitix | 2 | 0 | 0 | 0 | 2 |

Fit class by first source:

| first_source | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| allevents | 230 | 181 | 121 | 154 | 686 |
| amny_events | 2 | 0 | 0 | 1 | 9 |
| brooklynpaper_events | 0 | 1 | 2 | 1 | 11 |
| classicalvoice | 0 | 2 | 1 | 0 | 0 |
| clubfreetime | 69 | 79 | 33 | 0 | 25 |
| dice | 105 | 136 | 55 | 155 | 195 |
| donyc | 479 | 577 | 116 | 136 | 375 |
| eventbrite | 29 | 11 | 6 | 49 | 338 |
| eventbrite_api | 11 | 1 | 3 | 322 | 369 |
| humanitix | 0 | 0 | 0 | 0 | 2 |
| humanitix_events | 0 | 1 | 0 | 0 | 5 |
| jambase | 1 | 4 | 3 | 0 | 0 |
| nyc_permitted_events | 0 | 8 | 2 | 0 | 3 |
| nycgovparks_events | 2 | 0 | 0 | 0 | 3 |
| nycjazzrecord | 8 | 377 | 249 | 0 | 0 |
| nycnoise | 14 | 24 | 76 | 16 | 4 |
| ohmyrockness | 81 | 8 | 43 | 8 | 4 |
| partiful | 2 | 0 | 0 | 1 | 3 |
| resident_advisor | 8 | 0 | 2 | 214 | 33 |
| salsavida | 12 | 0 | 1 | 0 | 3 |
| songkick | 355 | 107 | 34 | 5 | 10 |
| venue_site | 121 | 164 | 179 | 5 | 93 |

### By borough (dedupe stage; known to be unreliable outside NYC)

| borough | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| Manhattan | 4766 | 1479 | 880 | 524 | 1883 |
| Brooklyn | 1964 | 336 | 573 | 162 | 893 |
| unknown | 469 | 1 | 5 | 3 | 460 |
| Queens | 424 | 43 | 86 | 40 | 255 |
| Bronx | 64 | 2 | 3 | 13 | 46 |
| Staten Island | 51 | 2 | 2 | 2 | 45 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W50 | 2135 | 496 | 458 | 254 | 927 |
| W49 | 2038 | 452 | 445 | 199 | 942 |
| W51 | 1711 | 471 | 368 | 173 | 699 |
| W52 | 876 | 286 | 163 | 78 | 349 |
| W53 | 614 | 158 | 115 | 40 | 301 |
| no date | 364 | 0 | 0 | 0 | 364 |
