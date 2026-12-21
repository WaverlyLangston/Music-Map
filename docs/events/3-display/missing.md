# Event display — missing data and map fit

Generated from `data/eventdisplay/event_display.parquet` (7,741 events). Shown = displayed at or above the field threshold; hidden = a value is stored but below threshold; missing = no candidate value from any source.

## Field coverage

| field | shown | hidden (stored) | missing | shown % |
|---|---|---|---|---|
| name | 6356 | 973 | 412 | 82.1% |
| performers | 3957 | 356 | 3428 | 51.1% |
| date | 7250 | 81 | 410 | 93.7% |
| start | 7066 | 151 | 524 | 91.3% |
| doors | 1459 | 8 | 6274 | 18.8% |
| end | 966 | 3688 | 3087 | 12.5% |
| venue_name | 6923 | 401 | 417 | 89.4% |
| room | 1167 | 0 | 6574 | 15.1% |
| ticket_url | 5633 | 994 | 1114 | 72.8% |
| info_url | 6922 | 407 | 412 | 89.4% |
| price | 4528 | 27 | 3186 | 58.5% |
| age_policy | 1765 | 748 | 5228 | 22.8% |
| status | 67 | 0 | 7674 | 0.9% |

## Events by combination of missing display-rule fields (date, venue, name, performers)

| req_missing | events |
|---|---|
| none | 3497 |
| performers | 2590 |
| name + performers + date + venue_name | 415 |
| name | 397 |
| name + performers | 363 |
| name + performers + venue_name | 183 |
| performers + venue_name | 163 |
| date | 46 |
| venue_name | 46 |
| performers + date | 28 |
| name + venue_name | 11 |
| name + performers + date | 2 |

## Most common combinations of all missing fields

| all_missing | events |
|---|---|
| performers + doors + end + room + age_policy + status | 1526 |
| doors + end + room + price + age_policy + status | 542 |
| name + performers + date + start + doors + end + venue_name + room + ticket_url + info_url + price + age_policy + status | 410 |
| end + status | 405 |
| doors + end + room + ticket_url + price + age_policy + status | 383 |
| performers + doors + end + room + status | 352 |
| doors + end + room + age_policy + status | 286 |
| name + doors + end + room + ticket_url + price + age_policy + status | 263 |
| room + status | 253 |
| doors + end + price + age_policy + status | 240 |
| name + performers + doors + end + room + ticket_url + price + age_policy + status | 195 |
| doors + end + age_policy + status | 193 |
| room + age_policy + status | 126 |
| doors + end + room + ticket_url + info_url + price + age_policy + status | 121 |
| name + performers + doors + end + room + ticket_url + age_policy + status | 108 |

## Map fit

| fit_class | events |
|---|---|
| fit | 1842 |
| likely_fit | 812 |
| borderline | 1407 |
| unlikely_fit | 2786 |
| out | 894 |

Out / unlikely_fit by category:

| fit_category | events |
|---|---|
| other | 1568 |
| class/workshop | 519 |
| comedy | 461 |
| DJ non-vinyl | 351 |
| talk/screening | 233 |
| social/networking | 194 |
| fitness | 76 |
| theatre | 65 |
| market | 65 |
| exhibition/tour | 63 |
| grey area | 59 |
| musical | 18 |
| trivia | 8 |

## Displayable and why not

| why | events |
|---|---|
| displayable | 2344 |
| fit | 1186 |
| missing fields | 313 |
| missing fields + fit | 3898 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 7209 | 2342 | 1168 | 308 | 3391 |
| parent_series | 410 | 0 | 0 | 0 | 410 |
| parent_festival | 73 | 2 | 18 | 5 | 48 |
| listing_only | 49 | 0 | 0 | 0 | 49 |

Fit class by event kind:

| event_kind | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| listing_only | 27 | 0 | 0 | 9 | 13 |
| parent_festival | 21 | 1 | 6 | 26 | 19 |
| parent_series | 0 | 0 | 0 | 0 | 410 |
| performance | 1359 | 1841 | 806 | 859 | 2344 |

### By source mix

| multi | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| single-source | 5619 | 1010 | 826 | 207 | 3576 |
| multi-source | 2122 | 1334 | 360 | 106 | 322 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 231 | 1062 | 381 | 177 | 271 |
| single-source | 1176 | 780 | 431 | 717 | 2515 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| eventbrite_api | 2231 | 64 | 88 | 12 | 2067 |
| donyc | 1403 | 541 | 630 | 51 | 181 |
| venue_site | 1097 | 915 | 25 | 22 | 135 |
| allevents | 837 | 275 | 65 | 80 | 417 |
| songkick | 692 | 336 | 14 | 56 | 286 |
| dice | 451 | 142 | 157 | 26 | 126 |
| eventbrite | 237 | 7 | 80 | 3 | 147 |
| ohmyrockness | 144 | 48 | 63 | 13 | 20 |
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
| allevents | 126 | 255 | 100 | 56 | 300 |
| amny_events | 2 | 0 | 0 | 1 | 9 |
| brooklynpaper_events | 0 | 0 | 0 | 0 | 7 |
| classicalvoice | 0 | 5 | 0 | 0 | 0 |
| clubfreetime | 44 | 11 | 10 | 0 | 6 |
| dice | 81 | 118 | 51 | 43 | 158 |
| donyc | 498 | 426 | 168 | 11 | 300 |
| eventbrite | 22 | 6 | 4 | 29 | 176 |
| eventbrite_api | 163 | 68 | 8 | 657 | 1335 |
| humanitix_events | 0 | 0 | 0 | 0 | 1 |
| nyc_permitted_events | 0 | 4 | 0 | 0 | 0 |
| nycnoise | 1 | 11 | 23 | 2 | 7 |
| ohmyrockness | 64 | 25 | 36 | 17 | 2 |
| resident_advisor | 4 | 1 | 1 | 69 | 20 |
| songkick | 277 | 312 | 88 | 4 | 11 |
| venue_site | 125 | 600 | 323 | 5 | 44 |

### By borough (dedupe stage; known to be unreliable outside NYC)

| borough | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| Manhattan | 4802 | 1976 | 703 | 195 | 1928 |
| Brooklyn | 1862 | 338 | 402 | 96 | 1026 |
| Queens | 478 | 29 | 72 | 9 | 368 |
| unknown | 420 | 0 | 2 | 6 | 412 |
| Bronx | 104 | 1 | 2 | 6 | 95 |
| Staten Island | 75 | 0 | 5 | 1 | 69 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W02 | 1199 | 355 | 212 | 72 | 560 |
| W01 | 1066 | 323 | 179 | 35 | 529 |
| W03 | 1058 | 362 | 150 | 52 | 494 |
| W04 | 962 | 328 | 144 | 46 | 444 |
| W06 | 660 | 217 | 106 | 28 | 309 |
| W05 | 640 | 223 | 118 | 26 | 273 |
| W53 | 592 | 162 | 88 | 19 | 323 |
| W07 | 582 | 186 | 104 | 18 | 274 |
| W08 | 572 | 188 | 85 | 17 | 282 |
| no date | 410 | 0 | 0 | 0 | 410 |
