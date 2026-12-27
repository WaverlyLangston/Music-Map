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
| likely_fit | 2220 |
| borderline | 739 |
| unlikely_fit | 2769 |
| out | 828 |

Out / unlikely_fit by category:

| fit_category | events |
|---|---|
| other | 1579 |
| class/workshop | 522 |
| comedy | 459 |
| talk/screening | 233 |
| DJ non-vinyl | 229 |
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
| displayable | 3282 |
| fit | 827 |
| missing fields | 893 |
| missing fields + fit | 3520 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 7951 | 3266 | 821 | 885 | 2979 |
| parent_series | 447 | 0 | 0 | 0 | 447 |
| parent_festival | 74 | 16 | 6 | 7 | 45 |
| listing_only | 50 | 0 | 0 | 1 | 49 |

Fit class by event kind:

| event_kind | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| listing_only | 28 | 0 | 1 | 9 | 12 |
| parent_festival | 20 | 2 | 21 | 16 | 15 |
| parent_series | 0 | 0 | 0 | 0 | 447 |
| performance | 691 | 1964 | 2198 | 803 | 2295 |

### By source mix

| multi | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| single-source | 6256 | 1665 | 608 | 756 | 3227 |
| multi-source | 2266 | 1617 | 219 | 137 | 293 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 126 | 1101 | 658 | 142 | 239 |
| single-source | 613 | 865 | 1562 | 686 | 2530 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| eventbrite_api | 2232 | 66 | 96 | 11 | 2059 |
| venue_site | 1858 | 1397 | 56 | 248 | 157 |
| donyc | 1401 | 732 | 454 | 96 | 119 |
| allevents | 837 | 321 | 34 | 100 | 382 |
| songkick | 678 | 358 | 10 | 262 | 48 |
| dice | 451 | 249 | 56 | 36 | 110 |
| eventbrite | 237 | 7 | 80 | 3 | 147 |
| ohmyrockness | 142 | 86 | 24 | 32 | 0 |
| resident_advisor | 95 | 51 | 13 | 25 | 6 |
| clubfreetime | 71 | 0 | 0 | 50 | 21 |
| nycnoise | 44 | 15 | 4 | 21 | 4 |
| amny_events | 12 | 0 | 0 | 0 | 12 |
| brooklynpaper_events | 7 | 0 | 0 | 0 | 7 |
| classicalvoice | 5 | 0 | 0 | 5 | 0 |
| nyc_permitted_events | 4 | 0 | 0 | 4 | 0 |
| humanitix_events | 1 | 0 | 0 | 0 | 1 |

Fit class by first source:

| first_source | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| allevents | 80 | 257 | 165 | 51 | 284 |
| amny_events | 2 | 0 | 0 | 1 | 9 |
| brooklynpaper_events | 0 | 0 | 0 | 0 | 7 |
| classicalvoice | 0 | 5 | 0 | 0 | 0 |
| clubfreetime | 15 | 11 | 39 | 0 | 6 |
| dice | 22 | 119 | 168 | 23 | 119 |
| donyc | 305 | 454 | 378 | 8 | 256 |
| eventbrite | 22 | 6 | 4 | 29 | 176 |
| eventbrite_api | 163 | 69 | 9 | 657 | 1334 |
| humanitix_events | 0 | 0 | 0 | 0 | 1 |
| nyc_permitted_events | 0 | 4 | 0 | 0 | 0 |
| nycnoise | 3 | 11 | 25 | 1 | 4 |
| ohmyrockness | 9 | 26 | 93 | 12 | 2 |
| resident_advisor | 2 | 2 | 74 | 15 | 2 |
| songkick | 41 | 304 | 326 | 4 | 3 |
| venue_site | 75 | 698 | 939 | 27 | 119 |

### By borough (dedupe stage; known to be unreliable outside NYC)

| borough | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| Manhattan | 5353 | 2576 | 547 | 536 | 1694 |
| Brooklyn | 2025 | 636 | 233 | 274 | 882 |
| Queens | 506 | 66 | 41 | 62 | 337 |
| unknown | 457 | 2 | 0 | 6 | 449 |
| Bronx | 106 | 1 | 2 | 14 | 89 |
| Staten Island | 75 | 1 | 4 | 1 | 69 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W02 | 1306 | 497 | 156 | 162 | 491 |
| W01 | 1168 | 448 | 138 | 116 | 466 |
| W03 | 1160 | 499 | 101 | 129 | 431 |
| W04 | 1054 | 449 | 105 | 116 | 384 |
| W06 | 737 | 305 | 66 | 100 | 266 |
| W05 | 711 | 309 | 81 | 72 | 249 |
| W07 | 662 | 289 | 59 | 71 | 243 |
| W08 | 648 | 260 | 69 | 71 | 248 |
| W53 | 629 | 226 | 52 | 56 | 295 |
| no date | 447 | 0 | 0 | 0 | 447 |
