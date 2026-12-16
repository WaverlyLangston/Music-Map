# Source families (performer stage)

Two sources are **independent** for performer link evidence only if they are in different families. Families group sources that copy or syndicate each other, measured on the December 2026 data (`python -m musicmap.performers.families`).

## Measured overlap (source pairs with common events)

`same_desc` / `same_ticket` / `same_names`: share of common events where both sources carry the identical description hash / ticket URL / performer-name list. `shared_anchor_links`: identical (name, identity link) pairs.

| a                | b                |   common_events |   share_of_smaller |   same_desc |   same_ticket |   same_names |   shared_anchor_links |
|:-----------------|:-----------------|----------------:|-------------------:|------------:|--------------:|-------------:|----------------------:|
| songkick         | venue_site       |             566 |          0.398872  |       0     |         0     |        0.462 |                     0 |
| donyc            | songkick         |             525 |          0.369979  |       0     |         0     |        0.592 |                     0 |
| donyc            | venue_site       |             459 |          0.24878   |       0     |         0.008 |        0.495 |                     1 |
| eventbrite       | eventbrite_api   |             404 |          0.918182  |       0.027 |         0.626 |        0.066 |                     0 |
| donyc            | ohmyrockness     |             384 |          0.686941  |       0     |         0.028 |        0.651 |                     0 |
| ohmyrockness     | songkick         |             378 |          0.676208  |       0     |         0     |        0.608 |                     0 |
| dice             | donyc            |             262 |          0.551579  |       0     |         0.01  |        0.5   |                     0 |
| allevents        | songkick         |             235 |          0.280765  |       0     |         0     |        0.023 |                     0 |
| allevents        | donyc            |             197 |          0.235364  |       0     |         0     |        0.023 |                     0 |
| donyc            | eventbrite_api   |             153 |          0.0829268 |       0     |         0     |        0.013 |                     0 |
| allevents        | venue_site       |             153 |          0.182796  |       0     |         0     |        0.006 |                     0 |
| dice             | songkick         |             151 |          0.317895  |       0     |         0     |        0.557 |                     0 |
| donyc            | eventbrite       |             151 |          0.343182  |       0     |         0.587 |        0.265 |                     0 |
| ohmyrockness     | venue_site       |             141 |          0.252236  |       0     |         0.42  |        0.524 |                     0 |
| allevents        | eventbrite_api   |             134 |          0.160096  |       0     |         0     |        0     |                     0 |
| dice             | venue_site       |             120 |          0.252632  |       0.455 |         0.068 |        0.5   |                     0 |
| dice             | ohmyrockness     |             108 |          0.227368  |       0     |         0.096 |        0.459 |                     0 |
| allevents        | ohmyrockness     |              99 |          0.177102  |       0     |         0     |        0.029 |                     0 |
| eventbrite       | venue_site       |              92 |          0.209091  |       0     |         0     |        0.033 |                     0 |
| eventbrite_api   | venue_site       |              92 |          0.045977  |       0     |         0.989 |        0     |                     0 |
| eventbrite_api   | resident_advisor |              85 |          0.309091  |       0     |         0     |        0.119 |                     0 |
| allevents        | eventbrite       |              82 |          0.186364  |       0     |         0     |        0.032 |                     0 |
| dice             | resident_advisor |              78 |          0.283636  |       0.465 |         0     |        0.5   |                     0 |
| donyc            | resident_advisor |              73 |          0.265455  |       0     |         0     |        0.438 |                     0 |
| resident_advisor | songkick         |              57 |          0.207273  |       0     |         0     |        0.491 |                     0 |
| eventbrite_api   | songkick         |              55 |          0.0387597 |       0     |         0     |        0.018 |                     0 |
| eventbrite       | songkick         |              47 |          0.106818  |       0     |         0     |        0.76  |                     0 |
| ohmyrockness     | resident_advisor |              46 |          0.167273  |       0     |         0.128 |        0.574 |                     0 |
| eventbrite_api   | ohmyrockness     |              45 |          0.0805009 |       0     |         0.222 |        0.022 |                     0 |
| eventbrite       | ohmyrockness     |              41 |          0.0931818 |       0     |         0.114 |        0.727 |                     0 |

## Families used

| source                | family        |
|:----------------------|:--------------|
| donyc                 | donyc         |
| songkick              | songkick      |
| resident_advisor      | dice_ra       |
| dice                  | dice_ra       |
| eventbrite            | eventbrite    |
| eventbrite_api        | eventbrite    |
| nycjazzrecord         | nycjazzrecord |
| ohmyrockness          | ohmyrockness  |
| nycnoise              | nycnoise      |
| jambase               | jambase       |
| brooklynpaper_events  | brooklynpaper |
| fetch:dice_artist     | dice_ra       |
| fetch:songkick_artist | songkick      |
| fetch:donyc_artist    | donyc         |
| fetch:musicbrainz     | musicbrainz   |

Fetched pages count as their platform's family (a Dice artist page is family `dice`). Pages fetched from the performer's own anchors (website, Bandcamp, SoundCloud, Spotify) are never counted as sources; they supply **reciprocity** and the **name on page**.
