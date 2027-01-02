# Master source list

_Generated 2027-01-02 by `python -m musicmap.sources` from each stage's run table and outputs; data: `data/sources/master_sources.parquet`. Edit sources in code (collectors), not here._

**64 sources in use** on 37 sites; 74 more were tried and are blocked, skipped, empty or waiting for a key (last section). Performer identity links are counted per site (performer websites, Spotify, …), not per performer; the links themselves live in the performer datasets.

Columns per process — **Venues:** obs = observations · venues = venues it is part of (music candidates / core) · shown = display values that cite it. **Events:** obs = observations kept · events = unique events (share also seen elsewhere) · displayable · on map · shown = display values that cite it. **Performers:** sightings = name–link sightings · anchors = identity links of confirmed performers · cards = links shown. **Linking:** event-site venue ids seen on mapped events (highly certain / conflict).

| Site | Source | Used in | Fields pulled | Venues: obs · venues (music/core) · shown | Events: obs · events (multi) · displayable · map · shown | Performers | Linking ids |
|---|---|---|---|---|---|---|---|
| allevents | `allevents` | events | E: name, date, venue, performers, venue address, ticket link, price |  | 1,677 · 1,632 (61%) · 551 · 515 · 5,142 |  |  |
| amny.com | `amny_events` | events | E: name, date, venue, start, venue id, venue address, ticket link, price, description |  | 52 · 50 (10%) · 0 · 0 · 128 |  |  |
| Bandcamp | `bandcamp` | performers | P: identity link, name styling, platform id |  |  | 69 anchors · 66 cards |  |
| bigapplejazz.com | `bigapplejazz` | venues | V: name, address+pin, BIN, phone, website, music evidence | 97 · 81 (81/43) · 217 |  |  |  |
| brooklynpaper.com | `brooklynpaper_events` | events | E: name, date, venue, start, performers, venue id, venue address, ticket link, price, description |  | 179 · 170 (39%) · 29 · 28 · 848 |  |  |
| cityparksfoundation.org | `cityparks_foundation` | venues | V: name, address+pin, BIN, music evidence | 8 · 2 (2/0) · 2 |  |  |  |
| classicalvoiceamerica.org | `classicalvoice` | events | E: name, date, venue, description |  | 6 · 6 (0%) · 0 · 0 · 18 |  |  |
| clubfreetime.com | `clubfreetime` | events | E: name, date, venue, start, venue address, price, description |  | 127 · 127 (0%) · 0 · 0 · 503 |  |  |
| Dice | `dice` | events,linking,performers,venues | V: name, address+pin, BIN, phone, website, music evidence; E: name, date, venue, start, doors, performers, performer links/ids, venue id, venue address, ticket link, price, description; P: performer names, performer links; L: venue id | 916 · 650 (650/342) · 1,106 | 945 · 942 (78%) · 450 · 439 · 8,279 | 1,148 sightings | 68 (34/1) |
| Dice | `dice_browse` | venues | V: name, address+pin, BIN, music evidence | 5 · 5 (5/5) · 3 |  |  |  |
| dodiy.org | `dodiy` | venues | V: name, website, music evidence | 9 · 8 (8/1) · 5 |  |  |  |
| DoNYC | `donyc` | events,linking,performers,venues | V: name, address+pin, BIN, phone, website, music evidence; E: name, date, venue, start, performers, performer links/ids, venue id, venue address, ticket link, price, genre, description; P: performer names, performer links; L: venue id | 845 · 778 (677/482) · 1,681 | 2,634 · 2,589 (66%) · 1,429 · 1,389 · 15,467 | 9,190 sightings | 123 (83/8) |
| DoNYC | `donyc_sitemap` | venues | V: name, address+pin, BIN, phone, website, music evidence | 917 · 881 (520/364) · 1,228 |  |  |  |
| Eventbrite | `eventbrite` | events,linking,performers | E: name, date, venue, start, performers, performer links/ids, venue id, venue address, ticket link, price, description; P: performer names, performer links; L: venue id |  | 1,361 · 1,350 (92%) · 338 · 316 · 10,433 | 463 sightings | 398 (15/0) |
| Eventbrite | `eventbrite_api` | events | E: name, date, venue, start, doors, performers, venue id, venue address, ticket link, price, description |  | 8,588 · 8,028 (22%) · 479 · 443 · 65,107 |  |  |
| Eventbrite | `eventbrite_search` | venues | V: name, address+pin, BIN, music evidence | 360 · 312 (312/184) · 534 |  |  |  |
| Humanitix | `humanitix_events` | events | E: name, date, venue, start, performers, venue address, ticket link, price, description |  | 10 · 10 (20%) · 0 · 0 · 78 |  |  |
| IRS | `irs_eo_bmf` | venues | V: name, address+pin, BIN, music evidence | 4,308 · 3,779 (1,652/0) · 1,543 |  |  |  |
| JamBase | `jambase` | events,performers | E: name, date, venue, start, doors, performers, performer links/ids, venue address, ticket link, price, description; P: performer names, performer links |  | 30 · 30 (87%) · 27 · 26 · 205 | 97 sightings |  |
| MusicBrainz | `musicbrainz` | performers,venues | V: name, address+pin, BIN, website, music evidence; P: name collisions, url relations | 2,887 · 2,762 (2,762/489) · 2,142 |  |  |  |
| NY State Open Data | `nys_dos_corps` | venues | V: name, music evidence | 95,975 ·  (/) · 526 |  |  |  |
| NY State Open Data | `nysca_grants` | venues | V: name, music evidence | 3,508 · 1,855 (704/0) · 967 |  |  |  |
| NY State Open Data | `nysla_active` | venues | V: name, address+pin, BIN, music evidence | 25,264 · 22,166 (1,916/1,460) · 4,076 |  |  |  |
| NY State Open Data | `nysla_inactive` | venues | V: name, address+pin, BIN, music evidence | 30,213 · 27,597 (1,223/575) · 1,794 |  |  |  |
| NY State Open Data | `nysla_pending` | venues | V: name, address+pin, BIN, music evidence | 1,830 · 1,775 (71/41) · 130 |  |  |  |
| ny.com | `nycom` | venues | V: name, address+pin, BIN, phone, website, music evidence | 51 · 51 (51/29) · 121 |  |  |  |
| NYC Jazz Record | `nycjazzrecord` | events,venues | V: name, address+pin, BIN, phone, website, music evidence; E: name, date, venue, start, performers, price | 150 · 145 (145/128) · 501 | 1,170 · 1,170 (54%) · 937 · 837 · 5,875 |  |  |
| NYC Noise | `nycnoise` | events | E: name, date, venue, start, performers, ticket link, description |  | 165 · 164 (53%) · 96 · 58 · 965 |  |  |
| NYC Open Data | `dcla_cig` | venues | V: name, music evidence | 414 · 13 (1/0) · 20 |  |  |  |
| NYC Open Data | `dcla_orgs` | venues | V: name, address+pin, BIN, phone, music evidence | 2,535 · 1,752 (649/0) · 1,935 |  |  |  |
| NYC Open Data | `dcla_programs` | venues | V: name, music evidence | 14,473 · 1,174 (144/0) · 351 |  |  |  |
| NYC Open Data | `dcwp_historical` | venues | V: name, address+pin, BIN, phone, music evidence | 11,697 · 4,497 (721/154) · 542 |  |  |  |
| NYC Open Data | `dcwp_issued` | venues | V: name, address+pin, BIN, phone | 5,524 · 149 (25/18) · 63 |  |  |  |
| NYC Open Data | `dob_jobs_bis` | venues | V: name, address+pin, BIN | 54,133 ·  (/) · 850 |  |  |  |
| NYC Open Data | `dohmh` | venues | V: name, address+pin, BIN, phone | 31,786 · 30,662 (1,962/1,618) · 5,482 |  |  |  |
| NYC Open Data | `library_computer_centers` | venues | V: name, address+pin, BIN, phone, music evidence | 411 · 218 (15/12) · 38 |  |  |  |
| NYC Open Data | `march_inspections` | venues | V: name | 55 ·  (/) ·  |  |  |  |
| NYC Open Data | `nyc_permitted_events` | events,venues | V: name, address+pin, BIN, music evidence; E: name, date, venue, start, venue address | 1,107 · 1,105 (317/0) · 317 | 8 · 8 (0%) · 0 · 0 · 8 |  |  |
| NYC Open Data | `nyc_permitted_events_hist` | venues | V: name, address+pin, BIN, music evidence | 145,981 · 64,765 (5,385/0) · 4,521 |  |  |  |
| NYC Open Data | `nycgovparks_events` | events | E: name, date, venue, price, description |  | 4 · 4 (25%) · 0 · 0 · 7 |  |  |
| NYC Open Data | `nycha_facilities` | venues | V: name, address+pin, BIN, music evidence | 441 · 367 (9/3) · 15 |  |  |  |
| NYC Open Data | `parks_events_archive` | venues | V: name, address+pin, BIN, music evidence | 4,069 · 3,807 (969/92) · 383 |  |  |  |
| NYC Open Data | `parks_events_upcoming` | venues | V: name, music evidence | 265 · 237 (43/7) · 11 |  |  |  |
| NYC Open Data | `parks_permit_areas` | venues | V: name, music evidence | 3,370 · 3,336 (74/0) ·  |  |  |  |
| NYC Open Data | `parks_structures` | venues | V: name, BIN, music evidence | 92 · 83 (25/3) · 6 |  |  |  |
| NYC Open Data | `queens_library` | venues | V: name, address+pin, BIN, phone | 66 · 65 (5/0) · 1 |  |  |  |
| NYC Open Data | `sidewalk_cafe_hist` | venues | V: name, address+pin, BIN | 324 · 320 (16/12) · 31 |  |  |  |
| Oh My Rockness | `ohmyrockness` | events,linking,venues | V: name, address+pin, BIN, music evidence; E: name, date, venue, start, performers, venue id, venue address, ticket link; L: venue id | 2,317 · 2,259 (2,259/535) · 1,034 | 716 · 715 (92%) · 598 · 584 · 3,870 |  | 91 (54/2) |
| OpenStreetMap | `osm` | venues | V: name, address+pin, BIN, phone, website, music evidence | 8,711 · 8,592 (2,118/1,626) · 5,476 |  |  |  |
| Overture Maps | `overture` | venues | V: name, address+pin, BIN, phone, website, music evidence | 89,809 · 85,249 (17,700/5,478) · 29,715 |  |  |  |
| Partiful | `partiful` | events | E: name, date, venue, start, performers, venue address, ticket link, price, description |  | 9 · 9 (11%) · 1 · 1 · 56 |  |  |
| Performer websites | `performer_websites` | performers | P: identity link, name styling, bio pointer |  |  | 186 anchors · 199 cards |  |
| Resident Advisor | `resident_advisor` | events,linking,performers | E: name, date, venue, start, performers, performer links/ids, venue id, venue address, ticket link, price, genre, description; P: performer names, performer links; L: venue id |  | 746 · 740 (59%) · 350 · 296 · 4,784 | 5,173 sightings | 70 (22/0) |
| salsavida.com | `salsavida` | events | E: name, date, venue, start, performers, venue address, ticket link, price, description |  | 17 · 17 (0%) · 0 · 0 · 76 |  |  |
| Songkick | `songkick` | events,performers,venues | V: name, address+pin, BIN, website, music evidence; E: name, date, venue, start, performers, performer links/ids, venue address, ticket link, description; P: performer names, performer links | 239 · 206 (206/153) · 429 | 1,933 · 1,891 (77%) · 1,342 · 1,307 · 9,381 | 13,456 sightings |  |
| SoundCloud | `soundcloud` | performers | P: identity link, name styling, platform id |  |  | 1 anchors · 2 cards |  |
| Spotify | `spotify` | performers | P: identity link, name styling, platform id |  |  | 16 anchors · 16 cards |  |
| TicketWeb | `ticketweb_events` | events | E: name, date, venue, start, performers, venue id, venue address, ticket link, price, description |  | 1,369 · 1,369 (91%) · 1,233 · 1,225 · 9,930 |  |  |
| Time Out | `timeout` | venues | V: name, address+pin, BIN, music evidence | 49 · 48 (48/27) · 66 |  |  |  |
| Venue websites | `venue_sites` | venues | V: name, address+pin, BIN, phone, website, music evidence | 46,104 · 43,176 (16,034/5,415) · 20,482 |  |  |  |
| Venue websites (accepted collectors, docs/venuesites) | `venue_site` | performers | P: performer names, performer links |  |  | 333 sightings |  |
| Wikipedia | `wikipedia` | venues | V: name, address+pin, BIN, website, music evidence | 1,220 · 611 (611/108) · 502 |  |  |  |
| YouTube | `youtube` | performers | P: identity link, name styling, platform id |  |  | 148 anchors · 136 cards |  |
| nan | `nan` | linking | L: venue id |  |  |  | 15 (2/0) |

