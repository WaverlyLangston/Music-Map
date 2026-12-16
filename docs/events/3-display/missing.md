# Event display — missing data and map fit

Generated from `data/eventdisplay/event_display.parquet` (7,775 events). Shown = displayed at or above the field threshold; hidden = a value is stored but below threshold; missing = no candidate value from any source.

## Field coverage

| field | shown | hidden (stored) | missing | shown % |
|---|---|---|---|---|
| name | 5505 | 1895 | 375 | 70.8% |
| performers | 4220 | 511 | 3044 | 54.3% |
| date | 7316 | 87 | 372 | 94.1% |
| start | 7034 | 221 | 520 | 90.5% |
| doors | 1201 | 3 | 6571 | 15.4% |
| end | 1765 | 2272 | 3738 | 22.7% |
| venue_name | 6743 | 602 | 430 | 86.7% |
| room | 673 | 0 | 7102 | 8.7% |
| ticket_url | 3733 | 2017 | 2025 | 48.0% |
| info_url | 5425 | 1610 | 740 | 69.8% |
| price | 4051 | 53 | 3671 | 52.1% |
| age_policy | 1288 | 781 | 5706 | 16.6% |
| status | 181 | 20 | 7574 | 2.3% |

## Events by combination of missing display-rule fields (date, venue, name, performers)

| req_missing | events |
|---|---|
| none | 3408 |
| performers | 1820 |
| name + performers | 836 |
| name | 618 |
| name + performers + date + venue_name | 398 |
| name + performers + venue_name | 388 |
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
| performers + doors + room + age_policy + status | 568 |
| name + performers + doors + end + room + ticket_url + price + age_policy + status | 437 |
| doors + end + room + price + age_policy + status | 379 |
| name + performers + date + start + doors + end + venue_name + room + ticket_url + info_url + price + age_policy + status | 374 |
| doors + end + room + ticket_url + info_url + age_policy + status | 358 |
| name + doors + end + room + ticket_url + price + age_policy + status | 349 |
| doors + end + room + ticket_url + info_url + price + age_policy + status | 305 |
| name + performers + doors + end + room + ticket_url + age_policy + status | 302 |
| doors + end + room + ticket_url + price + age_policy + status | 249 |
| name + performers + doors + end + venue_name + room + ticket_url + age_policy + status | 241 |
| room + age_policy + status | 195 |
| doors + room + age_policy + status | 181 |
| performers + doors + end + room + ticket_url + info_url + age_policy + status | 181 |
| performers + room + age_policy + status | 160 |
| doors + end + room + age_policy + status | 132 |

## Map fit

| fit_class | events |
|---|---|
| fit | 1678 |
| likely_fit | 915 |
| borderline | 1518 |
| unlikely_fit | 2577 |
| out | 1087 |

Out / unlikely_fit by category:

| fit_category | events |
|---|---|
| other | 1948 |
| DJ non-vinyl | 529 |
| comedy | 256 |
| outside NYC | 225 |
| class/workshop | 190 |
| theatre | 113 |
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
| displayable | 1847 |
| fit | 1561 |
| missing fields | 746 |
| missing fields + fit | 3621 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 7159 | 1843 | 1539 | 709 | 3068 |
| parent_series | 372 | 0 | 0 | 0 | 372 |
| listing_only | 152 | 0 | 3 | 15 | 134 |
| parent_festival | 92 | 4 | 19 | 22 | 47 |

Fit class by event kind:

| event_kind | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| listing_only | 46 | 0 | 15 | 45 | 46 |
| parent_festival | 9 | 23 | 3 | 24 | 33 |
| parent_series | 0 | 0 | 0 | 0 | 372 |
| performance | 1463 | 1655 | 897 | 1018 | 2126 |

### By source mix

| multi | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| single-source | 5458 | 653 | 1078 | 507 | 3220 |
| multi-source | 2317 | 1194 | 483 | 239 | 401 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 359 | 1158 | 275 | 243 | 282 |
| single-source | 1159 | 520 | 640 | 844 | 2295 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| donyc | 1680 | 567 | 668 | 123 | 322 |
| allevents | 1372 | 161 | 139 | 141 | 931 |
| eventbrite_api | 706 | 1 | 11 | 3 | 691 |
| dice | 646 | 147 | 214 | 44 | 241 |
| nycjazzrecord | 636 | 502 | 4 | 126 | 4 |
| venue_site | 595 | 267 | 161 | 65 | 102 |
| songkick | 508 | 91 | 10 | 48 | 359 |
| eventbrite | 434 | 4 | 126 | 13 | 291 |
| resident_advisor | 256 | 1 | 148 | 1 | 106 |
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
| allevents | 230 | 183 | 119 | 154 | 686 |
| amny_events | 2 | 0 | 0 | 1 | 9 |
| brooklynpaper_events | 0 | 1 | 2 | 1 | 11 |
| classicalvoice | 0 | 2 | 1 | 0 | 0 |
| clubfreetime | 69 | 79 | 33 | 0 | 25 |
| dice | 103 | 137 | 54 | 155 | 197 |
| donyc | 474 | 574 | 116 | 136 | 380 |
| eventbrite | 29 | 11 | 6 | 50 | 338 |
| eventbrite_api | 11 | 1 | 3 | 322 | 369 |
| humanitix | 0 | 0 | 0 | 0 | 2 |
| humanitix_events | 0 | 1 | 0 | 0 | 5 |
| jambase | 1 | 4 | 3 | 0 | 0 |
| nyc_permitted_events | 0 | 8 | 2 | 0 | 3 |
| nycgovparks_events | 2 | 0 | 0 | 0 | 3 |
| nycjazzrecord | 8 | 378 | 250 | 0 | 0 |
| nycnoise | 14 | 24 | 76 | 16 | 4 |
| ohmyrockness | 81 | 8 | 43 | 8 | 4 |
| partiful | 2 | 0 | 0 | 1 | 3 |
| resident_advisor | 8 | 0 | 2 | 213 | 33 |
| salsavida | 12 | 0 | 1 | 0 | 3 |
| songkick | 354 | 105 | 34 | 5 | 10 |
| venue_site | 118 | 162 | 170 | 25 | 120 |

### By borough (dedupe stage; known to be unreliable outside NYC)

| borough | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| Manhattan | 4766 | 1456 | 887 | 526 | 1897 |
| Brooklyn | 1992 | 342 | 576 | 163 | 911 |
| unknown | 477 | 1 | 5 | 3 | 468 |
| Queens | 425 | 44 | 88 | 39 | 254 |
| Bronx | 64 | 2 | 3 | 13 | 46 |
| Staten Island | 51 | 2 | 2 | 2 | 45 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W50 | 2132 | 494 | 456 | 250 | 932 |
| W49 | 2022 | 436 | 444 | 198 | 944 |
| W51 | 1725 | 468 | 372 | 176 | 709 |
| W52 | 897 | 287 | 171 | 81 | 358 |
| W53 | 627 | 162 | 118 | 41 | 306 |
| no date | 372 | 0 | 0 | 0 | 372 |
