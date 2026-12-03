# Source families (performer stage)

Two sources are **independent** for performer link evidence only if they are in different families. Families group sources that copy or syndicate each other, measured on the December 2026 data (`python -m musicmap.performers.families`).

## Measured overlap (source pairs with common events)

`same_desc` / `same_ticket` / `same_names`: share of common events where both sources carry the identical description hash / ticket URL / performer-name list. `shared_anchor_links`: identical (name, identity link) pairs.

| a                | b                |   common_events |   share_of_smaller |   same_desc |   same_ticket |   same_names |   shared_anchor_links |
|:-----------------|:-----------------|----------------:|-------------------:|------------:|--------------:|-------------:|----------------------:|
| donyc            | songkick         |             500 |          0.392465  |       0     |         0     |        0.482 |                     0 |
| ohmyrockness     | songkick         |             352 |          0.657944  |       0     |         0     |        0.47  |                     0 |
| donyc            | ohmyrockness     |             325 |          0.607477  |       0     |         0.018 |        0.569 |                     0 |
| dice             | donyc            |             309 |          0.444604  |       0     |         0.04  |        0.374 |                     0 |
| donyc            | nycjazzrecord    |             309 |          0.315306  |       0     |         0     |        0.033 |                     0 |
| allevents        | donyc            |             231 |          0.168367  |       0     |         0     |        0     |                     0 |
| dice             | songkick         |             197 |          0.283453  |       0     |         0     |        0.474 |                     0 |
| allevents        | songkick         |             196 |          0.153846  |       0     |         0     |        0     |                     0 |
| eventbrite       | eventbrite_api   |             153 |          0.252475  |       0.036 |         0.922 |        0.042 |                     0 |
| nycjazzrecord    | songkick         |             153 |          0.156122  |       0     |         0     |        0.044 |                     0 |
| dice             | ohmyrockness     |             145 |          0.271028  |       0     |         0.295 |        0.375 |                     0 |
| allevents        | eventbrite       |             137 |          0.226073  |       0     |         0     |        0     |                     0 |
| dice             | resident_advisor |             107 |          0.210216  |       0.316 |         0     |        0.222 |                     0 |
| allevents        | ohmyrockness     |              91 |          0.170093  |       0     |         0     |        0     |                     0 |
| donyc            | resident_advisor |              84 |          0.165029  |       0     |         0.179 |        0.238 |                     0 |
| allevents        | resident_advisor |              71 |          0.139489  |       0     |         0     |        0     |                     0 |
| eventbrite_api   | resident_advisor |              69 |          0.13556   |       0     |         0     |        0     |                     0 |
| resident_advisor | songkick         |              65 |          0.127701  |       0     |         0     |        0.242 |                     0 |
| donyc            | eventbrite       |              64 |          0.105611  |       0     |         0     |        0.133 |                     0 |
| allevents        | nycjazzrecord    |              63 |          0.0642857 |       0     |         0     |        0     |                     0 |
| allevents        | eventbrite_api   |              58 |          0.0773333 |       0     |         0     |        0     |                     0 |
| donyc            | nycnoise         |              50 |          0.214592  |       0     |         0     |        0.196 |                     0 |
| nycnoise         | ohmyrockness     |              49 |          0.2103    |       0     |         0.49  |        0.347 |                     0 |
| allevents        | dice             |              49 |          0.0705036 |       0     |         0     |        0     |                     0 |
| nycjazzrecord    | nycnoise         |              45 |          0.193133  |       0     |         0     |        0.109 |                     0 |
| nycnoise         | songkick         |              43 |          0.184549  |       0     |         0     |        0.07  |                     0 |
| donyc            | eventbrite_api   |              37 |          0.0493333 |       0     |         0     |        0     |                     0 |
| dice             | nycnoise         |              37 |          0.158798  |       0     |         0.1   |        0.133 |                     0 |
| ohmyrockness     | resident_advisor |              36 |          0.0707269 |       0     |         0.361 |        0.361 |                     0 |
| jambase          | songkick         |              26 |          0.742857  |       0     |         0     |        0.536 |                     0 |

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
