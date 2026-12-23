# Event display — missing data and map fit

Generated from `data/eventdisplay/event_display.parquet` (8,300 events). Shown = displayed at or above the field threshold; hidden = a value is stored but below threshold; missing = no candidate value from any source.

## Field coverage

| field | shown | hidden (stored) | missing | shown % |
|---|---|---|---|---|
| name | 6920 | 931 | 449 | 83.4% |
| performers | 4298 | 355 | 3647 | 51.8% |
| date | 7798 | 55 | 447 | 94.0% |
| start | 7585 | 157 | 558 | 91.4% |
| doors | 1790 | 8 | 6502 | 21.6% |
| end | 2745 | 2012 | 3543 | 33.1% |
| venue_name | 7466 | 380 | 454 | 90.0% |
| room | 1219 | 0 | 7081 | 14.7% |
| ticket_url | 6025 | 1069 | 1206 | 72.6% |
| info_url | 7389 | 462 | 449 | 89.0% |
| price | 4871 | 9 | 3420 | 58.7% |
| age_policy | 2289 | 334 | 5677 | 27.6% |
| status | 85 | 1 | 8214 | 1.0% |

## Events by combination of missing display-rule fields (date, venue, name, performers)

| req_missing | events |
|---|---|
| none | 3885 |
| performers | 2803 |
| name + performers + date + venue_name | 452 |
| name + performers | 368 |
| name | 360 |
| name + performers + venue_name | 176 |
| performers + venue_name | 150 |
| date | 46 |
| venue_name | 44 |
| name + venue_name | 12 |
| name + performers + date | 2 |
| performers + date | 2 |

## Most common combinations of all missing fields

| all_missing | events |
|---|---|
| performers + doors + room + age_policy + status | 1012 |
| performers + doors + room + status | 677 |
| doors + end + room + price + age_policy + status | 642 |
| name + performers + date + start + doors + end + venue_name + room + ticket_url + info_url + price + age_policy + status | 447 |
| end + status | 403 |
| performers + doors + end + room + age_policy + status | 369 |
| doors + end + room + ticket_url + price + age_policy + status | 354 |
| room + status | 278 |
| doors + end + price + age_policy + status | 262 |
| name + doors + end + room + ticket_url + price + age_policy + status | 244 |
| doors + end + age_policy + status | 194 |
| name + performers + doors + end + room + ticket_url + price + age_policy + status | 192 |
| doors + end + room + age_policy + status | 184 |
| doors + room + age_policy + status | 134 |
| doors + end + room + ticket_url + info_url + price + age_policy + status | 126 |

## Map fit

| fit_class | events |
|---|---|
| fit | 1926 |
| likely_fit | 1165 |
| borderline | 1413 |
| unlikely_fit | 2896 |
| out | 900 |

Out / unlikely_fit by category:

| fit_category | events |
|---|---|
| other | 1653 |
| class/workshop | 521 |
| comedy | 461 |
| DJ non-vinyl | 355 |
| talk/screening | 233 |
| social/networking | 194 |
| theatre | 86 |
| fitness | 76 |
| market | 66 |
| exhibition/tour | 63 |
| grey area | 60 |
| musical | 20 |
| trivia | 8 |

## Displayable and why not

| why | events |
|---|---|
| displayable | 2727 |
| fit | 1191 |
| missing fields | 365 |
| missing fields + fit | 4017 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 7730 | 2725 | 1173 | 361 | 3471 |
| parent_series | 447 | 0 | 0 | 0 | 447 |
| parent_festival | 73 | 2 | 18 | 4 | 49 |
| listing_only | 50 | 0 | 0 | 0 | 50 |

Fit class by event kind:

| event_kind | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| listing_only | 28 | 0 | 0 | 9 | 13 |
| parent_festival | 22 | 1 | 5 | 26 | 19 |
| parent_series | 0 | 0 | 0 | 0 | 447 |
| performance | 1363 | 1925 | 1160 | 865 | 2417 |

