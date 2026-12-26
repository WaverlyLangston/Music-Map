# Event display — missing data and map fit

Generated from `data/eventdisplay/event_display.parquet` (8,522 events). Shown = displayed at or above the field threshold; hidden = a value is stored but below threshold; missing = no candidate value from any source.

## Field coverage

| field | shown | hidden (stored) | missing | shown % |
|---|---|---|---|---|
| name | 7162 | 911 | 449 | 84.0% |
| performers | 4460 | 358 | 3704 | 52.3% |
| date | 8020 | 55 | 447 | 94.1% |
| start | 7830 | 130 | 562 | 91.9% |
| doors | 1875 | 7 | 6640 | 22.0% |
| end | 2747 | 2010 | 3765 | 32.2% |
| venue_name | 7695 | 373 | 454 | 90.3% |
| room | 1343 | 0 | 7179 | 15.8% |
| ticket_url | 6110 | 1048 | 1364 | 71.7% |
| info_url | 7456 | 617 | 449 | 87.5% |
| price | 5022 | 8 | 3492 | 58.9% |
| age_policy | 2355 | 317 | 5850 | 27.6% |
| status | 95 | 1 | 8426 | 1.1% |

## Events by combination of missing display-rule fields (date, venue, name, performers)

| req_missing | events |
|---|---|
| none | 4075 |
| performers | 2864 |
| name + performers + date + venue_name | 452 |
| name + performers | 366 |
| name | 340 |
| name + performers + venue_name | 174 |
| performers + venue_name | 149 |
| date | 46 |
| venue_name | 41 |
| name + venue_name | 11 |
| name + performers + date | 2 |
| performers + date | 2 |

## Most common combinations of all missing fields

| all_missing | events |
|---|---|
| performers + doors + room + age_policy + status | 1011 |
| performers + doors + room + status | 677 |
| doors + end + room + price + age_policy + status | 610 |
| name + performers + date + start + doors + end + venue_name + room + ticket_url + info_url + price + age_policy + status | 447 |
| end + status | 416 |
| performers + doors + end + room + age_policy + status | 367 |
| doors + end + room + ticket_url + price + age_policy + status | 353 |
| room + status | 286 |
| doors + end + room + ticket_url + info_url + price + age_policy + status | 278 |
| doors + end + price + age_policy + status | 262 |
| name + doors + end + room + ticket_url + price + age_policy + status | 233 |
| doors + end + age_policy + status | 215 |
| name + performers + doors + end + room + ticket_url + price + age_policy + status | 189 |
| doors + end + room + age_policy + status | 186 |
| doors + room + age_policy + status | 134 |

## Map fit

| fit_class | events |
|---|---|
| fit | 1966 |
| likely_fit | 2039 |
| borderline | 764 |
| unlikely_fit | 2836 |
| out | 917 |

Out / unlikely_fit by category:

| fit_category | events |
|---|---|
| other | 1594 |
| class/workshop | 522 |
| comedy | 459 |
| DJ non-vinyl | 370 |
| talk/screening | 233 |
| social/networking | 194 |
| theatre | 87 |
| fitness | 76 |
| market | 66 |
| exhibition/tour | 63 |
| grey area | 60 |
| musical | 21 |
| trivia | 8 |

## Displayable and why not

| why | events |
|---|---|
| displayable | 3137 |
| fit | 972 |
| missing fields | 857 |
| missing fields + fit | 3556 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 7951 | 3132 | 955 | 852 | 3012 |
| parent_series | 447 | 0 | 0 | 0 | 447 |
| parent_festival | 74 | 5 | 17 | 4 | 48 |
| listing_only | 50 | 0 | 0 | 1 | 49 |

Fit class by event kind:

| event_kind | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| listing_only | 28 | 0 | 1 | 9 | 12 |
| parent_festival | 20 | 2 | 7 | 26 | 19 |
| parent_series | 0 | 0 | 0 | 0 | 447 |
| performance | 716 | 1964 | 2031 | 882 | 2358 |

