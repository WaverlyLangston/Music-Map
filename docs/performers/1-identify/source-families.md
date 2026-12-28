# Source families (performer stage)

Two sources are **independent** for performer link evidence only if they are in different families. Families group sources that copy or syndicate each other, measured on the December 2026 data (`python -m musicmap.performers.families`).

## Measured overlap (source pairs with common events)

`same_desc` / `same_ticket` / `same_names`: share of common events where both sources carry the identical description hash / ticket URL / performer-name list. `shared_anchor_links`: identical (name, identity link) pairs.

| a                | b                |   common_events |   share_of_smaller |   same_desc |   same_ticket |   same_names |   shared_anchor_links |
|:-----------------|:-----------------|----------------:|-------------------:|------------:|--------------:|-------------:|----------------------:|
| eventbrite       | eventbrite_api   |            1966 |          0.854411  |       0.064 |         0.892 |        0.038 |                     0 |
| donyc            | venue_site       |            1176 |          0.459375  |       0     |         0.039 |        0.391 |                     9 |
| songkick         | venue_site       |            1102 |          0.583377  |       0     |         0     |        0.415 |                     0 |
| donyc            | songkick         |             697 |          0.368978  |       0     |         0     |        0.532 |                     0 |
| nycjazzrecord    | venue_site       |             527 |          0.450427  |       0     |         0     |        0.133 |                     0 |
| donyc            | ohmyrockness     |             452 |          0.67162   |       0     |         0.028 |        0.631 |                     0 |
| ohmyrockness     | songkick         |             451 |          0.670134  |       0     |         0     |        0.586 |                     0 |
| allevents        | eventbrite_api   |             445 |          0.248187  |       0     |         0     |        0     |                     0 |
| ohmyrockness     | venue_site       |             421 |          0.625557  |       0     |         0.331 |        0.482 |                     0 |
| allevents        | venue_site       |             413 |          0.23034   |       0     |         0     |        0.007 |                     0 |
| allevents        | eventbrite       |             384 |          0.214166  |       0     |         0     |        0.012 |                     0 |
| dice             | donyc            |             357 |          0.551777  |       0     |         0.011 |        0.405 |                     0 |
| allevents        | songkick         |             320 |          0.178472  |       0     |         0     |        0.014 |                     0 |
| allevents        | donyc            |             310 |          0.172895  |       0     |         0     |        0.009 |                     0 |
| eventbrite_api   | venue_site       |             310 |          0.0706311 |       0     |         0.863 |        0.013 |                     0 |
| dice             | venue_site       |             288 |          0.445131  |       0.33  |         0.083 |        0.396 |                     0 |
| dice             | songkick         |             226 |          0.349304  |       0     |         0     |        0.54  |                     0 |
| donyc            | eventbrite_api   |             214 |          0.0835937 |       0     |         0     |        0.018 |                     0 |
| donyc            | eventbrite       |             209 |          0.0908301 |       0     |         0.394 |        0.238 |                     0 |
| eventbrite       | venue_site       |             170 |          0.0738809 |       0     |         0.24  |        0.106 |                     0 |
| dice             | ohmyrockness     |             163 |          0.251932  |       0     |         0.073 |        0.415 |                     0 |
| nycjazzrecord    | songkick         |             158 |          0.135043  |       0     |         0     |        0.12  |                     0 |
| eventbrite_api   | resident_advisor |             155 |          0.281307  |       0.012 |         0     |        0.047 |                     0 |
| eventbrite       | resident_advisor |             131 |          0.23775   |       0     |         0     |        0.137 |                     0 |
| donyc            | resident_advisor |             117 |          0.212341  |       0     |         0.103 |        0.308 |                     0 |
| allevents        | ohmyrockness     |             110 |          0.163447  |       0     |         0     |        0.016 |                     0 |
| dice             | resident_advisor |             108 |          0.196007  |       0.278 |         0     |        0.315 |                     0 |
| eventbrite_api   | songkick         |             104 |          0.0550556 |       0     |         0     |        0.01  |                     0 |
| resident_advisor | venue_site       |              95 |          0.172414  |       0     |         0.021 |        0.221 |                     0 |
| eventbrite       | songkick         |              88 |          0.0465855 |       0     |         0     |        0.644 |                     0 |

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
