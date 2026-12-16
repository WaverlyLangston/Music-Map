# Event display — missing data and map fit

Generated from `data/eventdisplay/event_display.parquet` (5,300 events). Shown = displayed at or above the field threshold; hidden = a value is stored but below threshold; missing = no candidate value from any source.

## Field coverage

| field | shown | hidden (stored) | missing | shown % |
|---|---|---|---|---|
| name | 4029 | 1020 | 251 | 76.0% |
| performers | 3642 | 393 | 1265 | 68.7% |
| date | 4999 | 52 | 249 | 94.3% |
| start | 4776 | 154 | 370 | 90.1% |
| doors | 1173 | 8 | 4119 | 22.1% |
| end | 888 | 1575 | 2837 | 16.8% |
| venue_name | 4784 | 260 | 256 | 90.3% |
| room | 1126 | 0 | 4174 | 21.2% |
| ticket_url | 3355 | 1024 | 921 | 63.3% |
| info_url | 4097 | 952 | 251 | 77.3% |
| price | 2156 | 26 | 3118 | 40.7% |
| age_policy | 1065 | 532 | 3703 | 20.1% |
| status | 37 | 0 | 5263 | 0.7% |

## Events by combination of missing display-rule fields (date, venue, name, performers)

| req_missing | events |
|---|---|
| none | 3118 |
| performers | 792 |
| name | 428 |
| name + performers | 399 |
| name + performers + date + venue_name | 254 |
| name + performers + venue_name | 177 |
| venue_name | 43 |
| date | 42 |
| performers + venue_name | 31 |
| name + venue_name | 11 |
| performers + date | 3 |
| name + performers + date | 2 |

## Most common combinations of all missing fields

| all_missing | events |
|---|---|
| doors + end + room + price + age_policy + status | 454 |
| doors + end + room + ticket_url + price + age_policy + status | 341 |
| name + doors + end + room + ticket_url + price + age_policy + status | 284 |
| end + status | 272 |
| name + performers + date + start + doors + end + venue_name + room + ticket_url + info_url + price + age_policy + status | 249 |
| name + performers + doors + end + room + ticket_url + price + age_policy + status | 225 |
| doors + end + info_url + price + age_policy + status | 198 |
| doors + room + age_policy + status | 187 |
| room + status | 167 |
| doors + end + room + age_policy + status | 162 |
| performers + doors + room + age_policy + status | 139 |
| name + performers + doors + end + room + ticket_url + age_policy + status | 136 |
| performers + doors + end + room + ticket_url + price + age_policy + status | 127 |
| doors + end + price + age_policy + status | 116 |
| room + age_policy + status | 111 |

## Map fit

| fit_class | events |
|---|---|
| fit | 1667 |
| likely_fit | 593 |
| borderline | 1368 |
| unlikely_fit | 1401 |
| out | 271 |

Out / unlikely_fit by category:

| fit_category | events |
|---|---|
| other | 1092 |
| DJ non-vinyl | 270 |
| talk/screening | 84 |
| class/workshop | 75 |
| theatre | 40 |
| comedy | 28 |
| fitness | 23 |
| social/networking | 19 |
| exhibition/tour | 16 |
| grey area | 14 |
| musical | 7 |
| market | 4 |

## Displayable and why not

| why | events |
|---|---|
| displayable | 1857 |
| fit | 1261 |
| missing fields | 403 |
| missing fields + fit | 1779 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 5006 | 1855 | 1244 | 399 | 1508 |
| parent_series | 249 | 0 | 0 | 0 | 249 |
| parent_festival | 40 | 2 | 17 | 4 | 17 |
| listing_only | 5 | 0 | 0 | 0 | 5 |

Fit class by event kind:

| event_kind | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| listing_only | 2 | 0 | 0 | 0 | 3 |
| parent_festival | 2 | 1 | 5 | 13 | 19 |
| parent_series | 0 | 0 | 0 | 0 | 249 |
| performance | 1364 | 1666 | 588 | 258 | 1130 |

### By source mix

| multi | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| single-source | 3561 | 726 | 907 | 277 | 1651 |
| multi-source | 1739 | 1131 | 354 | 126 | 128 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 267 | 960 | 297 | 70 | 145 |
| single-source | 1101 | 707 | 296 | 201 | 1256 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| donyc | 1399 | 452 | 666 | 86 | 195 |
| venue_site | 985 | 664 | 120 | 66 | 135 |
| allevents | 837 | 231 | 90 | 74 | 442 |
| songkick | 693 | 319 | 10 | 73 | 291 |
| dice | 451 | 128 | 155 | 36 | 132 |
| eventbrite | 237 | 2 | 84 | 2 | 149 |
| resident_advisor | 161 | 1 | 72 | 1 | 87 |
| ohmyrockness | 144 | 45 | 63 | 16 | 20 |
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
| allevents | 144 | 222 | 83 | 45 | 343 |
| amny_events | 2 | 0 | 0 | 1 | 9 |
| brooklynpaper_events | 0 | 0 | 0 | 0 | 7 |
| classicalvoice | 0 | 5 | 0 | 0 | 0 |
| clubfreetime | 44 | 11 | 10 | 0 | 6 |
| dice | 80 | 116 | 48 | 43 | 164 |
| donyc | 559 | 417 | 121 | 10 | 292 |
| eventbrite | 14 | 3 | 1 | 11 | 208 |
| humanitix_events | 0 | 0 | 0 | 0 | 1 |
| nyc_permitted_events | 0 | 4 | 0 | 0 | 0 |
| nycnoise | 1 | 11 | 23 | 2 | 7 |
| ohmyrockness | 64 | 25 | 36 | 17 | 2 |
| resident_advisor | 4 | 2 | 0 | 134 | 21 |
| songkick | 286 | 314 | 78 | 4 | 11 |
| venue_site | 170 | 537 | 193 | 4 | 81 |

### By borough (dedupe stage; known to be unreliable outside NYC)

| borough | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| Manhattan | 3524 | 1553 | 822 | 277 | 872 |
| Brooklyn | 1274 | 277 | 361 | 104 | 532 |
| unknown | 259 | 0 | 2 | 6 | 251 |
| Queens | 192 | 27 | 69 | 8 | 88 |
| Bronx | 35 | 0 | 2 | 7 | 26 |
| Staten Island | 16 | 0 | 5 | 1 | 10 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W02 | 868 | 278 | 231 | 85 | 274 |
| W03 | 756 | 283 | 171 | 75 | 227 |
| W01 | 746 | 273 | 185 | 49 | 239 |
| W04 | 662 | 261 | 168 | 52 | 181 |
| W06 | 452 | 171 | 107 | 38 | 136 |
| W05 | 429 | 177 | 121 | 33 | 98 |
| W53 | 404 | 123 | 95 | 19 | 167 |
| W07 | 372 | 145 | 106 | 20 | 101 |
| W08 | 362 | 146 | 77 | 32 | 107 |
| no date | 249 | 0 | 0 | 0 | 249 |
