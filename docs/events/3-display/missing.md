# Event display — missing data and map fit

Generated from `data/eventdisplay/event_display.parquet` (7,618 events). Shown = displayed at or above the field threshold; hidden = a value is stored but below threshold; missing = no candidate value from any source.

## Field coverage

| field | shown | hidden (stored) | missing | shown % |
|---|---|---|---|---|
| name | 5363 | 1895 | 360 | 70.4% |
| performers | 4176 | 510 | 2932 | 54.8% |
| date | 7176 | 85 | 357 | 94.2% |
| start | 6902 | 216 | 500 | 90.6% |
| doors | 1176 | 3 | 6439 | 15.4% |
| end | 1765 | 2277 | 3576 | 23.2% |
| venue_name | 6598 | 603 | 417 | 86.6% |
| room | 679 | 0 | 6939 | 8.9% |
| ticket_url | 3738 | 1977 | 1903 | 49.1% |
| info_url | 5427 | 1470 | 721 | 71.2% |
| price | 3961 | 53 | 3604 | 52.0% |
| age_policy | 1207 | 823 | 5588 | 15.8% |
| status | 182 | 20 | 7416 | 2.4% |

## Events by combination of missing display-rule fields (date, venue, name, performers)

| req_missing | events |
|---|---|
| none | 3357 |
| performers | 1730 |
| name + performers | 830 |
| name | 622 |
| name + performers + venue_name | 389 |
| name + performers + date + venue_name | 383 |
| venue_name | 122 |
| performers + venue_name | 103 |
| date | 48 |
| name + venue_name | 23 |
| name + date | 4 |
| name + performers + date | 4 |
| performers + date | 3 |

## Most common combinations of all missing fields

| all_missing | events |
|---|---|
| performers + doors + room + age_policy + status | 569 |
| name + performers + doors + end + room + ticket_url + price + age_policy + status | 437 |
| doors + end + room + price + age_policy + status | 384 |
| name + performers + date + start + doors + end + venue_name + room + ticket_url + info_url + price + age_policy + status | 359 |
| name + doors + end + room + ticket_url + price + age_policy + status | 349 |
| doors + end + room + ticket_url + info_url + age_policy + status | 333 |
| name + performers + doors + end + room + ticket_url + age_policy + status | 302 |
| doors + end + room + ticket_url + info_url + price + age_policy + status | 280 |
| doors + end + room + ticket_url + price + age_policy + status | 251 |
| name + performers + doors + end + venue_name + room + ticket_url + age_policy + status | 241 |
| room + age_policy + status | 220 |
| doors + room + age_policy + status | 182 |
| performers + room + age_policy + status | 166 |
| performers + doors + end + room + ticket_url + info_url + age_policy + status | 160 |
| doors + end + room + age_policy + status | 131 |

## Map fit

| fit_class | events |
|---|---|
| fit | 1650 |
| likely_fit | 910 |
| borderline | 1498 |
| unlikely_fit | 2495 |
| out | 1065 |

Out / unlikely_fit by category:

| fit_category | events |
|---|---|
| other | 1872 |
| DJ non-vinyl | 508 |
| comedy | 256 |
| outside NYC | 225 |
| class/workshop | 186 |
| theatre | 111 |
| grey area | 77 |
| market | 69 |
| social/networking | 69 |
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
| displayable | 1836 |
| fit | 1521 |
| missing fields | 724 |
| missing fields + fit | 3537 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 7023 | 1832 | 1499 | 692 | 3000 |
| parent_series | 357 | 0 | 0 | 0 | 357 |
| listing_only | 144 | 0 | 3 | 8 | 133 |
| parent_festival | 94 | 4 | 19 | 24 | 47 |

Fit class by event kind:

| event_kind | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| listing_only | 45 | 0 | 8 | 45 | 46 |
| parent_festival | 9 | 24 | 4 | 24 | 33 |
| parent_series | 0 | 0 | 0 | 0 | 357 |
| performance | 1444 | 1626 | 898 | 996 | 2059 |

### By source mix

| multi | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| single-source | 5320 | 642 | 1059 | 479 | 3140 |
| multi-source | 2298 | 1194 | 462 | 245 | 397 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 348 | 1159 | 280 | 243 | 268 |
| single-source | 1150 | 491 | 630 | 822 | 2227 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| donyc | 1682 | 567 | 669 | 123 | 323 |
| allevents | 1372 | 158 | 136 | 144 | 934 |
| eventbrite_api | 706 | 1 | 11 | 3 | 691 |
| dice | 646 | 143 | 213 | 48 | 242 |
| nycjazzrecord | 636 | 503 | 5 | 124 | 4 |
| songkick | 511 | 93 | 14 | 48 | 356 |
| venue_site | 446 | 261 | 117 | 37 | 31 |
| eventbrite | 434 | 4 | 126 | 13 | 291 |
| resident_advisor | 258 | 1 | 150 | 1 | 106 |
| clubfreetime | 206 | 1 | 0 | 111 | 94 |
| ohmyrockness | 144 | 43 | 64 | 8 | 29 |
| nycnoise | 134 | 56 | 16 | 44 | 18 |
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
| allevents | 230 | 183 | 119 | 154 | 686 |
| amny_events | 2 | 0 | 0 | 1 | 9 |
| brooklynpaper_events | 0 | 1 | 2 | 1 | 11 |
| classicalvoice | 0 | 2 | 1 | 0 | 0 |
| clubfreetime | 69 | 79 | 33 | 0 | 25 |
| dice | 105 | 136 | 55 | 155 | 195 |
| donyc | 479 | 573 | 117 | 136 | 377 |
| eventbrite | 29 | 11 | 6 | 50 | 338 |
| eventbrite_api | 11 | 1 | 3 | 322 | 369 |
| humanitix | 0 | 0 | 0 | 0 | 2 |
| humanitix_events | 0 | 1 | 0 | 0 | 5 |
| jambase | 1 | 4 | 3 | 0 | 0 |
| nyc_permitted_events | 0 | 8 | 2 | 0 | 3 |
| nycgovparks_events | 2 | 0 | 0 | 0 | 3 |
| nycjazzrecord | 9 | 376 | 251 | 0 | 0 |
| nycnoise | 14 | 26 | 74 | 16 | 4 |
| ohmyrockness | 81 | 8 | 43 | 8 | 4 |
| partiful | 2 | 0 | 0 | 1 | 3 |
| resident_advisor | 8 | 0 | 2 | 215 | 33 |
| salsavida | 12 | 0 | 1 | 0 | 3 |
| songkick | 355 | 106 | 35 | 5 | 10 |
| venue_site | 89 | 135 | 163 | 1 | 58 |

### By borough (dedupe stage; known to be unreliable outside NYC)

| borough | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| Manhattan | 4717 | 1454 | 876 | 515 | 1872 |
| Brooklyn | 1903 | 335 | 549 | 150 | 869 |
| unknown | 462 | 1 | 5 | 3 | 453 |
| Queens | 421 | 42 | 86 | 41 | 252 |
| Bronx | 64 | 2 | 3 | 13 | 46 |
| Staten Island | 51 | 2 | 2 | 2 | 45 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W50 | 2111 | 491 | 452 | 249 | 919 |
| W49 | 2003 | 443 | 442 | 190 | 928 |
| W51 | 1685 | 460 | 363 | 173 | 689 |
| W52 | 857 | 285 | 155 | 73 | 344 |
| W53 | 605 | 157 | 109 | 39 | 300 |
| no date | 357 | 0 | 0 | 0 | 357 |
