# Event display — missing data and map fit

Generated from `data/eventdisplay/event_display.parquet` (8,229 events). Shown = displayed at or above the field threshold; hidden = a value is stored but below threshold; missing = no candidate value from any source.

## Field coverage

| field | shown | hidden (stored) | missing | shown % |
|---|---|---|---|---|
| name | 6837 | 947 | 445 | 83.1% |
| performers | 4256 | 356 | 3617 | 51.7% |
| date | 7695 | 91 | 443 | 93.5% |
| start | 7502 | 172 | 555 | 91.2% |
| doors | 1646 | 8 | 6575 | 20.0% |
| end | 2747 | 1977 | 3505 | 33.4% |
| venue_name | 7399 | 380 | 450 | 89.9% |
| room | 1219 | 0 | 7010 | 14.8% |
| ticket_url | 5924 | 1106 | 1199 | 72.0% |
| info_url | 7299 | 485 | 445 | 88.7% |
| price | 4766 | 21 | 3442 | 57.9% |
| age_policy | 2106 | 368 | 5755 | 25.6% |
| status | 72 | 1 | 8156 | 0.9% |

## Events by combination of missing display-rule fields (date, venue, name, performers)

| req_missing | events |
|---|---|
| none | 3814 |
| performers | 2759 |
| name + performers + date + venue_name | 448 |
| name + performers | 371 |
| name | 369 |
| name + performers + venue_name | 176 |
| performers + venue_name | 150 |
| date | 65 |
| venue_name | 44 |
| performers + date | 19 |
| name + venue_name | 12 |
| name + performers + date | 2 |

## Most common combinations of all missing fields

| all_missing | events |
|---|---|
| performers + doors + room + age_policy + status | 1012 |
| performers + doors + room + status | 678 |
| doors + end + room + price + age_policy + status | 656 |
| name + performers + date + start + doors + end + venue_name + room + ticket_url + info_url + price + age_policy + status | 443 |
| end + status | 404 |
| doors + end + room + ticket_url + price + age_policy + status | 361 |
| performers + doors + end + room + age_policy + status | 353 |
| doors + end + price + age_policy + status | 262 |
| name + doors + end + room + ticket_url + price + age_policy + status | 248 |
| room + status | 227 |
| doors + end + room + age_policy + status | 206 |
| name + performers + doors + end + room + ticket_url + price + age_policy + status | 195 |
| doors + end + age_policy + status | 194 |
| room + age_policy + status | 160 |
| doors + room + age_policy + status | 134 |

## Map fit

| fit_class | events |
|---|---|
| fit | 1921 |
| likely_fit | 1126 |
| borderline | 1418 |
| unlikely_fit | 2866 |
| out | 898 |

Out / unlikely_fit by category:

| fit_category | events |
|---|---|
| other | 1624 |
| class/workshop | 521 |
| comedy | 461 |
| DJ non-vinyl | 354 |
| talk/screening | 233 |
| social/networking | 194 |
| theatre | 86 |
| fitness | 76 |
| market | 65 |
| exhibition/tour | 63 |
| grey area | 59 |
| musical | 20 |
| trivia | 8 |

## Displayable and why not

| why | events |
|---|---|
| displayable | 2659 |
| fit | 1188 |
| missing fields | 389 |
| missing fields + fit | 3993 |

### By event kind

| event_kind | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| performance | 7663 | 2657 | 1170 | 384 | 3452 |
| parent_series | 443 | 0 | 0 | 0 | 443 |
| parent_festival | 73 | 2 | 18 | 5 | 48 |
| listing_only | 50 | 0 | 0 | 0 | 50 |

Fit class by event kind:

| event_kind | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| listing_only | 28 | 0 | 0 | 9 | 13 |
| parent_festival | 21 | 1 | 6 | 26 | 19 |
| parent_series | 0 | 0 | 0 | 0 | 443 |
| performance | 1369 | 1920 | 1120 | 863 | 2391 |

### By source mix

| multi | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| single-source | 6021 | 1259 | 814 | 286 | 3662 |
| multi-source | 2208 | 1400 | 374 | 103 | 331 |

Fit class by source mix:

| multi | borderline | fit | likely_fit | out | unlikely_fit |
|---|---|---|---|---|---|
| multi-source | 245 | 1089 | 418 | 177 | 279 |
| single-source | 1173 | 832 | 708 | 721 | 2587 |

### By first source

| first_source | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| eventbrite_api | 2230 | 64 | 96 | 11 | 2059 |
| venue_site | 1558 | 1173 | 53 | 108 | 224 |
| donyc | 1403 | 586 | 593 | 50 | 174 |
| allevents | 837 | 276 | 68 | 79 | 414 |
| songkick | 688 | 346 | 15 | 51 | 276 |
| dice | 451 | 143 | 157 | 24 | 127 |
| eventbrite | 237 | 7 | 80 | 3 | 147 |
| ohmyrockness | 143 | 48 | 62 | 13 | 20 |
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
| allevents | 125 | 256 | 100 | 56 | 300 |
| amny_events | 2 | 0 | 0 | 1 | 9 |
| brooklynpaper_events | 0 | 0 | 0 | 0 | 7 |
| classicalvoice | 0 | 5 | 0 | 0 | 0 |
| clubfreetime | 44 | 11 | 10 | 0 | 6 |
| dice | 81 | 118 | 51 | 43 | 158 |
| donyc | 463 | 448 | 189 | 11 | 292 |
| eventbrite | 22 | 6 | 4 | 29 | 176 |
| eventbrite_api | 163 | 67 | 8 | 657 | 1335 |
| humanitix_events | 0 | 0 | 0 | 0 | 1 |
| nyc_permitted_events | 0 | 4 | 0 | 0 | 0 |
| nycnoise | 1 | 11 | 23 | 2 | 7 |
| ohmyrockness | 63 | 26 | 35 | 17 | 2 |
| resident_advisor | 4 | 2 | 0 | 69 | 20 |
| songkick | 267 | 309 | 97 | 4 | 11 |
| venue_site | 183 | 658 | 609 | 9 | 99 |

### By borough (dedupe stage; known to be unreliable outside NYC)

| borough | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| Manhattan | 5183 | 2278 | 705 | 235 | 1965 |
| Brooklyn | 1911 | 349 | 402 | 113 | 1047 |
| Queens | 501 | 31 | 72 | 27 | 371 |
| unknown | 453 | 0 | 2 | 6 | 445 |
| Bronx | 106 | 1 | 2 | 7 | 96 |
| Staten Island | 75 | 0 | 5 | 1 | 69 |

### By week

| week | events | displayable | fit | missing fields | missing fields + fit |
|---|---|---|---|---|---|
| W02 | 1259 | 392 | 212 | 81 | 574 |
| W01 | 1117 | 362 | 180 | 44 | 531 |
| W03 | 1111 | 413 | 143 | 54 | 501 |
| W04 | 1019 | 366 | 152 | 54 | 447 |
| W06 | 715 | 246 | 108 | 37 | 324 |
| W05 | 689 | 254 | 116 | 34 | 285 |
| W07 | 642 | 225 | 100 | 40 | 277 |
| W08 | 623 | 223 | 89 | 23 | 288 |
| W53 | 611 | 178 | 88 | 22 | 323 |
| no date | 443 | 0 | 0 | 0 | 443 |