### By source mix

| multi | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| single-source | 6256 | 1618 | 655 | 730 | 3253 |
| multi-source | 2266 | 1519 | 317 | 127 | 303 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 149 | 1101 | 550 | 179 | 287 |
| single-source | 615 | 865 | 1489 | 738 | 2549 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| eventbrite_api | 2232 | 65 | 97 | 11 | 2059 |
| venue_site | 1858 | 1397 | 56 | 248 | 157 |
| donyc | 1401 | 712 | 474 | 95 | 120 |
| allevents | 837 | 307 | 48 | 98 | 384 |
| songkick | 678 | 358 | 10 | 259 | 51 |
| dice | 451 | 191 | 114 | 34 | 112 |
| eventbrite | 237 | 7 | 80 | 3 | 147 |
| ohmyrockness | 142 | 84 | 26 | 29 | 3 |
| resident_advisor | 95 | 1 | 63 | 1 | 30 |
| clubfreetime | 71 | 0 | 0 | 50 | 21 |
| nycnoise | 44 | 15 | 4 | 20 | 5 |
| amny_events | 12 | 0 | 0 | 0 | 12 |
| brooklynpaper_events | 7 | 0 | 0 | 0 | 7 |
| classicalvoice | 5 | 0 | 0 | 5 | 0 |
| nyc_permitted_events | 4 | 0 | 0 | 4 | 0 |
| humanitix_events | 1 | 0 | 0 | 0 | 1 |

Fit class by first source:

| first_source | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| allevents | 88 | 257 | 149 | 56 | 287 |
| amny_events | 2 | 0 | 0 | 1 | 9 |
| brooklynpaper_events | 0 | 0 | 0 | 0 | 7 |
| classicalvoice | 0 | 5 | 0 | 0 | 0 |
| clubfreetime | 15 | 11 | 39 | 0 | 6 |
| dice | 30 | 119 | 108 | 43 | 151 |
| donyc | 312 | 454 | 357 | 12 | 266 |
| eventbrite | 22 | 6 | 4 | 29 | 176 |
| eventbrite_api | 163 | 69 | 8 | 657 | 1335 |
| humanitix_events | 0 | 0 | 0 | 0 | 1 |
| nyc_permitted_events | 0 | 4 | 0 | 0 | 0 |
| nycnoise | 3 | 11 | 24 | 2 | 4 |
| ohmyrockness | 9 | 26 | 88 | 17 | 2 |
| resident_advisor | 4 | 2 | 0 | 69 | 20 |
| songkick | 41 | 304 | 323 | 4 | 6 |
| venue_site | 75 | 698 | 939 | 27 | 119 |

### By borough (dedupe stage; known to be unreliable outside NYC)

| borough | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| Manhattan | 5353 | 2552 | 571 | 525 | 1705 |
| Brooklyn | 2025 | 531 | 338 | 255 | 901 |
| Queens | 506 | 50 | 57 | 57 | 342 |
| unknown | 457 | 2 | 0 | 6 | 449 |
| Bronx | 106 | 1 | 2 | 13 | 90 |
| Staten Island | 75 | 1 | 4 | 1 | 69 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W02 | 1306 | 473 | 180 | 158 | 495 |
| W01 | 1168 | 428 | 158 | 111 | 471 |
| W03 | 1160 | 473 | 127 | 122 | 438 |
| W04 | 1054 | 433 | 121 | 112 | 388 |
| W06 | 737 | 292 | 79 | 99 | 267 |
| W05 | 711 | 300 | 90 | 71 | 250 |
| W07 | 662 | 279 | 69 | 70 | 244 |
| W08 | 648 | 254 | 75 | 68 | 251 |
| W53 | 629 | 205 | 73 | 46 | 305 |
| no date | 447 | 0 | 0 | 0 | 447 |