### By source mix

| multi | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| single-source | 6075 | 1305 | 818 | 264 | 3688 |
| multi-source | 2225 | 1422 | 373 | 101 | 329 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 234 | 1093 | 433 | 177 | 288 |
| single-source | 1179 | 833 | 732 | 723 | 2608 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| eventbrite_api | 2231 | 66 | 96 | 10 | 2059 |
| venue_site | 1629 | 1218 | 66 | 92 | 253 |
| donyc | 1401 | 587 | 592 | 49 | 173 |
| allevents | 837 | 282 | 66 | 79 | 410 |
| songkick | 685 | 350 | 15 | 48 | 272 |
| dice | 451 | 155 | 149 | 20 | 127 |
| eventbrite | 237 | 7 | 80 | 3 | 147 |
| ohmyrockness | 143 | 46 | 63 | 14 | 20 |
| resident_advisor | 95 | 1 | 63 | 1 | 30 |
| clubfreetime | 71 | 0 | 0 | 21 | 50 |
| nycnoise | 44 | 15 | 1 | 19 | 9 |
| amny_events | 12 | 0 | 0 | 0 | 12 |
| brooklynpaper_events | 7 | 0 | 0 | 0 | 7 |
| classicalvoice | 5 | 0 | 0 | 5 | 0 |
| nyc_permitted_events | 4 | 0 | 0 | 4 | 0 |
| humanitix_events | 1 | 0 | 0 | 0 | 1 |

Fit class by first source:

| first_source | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| allevents | 119 | 257 | 105 | 56 | 300 |
| amny_events | 2 | 0 | 0 | 1 | 9 |
| brooklynpaper_events | 0 | 0 | 0 | 0 | 7 |
| classicalvoice | 0 | 5 | 0 | 0 | 0 |
| clubfreetime | 44 | 11 | 10 | 0 | 6 |
| dice | 74 | 119 | 57 | 43 | 158 |
| donyc | 461 | 449 | 188 | 11 | 292 |
| eventbrite | 22 | 6 | 4 | 29 | 176 |
| eventbrite_api | 163 | 68 | 8 | 657 | 1335 |
| humanitix_events | 0 | 0 | 0 | 0 | 1 |
| nyc_permitted_events | 0 | 4 | 0 | 0 | 0 |
| nycnoise | 1 | 11 | 23 | 2 | 7 |
| ohmyrockness | 64 | 24 | 36 | 17 | 2 |
| resident_advisor | 4 | 1 | 1 | 69 | 20 |
| songkick | 262 | 307 | 101 | 4 | 11 |
| venue_site | 197 | 664 | 632 | 11 | 125 |

### By borough (dedupe stage; known to be unreliable outside NYC)

| borough | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| Manhattan | 5221 | 2327 | 705 | 211 | 1978 |
| Brooklyn | 1935 | 366 | 404 | 113 | 1052 |
| Queens | 506 | 33 | 73 | 27 | 373 |
| unknown | 457 | 0 | 2 | 6 | 449 |
| Bronx | 106 | 1 | 2 | 7 | 96 |
| Staten Island | 75 | 0 | 5 | 1 | 69 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W02 | 1268 | 404 | 213 | 75 | 576 |
| W01 | 1128 | 373 | 177 | 41 | 537 |
| W03 | 1124 | 422 | 149 | 51 | 502 |
| W04 | 1032 | 376 | 154 | 53 | 449 |
| W06 | 717 | 251 | 106 | 35 | 325 |
| W05 | 694 | 262 | 115 | 30 | 287 |
| W07 | 646 | 231 | 100 | 36 | 279 |
| W08 | 630 | 228 | 89 | 21 | 292 |
| W53 | 614 | 180 | 88 | 23 | 323 |
| no date | 447 | 0 | 0 | 0 | 447 |
