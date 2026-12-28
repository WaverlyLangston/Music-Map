# Master source list

_Generated 2026-12-28 by `python -m musicmap.sources` from each stage's run table and outputs; data: `data/sources/master_sources.parquet`. Edit sources in code (collectors), not here._

**61 sources in use** on 35 sites; 77 more were tried and are blocked, skipped, empty or waiting for a key (last section). Performer identity links are counted per site (performer websites, Spotify, …), not per performer; the links themselves live in the performer datasets.

Columns per process — **Venues:** obs = observations · venues = venues it is part of (music candidates / core) · shown = display values that cite it. **Events:** obs = observations kept · events = unique events (share also seen elsewhere) · displayable · on map · shown = display values that cite it. **Performers:** sightings = name–link sightings · anchors = identity links of confirmed performers · cards = links shown. **Linking:** event-site venue ids seen on mapped events (highly certain / conflict).

| Site | Source | Used in | Fields pulled | Venues: obs · venues (music/core) · shown | Events: obs · events (multi) · displayable · map · shown | Performers | Linking ids |
|---|---|---|---|---|---|---|---|
| allevents | `allevents` | events | E: name, date, venue, performers, venue address, ticket link, price |  | 1,867 ·  () ·  ·  · 2,699 |  |  |
| amny.com | `amny_events` | events | E: name, date, venue, start, venue id, venue address, ticket link, price, description |  | 46 ·  () ·  ·  · 23 |  |  |
| Bandcamp | `bandcamp` | performers | P: identity link, name styling, platform id |  |  | 57 anchors · 55 cards |  |
| bigapplejazz.com | `bigapplejazz` | venues | V: name, address+pin, BIN, phone, website, music evidence | 97 · 81 (81/39) · 208 |  |  |  |
| brooklynpaper.com | `brooklynpaper_events` | events | E: name, date, venue, start, venue id, venue address, ticket link, price, description |  | 129 ·  () ·  ·  · 24 |  |  |
| cityparksfoundation.org | `cityparks_foundation` | venues | V: name, address+pin, BIN, music evidence | 8 · 2 (2/0) · 2 |  |  |  |
| classicalvoiceamerica.org | `classicalvoice` | events | E: name, date, venue, description |  | 6 ·  () ·  ·  · 15 |  |  |
| clubfreetime.com | `clubfreetime` | events | E: name, date, venue, start, venue address, price, description |  | 106 ·  () ·  ·  · 281 |  |  |
| Dice | `dice` | events,linking,performers,venues | V: name, address+pin, BIN, phone, website, music evidence; E: name, date, venue, start, doors, performers, performer links/ids, venue id, venue address, ticket link, price, description; P: performer names, performer links; L: venue id | 916 · 628 (628/312) · 1,043 |  ·  () ·  ·  · 4,259 | 1,148 sightings | 44 (26/0) |
| Dice | `dice_browse` | venues | V: name, address+pin, BIN, music evidence | 5 · 5 (5/5) · 15 |  |  |  |
| dodiy.org | `dodiy` | venues | V: name, website, music evidence | 9 · 8 (8/1) · 4 |  |  |  |
| DoNYC | `donyc` | events,linking,performers,venues | V: name, address+pin, BIN, phone, website, music evidence; E: name, date, venue, start, performers, performer links/ids, venue id, venue address, ticket link, price, genre, description; P: performer names, performer links; L: venue id | 845 · 679 (608/416) · 1,525 | 2,617 ·  () ·  ·  · 10,784 | 5,862 sightings | 107 (68/4) |
| DoNYC | `donyc_sitemap` | venues | V: name, address+pin, BIN, phone, website, music evidence | 917 · 874 (496/334) · 1,172 |  |  |  |
| Eventbrite | `eventbrite` | events,linking,performers | E: name, date, venue, start, performers, performer links/ids, venue id, venue address, ticket link, price, description; P: performer names, performer links; L: venue id |  | 897 ·  () ·  ·  · 3,449 | 173 sightings | 224 (10/0) |
| Eventbrite | `eventbrite_api` | events | E: name, date, venue, start, doors, performers, venue id, venue address, ticket link, price, description |  | 1,000 ·  () ·  ·  · 21,440 |  |  |
| Eventbrite | `eventbrite_search` | venues | V: name, address+pin, BIN, music evidence | 360 ·  (/) ·  |  |  |  |
| Humanitix | `humanitix_events` | events | E: name, date, venue, start, venue address, ticket link, price, description |  |  ·  () ·  ·  · 8 |  |  |
| IRS | `irs_eo_bmf` | venues | V: name, address+pin, BIN, music evidence | 4,308 · 3,737 (1,629/0) · 1,534 |  |  |  |
| JamBase | `jambase` | performers | P: performer names, performer links |  |  | 58 sightings |  |
| MusicBrainz | `musicbrainz` | performers,venues | V: name, address+pin, BIN, website, music evidence; P: name collisions, url relations | 2,887 · 2,745 (2,745/473) · 2,117 |  |  |  |
| NY State Open Data | `nys_dos_corps` | venues | V: name, music evidence | 95,975 ·  (/) · 527 |  |  |  |
| NY State Open Data | `nysca_grants` | venues | V: name, music evidence | 3,508 · 1,425 (564/0) · 774 |  |  |  |
| NY State Open Data | `nysla_active` | venues | V: name, address+pin, BIN, music evidence | 25,264 · 21,939 (1,782/1,343) · 3,866 |  |  |  |
| NY State Open Data | `nysla_inactive` | venues | V: name, address+pin, BIN, music evidence | 30,213 · 27,419 (1,161/532) · 1,727 |  |  |  |
| NY State Open Data | `nysla_pending` | venues | V: name, address+pin, BIN, music evidence | 1,830 · 1,680 (60/30) · 102 |  |  |  |
| ny.com | `nycom` | venues | V: name, address+pin, BIN, phone, website, music evidence | 51 · 51 (51/29) · 119 |  |  |  |
| NYC Jazz Record | `nycjazzrecord` | venues | V: name, address+pin, BIN, phone, website, music evidence | 150 · 124 (124/106) · 432 |  |  |  |
| NYC Noise | `nycnoise` | events | E: name, date, venue, start, performers, ticket link, description |  | 165 ·  () ·  ·  · 388 |  |  |
| NYC Open Data | `dcla_cig` | venues | V: name, music evidence | 414 · 13 (1/0) · 20 |  |  |  |
| NYC Open Data | `dcla_orgs` | venues | V: name, address+pin, BIN, phone, music evidence | 2,535 · 1,752 (641/0) · 1,949 |  |  |  |
| NYC Open Data | `dcla_programs` | venues | V: name, music evidence | 14,473 · 1,174 (144/0) · 357 |  |  |  |
| NYC Open Data | `dcwp_historical` | venues | V: name, address+pin, BIN, phone, music evidence | 11,697 · 4,497 (712/144) · 524 |  |  |  |
| NYC Open Data | `dcwp_issued` | venues | V: name, address+pin, BIN, phone | 5,524 · 147 (24/17) · 63 |  |  |  |
| NYC Open Data | `dob_jobs_bis` | venues | V: name, address+pin, BIN | 54,133 ·  (/) · 824 |  |  |  |
| NYC Open Data | `dohmh` | venues | V: name, address+pin, BIN, phone | 31,786 · 30,424 (1,827/1,496) · 5,261 |  |  |  |
| NYC Open Data | `library_computer_centers` | venues | V: name, address+pin, BIN, phone, music evidence | 411 · 218 (13/10) · 30 |  |  |  |
| NYC Open Data | `march_inspections` | venues | V: name | 55 ·  (/) ·  |  |  |  |
| NYC Open Data | `nyc_permitted_events` | events,venues | V: name, address+pin, BIN, music evidence; E: name, date, venue, start, venue address | 1,107 · 897 (255/0) · 255 | 8 ·  () ·  ·  · 4 |  |  |
| NYC Open Data | `nyc_permitted_events_hist` | venues | V: name, address+pin, BIN, music evidence | 145,981 · 62,007 (5,205/0) · 4,369 |  |  |  |
| NYC Open Data | `nycha_facilities` | venues | V: name, address+pin, BIN, music evidence | 441 · 367 (7/3) · 11 |  |  |  |
| NYC Open Data | `parks_events_archive` | venues | V: name, address+pin, BIN, music evidence | 4,069 · 3,807 (966/90) · 374 |  |  |  |
| NYC Open Data | `parks_events_upcoming` | venues | V: name, music evidence | 265 · 184 (35/7) · 9 |  |  |  |
| NYC Open Data | `parks_permit_areas` | venues | V: name, music evidence | 3,370 · 3,336 (74/0) ·  |  |  |  |
| NYC Open Data | `parks_structures` | venues | V: name, BIN, music evidence | 92 · 82 (25/3) · 6 |  |  |  |
| NYC Open Data | `queens_library` | venues | V: name, address+pin, BIN, phone | 66 · 65 (5/0) · 1 |  |  |  |
| NYC Open Data | `sidewalk_cafe_hist` | venues | V: name, address+pin, BIN | 324 · 320 (16/12) · 34 |  |  |  |
| Oh My Rockness | `ohmyrockness` | events,linking,venues | V: name, address+pin, BIN, music evidence; E: name, date, venue, start, performers, venue id, venue address, ticket link; L: venue id | 2,317 · 2,254 (2,254/509) · 1,007 | 674 ·  () ·  ·  · 3,170 |  | 79 (48/1) |
| OpenStreetMap | `osm` | venues | V: name, address+pin, BIN, phone, website, music evidence | 8,711 · 8,592 (2,045/1,535) · 5,496 |  |  |  |
| Overture Maps | `overture` | venues | V: name, address+pin, BIN, phone, website, music evidence | 89,809 · 71,503 (15,849/4,942) · 28,697 |  |  |  |
| Performer websites | `performer_websites` | performers | P: identity link, name styling, bio pointer |  |  | 161 anchors · 163 cards |  |
| Resident Advisor | `resident_advisor` | events,linking,performers | E: name, date, venue, start, performers, performer links/ids, venue id, venue address, ticket link, price, genre, description; P: performer names, performer links; L: venue id |  | 553 ·  () ·  ·  · 1,767 | 3,075 sightings | 37 (10/0) |
| Songkick | `songkick` | events,performers,venues | V: name, address+pin, BIN, website, music evidence; E: name, date, venue, start, performers, performer links/ids, venue address, ticket link, description; P: performer names, performer links | 239 · 167 (167/127) · 370 | 1,930 ·  () ·  ·  · 7,107 | 8,006 sightings |  |
| SoundCloud | `soundcloud` | performers | P: identity link, name styling, platform id |  |  | 1 anchors · 1 cards |  |
| Spotify | `spotify` | performers | P: identity link, name styling, platform id |  |  | 14 anchors · 14 cards |  |
| TicketWeb | `ticketweb_events` | events | E: name, date, venue, start, performers, venue id, venue address, ticket link, price, description |  |  ·  () ·  ·  · 277 |  |  |
| Time Out | `timeout` | venues | V: name, address+pin, BIN, music evidence | 49 · 48 (48/27) · 63 |  |  |  |
| Venue websites | `venue_sites` | venues | V: name, address+pin, BIN, phone, website, music evidence | 46,104 · 39,900 (15,110/4,984) · 20,238 |  |  |  |
| Venue websites (accepted collectors, docs/venuesites) | `venue_site` | performers | P: performer names, performer links |  |  | 90 sightings |  |
| Wikipedia | `wikipedia` | venues | V: name, address+pin, BIN, website, music evidence | 1,220 · 496 (496/102) · 484 |  |  |  |
| YouTube | `youtube` | performers | P: identity link, name styling, platform id |  |  | 126 anchors · 116 cards |  |
| nan | `nan` | linking | L: venue id |  |  |  | 92 (73/0) |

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
| NYC Open Data | `nycgovparks_events` | events,venues | blocked / done | free, no key |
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
| Partiful | `partiful` | events | done | free, no key |
| Partiful | `partiful_discover` | events | skipped |  |
| Posh | `posh` | events | done | free, no key |
| Posh | `posh_explore` | events | skipped |  |
| prekindle.com | `prekindle` | events | skipped |  |
| Resident Advisor | `resident_advisor_pages` | events | blocked |  |
| salsavida.com | `salsavida` | events,venues | empty / done | free, no key |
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