## Tried, not contributing

| Site | Source | Pipeline | Status | Note |
|---|---|---|---|---|
| AXS | `axs` | events,venues | blocked / blocked |  |
| bachtrack.com | `bachtrack` | events,venues | blocked / blocked |  |
| Bandsintown | `bandsintown` | events,venues | blocked / blocked |  |
| Bandsintown | `bandsintown_rest` | events | blocked |  |
| bklynlibrary.org | `bklynlibrary_calendar` | venues | blocked |  |
| bkmag.com | `bkmag` | events,venues | skipped / skipped |  |
| BrooklynVegan | `brooklynvegan` | events,venues | skipped / blocked |  |
| BrooklynVegan | `brooklynvegan_tags` | venues | blocked |  |
| Bushwick Daily | `bushwickdaily` | events,venues | skipped / skipped |  |
| Bushwick Daily | `bushwickdaily_events` | venues | blocked |  |
| edmtrain.com | `edmtrain` | events | needs_key |  |
| Etix | `etix` | events | blocked |  |
| eventworld.com | `eventworld` | venues | blocked |  |
| Fever | `fever` | events | skipped |  |
| Foursquare OS Places | `foursquare_os` | venues | skipped |  |
| Gothamist / WNYC | `gothamist_wnyc` | events,venues | skipped / skipped |  |
| Hot House Jazz | `hothousejazz` | events,venues | empty / empty |  |
| Humanitix | `humanitix` | venues | empty |  |
| hypebot.com | `hypebot_concerts` | events,venues | skipped / skipped |  |
| jazznearyou.com | `jazznearyou` | events | blocked |  |
| jazznyc.org | `jazz_nyc_org` | venues | blocked |  |
| Live Nation | `livenation` | events | skipped |  |
| livemusicproject.org | `live_music_project` | venues | blocked |  |
| MusicBrainz | `musicbrainz_api` | venues | blocked |  |
| musicofourdesire.com | `mood_musicofourdesire` | events,venues | blocked / blocked |  |
| newmusiccalendar.org | `newmusiccalendar` | venues | blocked |  |
| newyorkclassicalreview.com | `newyorkclassicalreview` | events,venues | skipped / skipped |  |
| newyorklatinculture.com | `nylatinculture` | events | skipped |  |
| nightafternight.substack.com | `night_after_night` | events,venues | blocked / blocked |  |
| nivassoc.org | `niva_directory` | venues | blocked |  |
| nonsensenyc.com | `nonsensenyc` | events,venues | empty / empty |  |
| NYC government web pages | `nyc_cecm_pages` | venues | blocked |  |
| NYC Open Data | `dob_co_bis` | venues | empty |  |
| NYC Open Data | `dob_co_now` | venues | empty |  |
| NYC Open Data | `dob_jobs_now` | venues | empty |  |
| nycclassical.com | `nycclassical_acma` | venues | empty |  |
| nycgo.com | `nycgo` | events | empty |  |
| nypl.org | `nypl_events` | venues | empty |  |
| odea.substack.com | `odea` | events | blocked |  |
| Oh My Rockness | `ohmyrockness_shows_api` | venues | blocked |  |
| Oh My Rockness | `omr_shows_api` | events | blocked |  |
| Opendate | `opendate` | events,venues | skipped / done | free, no key |
| OpenStreetMap | `overpass_api` | venues | blocked |  |
| OvationTix | `ovationtix` | events | blocked |  |
| overlookmaps.com | `overlookmaps` | events | empty |  |
| Partiful | `partiful_discover` | events | skipped |  |
| Posh | `posh` | events | done | free, no key |
| Posh | `posh_explore` | events | skipped |  |
| prekindle.com | `prekindle` | events | skipped |  |
| Resident Advisor | `resident_advisor_pages` | events | blocked |  |
| secretnyc.co | `secretnyc` | events | skipped |  |
| See Tickets | `seetickets` | venues | blocked |  |
| See Tickets | `seetickets_eventim` | events | blocked |  |
| Shotgun | `shotgun` | events,venues | blocked / blocked |  |
| showclix.com | `showclix` | events | skipped |  |
| SmallsLIVE | `smalls_mezzrow` | venues | skipped |  |
| SmallsLIVE | `smallslive` | events | skipped |  |
| theskint.com | `theskint` | events,venues | skipped / skipped |  |
| Ticket Tailor | `tickettailor` | events | skipped |  |
| TicketLeap | `ticketleap` | events | blocked |  |
| TicketWeb | `ticketweb` | events,venues | skipped / blocked |  |
| TicketWeb | `ticketweb_venues` | venues | empty |  |
| Time Out | `timeout_ny` | events | empty |  |
| Time Out | `timeout_venue_pages` | venues | partial |  |
| Tixr | `tixr` | events,venues | blocked / blocked |  |
| Universe | `universe` | events | empty |  |
| Universe | `universe_explore` | venues | empty |  |
| VenuePilot | `venuepilot` | events,venues | skipped / done | free, no key |
| villagevoice.com | `villagevoice` | events | skipped |  |
| WBGO | `wbgo` | events,venues | empty / empty |  |
| WBGO | `wbgo_calendar` | venues | empty |  |
| Wikidata | `wikidata` | venues | blocked |  |
| Wikidata | `wikidata_sparql` | venues | blocked |  |
| withfriends.co | `withfriends` | events | skipped |  |
