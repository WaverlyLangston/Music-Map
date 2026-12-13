# Event display — missing data and map fit

Generated from `data/eventdisplay/event_display.parquet` (7,754 events). Shown = displayed at or above the field threshold; hidden = a value is stored but below threshold; missing = no candidate value from any source.

## Field coverage

| field | shown | hidden (stored) | missing | shown % |
|---|---|---|---|---|
| name | 5487 | 1895 | 372 | 70.8% |
| performers | 4236 | 510 | 3008 | 54.6% |
| date | 7298 | 87 | 369 | 94.1% |
| start | 7022 | 218 | 514 | 90.6% |
| doors | 1185 | 2 | 6567 | 15.3% |
| end | 1764 | 2274 | 3716 | 22.7% |
| venue_name | 6724 | 603 | 427 | 86.7% |
| room | 694 | 0 | 7060 | 9.0% |
| ticket_url | 3735 | 2006 | 2013 | 48.2% |
| info_url | 5424 | 1598 | 732 | 70.0% |
| price | 4038 | 53 | 3663 | 52.1% |
| age_policy | 1237 | 818 | 5699 | 16.0% |
| status | 178 | 20 | 7556 | 2.3% |

## Events by combination of missing display-rule fields (date, venue, name, performers)

| req_missing | events |
|---|---|
| none | 3422 |
| performers | 1788 |
| name + performers | 833 |
| name | 620 |
| name + performers + date + venue_name | 395 |
| name + performers + venue_name | 389 |
| venue_name | 120 |
| performers + venue_name | 103 |
| date | 48 |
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
| name + performers + date + start + doors + end + venue_name + room + ticket_url + info_url + price + age_policy + status | 371 |
| doors + end + room + ticket_url + info_url + age_policy + status | 356 |
| name + doors + end + room + ticket_url + price + age_policy + status | 351 |
| name + performers + doors + end + room + ticket_url + age_policy + status | 302 |
| doors + end + room + ticket_url + info_url + price + age_policy + status | 299 |
| doors + end + room + ticket_url + price + age_policy + status | 248 |
| name + performers + doors + end + venue_name + room + ticket_url + age_policy + status | 241 |
| room + age_policy + status | 219 |
| doors + room + age_policy + status | 181 |
| performers + doors + end + room + ticket_url + info_url + age_policy + status | 176 |
| performers + room + age_policy + status | 165 |
| doors + end + room + age_policy + status | 132 |

## Map fit

| fit_class | events |
|---|---|
| fit | 1683 |
| likely_fit | 921 |
| borderline | 1526 |
| unlikely_fit | 2541 |
| out | 1083 |

Out / unlikely_fit by category:

| fit_category | events |
|---|---|
| other | 1914 |
| DJ non-vinyl | 524 |
| comedy | 256 |
| outside NYC | 225 |
| class/workshop | 189 |
| theatre | 112 |
| grey area | 78 |
| social/networking | 70 |
| market | 69 |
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
| displayable | 1861 |
| fit | 1561 |
| missing fields | 743 |
| missing fields + fit | 3589 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 7143 | 1857 | 1539 | 708 | 3039 |
| parent_series | 369 | 0 | 0 | 0 | 369 |
| listing_only | 149 | 0 | 3 | 12 | 134 |
| parent_festival | 93 | 4 | 19 | 23 | 47 |

Fit class by event kind:

| event_kind | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| listing_only | 46 | 0 | 12 | 45 | 46 |
| parent_festival | 9 | 24 | 3 | 24 | 33 |
| parent_series | 0 | 0 | 0 | 0 | 369 |
| performance | 1471 | 1659 | 906 | 1014 | 2093 |

### By source mix

| multi | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| single-source | 5440 | 665 | 1082 | 501 | 3192 |
| multi-source | 2314 | 1196 | 479 | 242 | 397 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 355 | 1161 | 277 | 243 | 278 |
| single-source | 1171 | 522 | 644 | 840 | 2263 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| donyc | 1680 | 567 | 669 | 124 | 320 |
| allevents | 1372 | 160 | 140 | 141 | 931 |
| eventbrite_api | 706 | 1 | 11 | 3 | 691 |
| dice | 646 | 143 | 214 | 48 | 241 |
| nycjazzrecord | 639 | 508 | 4 | 123 | 4 |
| venue_site | 575 | 283 | 157 | 59 | 76 |
| songkick | 506 | 88 | 10 | 49 | 359 |
| eventbrite | 433 | 4 | 126 | 13 | 290 |
| resident_advisor | 258 | 1 | 150 | 1 | 106 |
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
| allevents | 230 | 184 | 117 | 154 | 687 |
| amny_events | 2 | 0 | 0 | 1 | 9 |
| brooklynpaper_events | 0 | 1 | 2 | 1 | 11 |
| classicalvoice | 0 | 2 | 1 | 0 | 0 |
| clubfreetime | 69 | 79 | 33 | 0 | 25 |
| dice | 105 | 136 | 55 | 155 | 195 |
| donyc | 478 | 573 | 118 | 136 | 375 |
| eventbrite | 29 | 11 | 6 | 49 | 338 |
| eventbrite_api | 11 | 1 | 3 | 322 | 369 |
| humanitix | 0 | 0 | 0 | 0 | 2 |
| humanitix_events | 0 | 1 | 0 | 0 | 5 |
| jambase | 1 | 4 | 3 | 0 | 0 |
| nyc_permitted_events | 0 | 8 | 2 | 0 | 3 |
| nycgovparks_events | 2 | 0 | 0 | 0 | 3 |
| nycjazzrecord | 8 | 384 | 247 | 0 | 0 |
| nycnoise | 14 | 24 | 76 | 16 | 4 |
| ohmyrockness | 81 | 8 | 43 | 8 | 4 |
| partiful | 2 | 0 | 0 | 1 | 3 |
| resident_advisor | 8 | 0 | 2 | 215 | 33 |
| salsavida | 12 | 0 | 1 | 0 | 3 |
| songkick | 354 | 102 | 35 | 5 | 10 |
| venue_site | 120 | 165 | 177 | 20 | 93 |

### By borough (dedupe stage; known to be unreliable outside NYC)

| borough | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| Manhattan | 4779 | 1477 | 894 | 523 | 1885 |
| Brooklyn | 1963 | 336 | 571 | 162 | 894 |
| unknown | 474 | 1 | 5 | 3 | 465 |
| Queens | 423 | 43 | 86 | 40 | 254 |
| Bronx | 64 | 2 | 3 | 13 | 46 |
| Staten Island | 51 | 2 | 2 | 2 | 45 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W50 | 2130 | 492 | 456 | 252 | 930 |
| W49 | 2041 | 452 | 448 | 199 | 942 |
| W51 | 1714 | 470 | 372 | 173 | 699 |
| W52 | 884 | 288 | 169 | 79 | 348 |
| W53 | 616 | 159 | 116 | 40 | 301 |
| no date | 369 | 0 | 0 | 0 | 369 |
