# Citywide collection — sources

_Generated 2026-12-02 03:03 UTC by `python -m musicmap.collect summary`._

Total observations: **494,406** across **71** sources.

| group | source | source_type | status | observations | records_fetched | with_geocode | with_phone | with_website | with_music_evidence | runtime_s | robots | method | url | notes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | bklynlibrary_calendar | gov | skipped | 0 | 0 | 0 | 0 | 0 | 0 | 1 | allowed | re-probe only (status recorded; no collection) | https://www.bklynlibrary.org/calendar | re-probe: HTTP 200; reachable but no collector (no venue records on page) |
| A | dcla_cig | gov | done | 414 | 414 | 0 | 0 | 0 | 24 | 1 | n/a | Socrata; DCLA Cultural Institutions Group funding (CIG members) | https://data.cityofnewyork.us/d/ka27-qx5k |  |
| A | dcla_orgs | gov | done | 2535 | 2535 | 2204 | 2511 | 0 | 540 | 2 | n/a | Socrata; DCLA cultural organizations | https://data.cityofnewyork.us/d/u35m-9t32 |  |
| A | dcla_programs | gov | done | 14473 | 14473 | 0 | 0 | 0 | 1750 | 3 | n/a | Socrata; DCLA program funding grantees | https://data.cityofnewyork.us/d/y6fv-k6p7 |  |
| A | dcwp_historical | gov | done | 11697 | 11697 | 5927 | 6657 | 0 | 594 | 19 | n/a | Socrata; DCWP Historical Licenses incl. retired cabaret / public dance hall categories | https://data.cityofnewyork.us/d/m4ph-grrm | historical: kept categories ['AMUSEMENT ARCADES', 'AMUSEMENT DEVICE    FAIR', 'AUCTIONEER (NIGHT)', 'BILLIARD AND POCKET BILLIARD ROOM', 'BINGO ORGANIZATION', 'CABARET', 'CATERING', 'COMMERCIAL LESSOR   BINGO', 'GAMES OF |
| A | dcwp_issued | gov | done | 5488 | 5488 | 159 | 145 | 0 | 0 | 6 | n/a | Socrata; DCWP Issued Licenses, venue-relevant categories (cabaret, dance hall, catering, sidewalk café, amusement…) | https://data.cityofnewyork.us/d/w7w3-xahh | issued: kept categories ['Bingo Game Operator', 'Commercial Lessor - Bingo', 'Games of Chance - Bell Jar', 'Games of Chance - Las Vegas / Casino Nights', 'Games of Chance - Raffle with Net Proceeds Over $30,000', 'Games  |
| A | dob_co_bis | gov | done | 0 | 143362 | 0 | 0 | 0 | 0 | 58 | n/a | Socrata; DOB (BIS) certificates of occupancy, rows mentioning assembly groups A-1..A-5 / assembly uses | https://data.cityofnewyork.us/d/bs8b-p36w | BIS: occupancy-ish columns ['house_number']; capacity-ish [] |
| A | dob_co_now | gov | done | 0 | 84830 | 0 | 0 | 0 | 0 | 44 | n/a | Socrata; DOB NOW certificates of occupancy, assembly rows | https://data.cityofnewyork.us/d/pkdm-hqz6 | DOB NOW: occupancy-ish columns ['house_no']; capacity-ish [] |
| A | dob_jobs_bis | gov | done | 54132 | 54132 | 52150 | 0 | 0 | 40174 | 98 | n/a | Socrata; DOB (BIS) job filings with assembly occupancy (A-*) or job type PA (place of assembly) | https://data.cityofnewyork.us/d/ic3t-wcy2 | BIS: where on ['existing_occupancy', 'proposed_occupancy'] + job_type PA |
| A | dob_jobs_now | gov | empty | 0 | 0 | 0 | 0 | 0 | 0 | 3 | n/a | Socrata; DOB NOW Build job filings with assembly occupancy | https://data.cityofnewyork.us/d/w9ak-ipjd | DOB NOW: where on [] + job_type PA |
| A | dohmh | gov | done | 31486 | 31486 | 30124 | 31338 | 0 | 0 | 22 | n/a | Socrata; one row per CAMIS (latest inspection), all boroughs | https://data.cityofnewyork.us/d/43nn-pn8j |  |
| A | irs_eo_bmf | gov | done | 4261 | 125622 | 0 | 0 | 0 | 1876 | 1 | n/a | IRS Exempt Organizations BMF (NY file), NYC ZIPs, NTEE A2x/A5x/A6x | https://www.irs.gov/pub/irs-soi/eo_ny.csv |  |
| A | library_computer_centers | gov | done | 411 | 965 | 394 | 411 | 0 | 2 | 7 | n/a | Socrata; citywide public computer centers — NYPL/BPL/QPL branches (address source for all three systems) | https://data.cityofnewyork.us/d/sejx-2gn3 |  |
| A | march_inspections | gov | done | 55 | 55 | 0 | 0 | 0 | 0 | 1 | n/a | Socrata; MARCH (nightlife hotspot) inspections — establishment names/addresses | https://data.cityofnewyork.us/d/b84a-xy2t |  |
| A | nyc_cecm_pages | gov | blocked | 0 | 0 | 0 | 0 | 0 | 0 | 0 | disallowed | re-probe only (status recorded; no collection) | https://www.nyc.gov/site/cecm/permitting/permitted-events.page | robots.txt disallows |
| A | nyc_permitted_events | gov | done | 898 | 5696 | 0 | 0 | 0 | 24 | 4 | n/a | Socrata; CECM/SAPO permitted events (current), aggregated per event location | https://data.cityofnewyork.us/d/tvpp-9vvx |  |
| A | nyc_permitted_events_hist | gov | partial | 114240 | 2426223 | 0 | 0 | 0 | 9781 | 1440 | n/a | Socrata; CECM/SAPO permitted events (historical), aggregated per event location | https://data.cityofnewyork.us/d/bkfu-528j | RuntimeError: bkfu-528j -> 503: {"message":"Service unavailable","errorCode":"service-unavailable","data":{}} |
| A | nycgovparks_events | gov | blocked | 0 | 0 | 0 | 0 | 0 | 0 | 0 | allowed | re-probe only (status recorded; no collection) | https://www.nycgovparks.org/events/music | re-probe 2026-12-02: http_403 |
| A | nycha_facilities | gov | done | 441 | 441 | 415 | 0 | 0 | 1 | 1 | n/a | Socrata; NYCHA community facilities | https://data.cityofnewyork.us/d/crns-fw6u |  |
| A | nypl_events | gov | empty | 0 | 0 | 0 | 0 | 0 | 0 | 0 | allowed | re-probe only (status recorded; no collection) | https://www.nypl.org/events/calendar?keyword=concert | re-probe: HTTP 200 but listings are JavaScript-rendered / no parseable records |
| A | nys_dos_corps | gov | done | 95656 | 95656 | 0 | 0 | 0 | 10611 | 195 | n/a | Socrata; Active Corporations, NYC counties, name keyword filter (music/venue words) — approach: keyword filter | https://data.ny.gov/d/n9v6-gdp6 | approach=keyword filter on current_entity_name (county column county); 54 keywords |
| A | nysca_grants | gov | done | 2044 | 28189 | 0 | 0 | 0 | 460 | 9 | n/a | Socrata; NYS Council on the Arts grant awards, NYC counties | https://data.ny.gov/d/5q72-7g66 |  |
| A | nysla_active | gov | done | 24821 | 24821 | 0 | 0 | 0 | 509 | 8 | n/a | Socrata SODA, NYC counties | https://data.ny.gov/d/9s3h-dpkz |  |
| A | nysla_inactive | gov | done | 29998 | 29998 | 0 | 0 | 0 | 130 | 35 | n/a | Socrata SODA, NYC counties | https://data.ny.gov/d/6dg3-2z7i |  |
| A | nysla_pending | gov | done | 1727 | 1727 | 0 | 0 | 0 | 26 | 4 | n/a | Socrata SODA, NYC counties | https://data.ny.gov/d/f8i8-k2gm |  |
| A | parks_events_archive | gov | done | 4069 | 74880 | 0 | 0 | 0 | 939 | 220 | n/a | Socrata; NYC Parks events listing archive: event locations joined to event listing + categories | https://data.cityofnewyork.us/d/cpcm-i88g |  |
| A | parks_events_upcoming | gov | done | 203 | 617 | 0 | 0 | 0 | 10 | 6 | n/a | Socrata; NYC Parks public events (next 14 days), aggregated per location | https://data.cityofnewyork.us/d/w3wp-dpdi |  |
| A | parks_permit_areas | gov | done | 3370 | 3370 | 0 | 0 | 0 | 74 | 52 | n/a | Socrata; NYC Parks permit areas (event spaces), all | https://data.cityofnewyork.us/d/c5vm-g2dk |  |
| A | parks_structures | gov | done | 91 | 2860 | 0 | 0 | 0 | 18 | 4 | n/a | Socrata; NYC Parks structures filtered to bandshells / amphitheaters / stages / pavilions | https://data.cityofnewyork.us/d/n8q6-i44s |  |
| A | queens_library | gov | done | 66 | 66 | 66 | 66 | 0 | 0 | 2 | n/a | Socrata; Queens Library branches | https://data.cityofnewyork.us/d/kh3d-xhq7 |  |
| A | sidewalk_cafe_hist | gov | done | 324 | 324 | 0 | 0 | 0 | 0 | 1 | n/a | Socrata; historical sidewalk café licences & applications | https://data.cityofnewyork.us/d/qcdj-rwhu |  |
| B | foursquare_os | open_data | skipped | 0 | 0 | 0 | 0 | 0 | 0 | 0 | n/a | anonymous S3 (public bucket) parquet via DuckDB httpfs; NYC bbox + NYC ZCTAs; music-plausible categories | https://opensource.foursquare.com/os-places/ | anonymous S3 bucket lists no releases (KeyCount 0); FSQ OS Places now needs a Hugging Face account (gated) -> skipped per no-account rule |
| B | musicbrainz | reference | done | 2869 | 85125 | 0 | 0 | 808 | 2869 | 31 | n/a | JSON dump place.tar.xz (latest), NYC by coords/area/address | https://data.metabrainz.org/pub/musicbrainz/data/json-dumps/ | dump 20261128-001001 place.tar.xz 152.1 MB; dump 20261128-001001 |
| B | musicbrainz_api | reference | blocked | 0 | 0 | 0 | 0 | 0 | 0 | 1 | disallowed | re-probe only (status recorded; no collection) | https://musicbrainz.org/ws/2/place?query=area:Brooklyn&fmt=json | robots.txt disallows |
| B | osm | open_data | done | 8711 | 8711 | 0 | 3338 | 3735 | 166 | 329 | n/a | Geofabrik NY extract -> osmium extract (NYC bbox) + tags-filter -> geojsonseq; NYC by ZCTA polygon | https://download.geofabrik.de/north-america/us/new-york-latest.osm.pbf | geofabrik extract 500 MB |
| B | overpass_api | open_data | skipped | 0 | 0 | 0 | 0 | 0 | 0 | 1 | allowed | re-probe only (status recorded; no collection) | https://overpass-api.de/api/interpreter | re-probe: HTTP -1; reachable but no collector (no venue records on page) |
| B | overture | open_data | done | 74620 | 649860 | 0 | 63679 | 55125 | 5244 | 83 | n/a | overturemaps CLI download (NYC bbox, type=place), keep music-plausible categories | https://docs.overturemaps.org/guides/places/ | overture columns: ['addresses', 'basic_category', 'bbox', 'brand', 'confidence', 'emails', 'geometry', 'id', 'names', 'operating_status', 'phones', 'socials', 'sources', 'taxonomy', 'version', 'websites'] |
| B | wikidata | reference | blocked | 0 | 0 | 0 | 0 | 0 | 0 | 0 | n/a | SPARQL: subclasses of music venue/nightclub/concert hall/opera/bar/theatre/event venue/PAC; items within 32 km of NYC; kept if inside NYC ZCTAs | https://query.wikidata.org/sparql | blocked: robots at https://query.wikidata.org/sparql |
| B | wikidata_sparql | reference | blocked | 0 | 0 | 0 | 0 | 0 | 0 | 0 | disallowed | re-probe only (status recorded; no collection) | https://query.wikidata.org/sparql?query=SELECT%20%3Fx%20WHERE%20%7B%7D | robots.txt disallows |
| B | wikipedia | reference | done | 1047 | 1051 | 0 | 0 | 133 | 1047 | 2179 | n/a | /wiki/ category pages (+1 level of NYC subcategories) and each article (coords, infobox website/address/capacity, Wikidata id) | https://en.wikipedia.org/wiki/Category:Music_venues_in_New_York_City | Music_venues_in_Staten_Island -> 404; Defunct_nightclubs_in_New_York_City -> 404; Bars_in_New_York_City -> 404; Drinking_establishments_in_Brooklyn -> 404; Cabarets_in_New_York_City -> 404 |
| C | axs | listing | blocked | 0 | 0 | 0 | 0 | 0 | 0 | 0 | allowed | re-probe only (status recorded; no collection) | https://www.axs.com/venues | re-probe 2026-12-02: http_403 |
| C | bandsintown | listing | blocked | 0 | 0 | 0 | 0 | 0 | 0 | 0 | allowed | re-probe only (status recorded; no collection) | https://www.bandsintown.com/c/new-york-ny | re-probe 2026-12-02: http_403 |
| C | bigapplejazz | directory | done | 97 | 97 | 0 | 97 | 47 | 97 | 9 | n/a | club directory pages (all + by area): name / phone / address blocks | https://bigapplejazz.com/nyc-jazz-clubs/ |  |
| C | brooklynvegan_tags | listing | blocked | 0 | 0 | 0 | 0 | 0 | 0 | 0 | allowed | re-probe only (status recorded; no collection) | https://www.brooklynvegan.com/tag/nyc-shows/ | re-probe 2026-12-02: http_403 |
| C | bushwickdaily_events | listing | blocked | 0 | 0 | 0 | 0 | 0 | 0 | 0 | allowed | re-probe only (status recorded; no collection) | https://bushwickdaily.com/wp-json/tribe/events/v1/venues?per_page=50 | re-probe 2026-12-02: http_403 |
| C | cityparks_foundation | listing | done | 8 | 8 | 0 | 0 | 0 | 8 | 76 | n/a | The Events Calendar REST API: venues (+ SummerStage/CPF events for music evidence) | https://cityparksfoundation.org/wp-json/tribe/events/v1/venues |  |
| C | dice | listing | done | 674 | 6450 | 0 | 17 | 126 | 674 | 13104 | allowed | browse page __NEXT_DATA__ + every venue page in the venue sitemap, NYC kept by city/address/coords | https://dice.fm/browse/new-york |  |
| C | dice_browse | listing | done | 5 | 112 | 0 | 0 | 0 | 5 | 8 | n/a | Dice NYC browse category pages (gig / dj / party) __NEXT_DATA__ events -> venues | https://dice.fm/browse/new_york-5bbf4db0f06331478e9b2c59/music/gig |  |
| C | dodiy | directory | done | 9 | 9 | 0 | 0 | 4 | 9 | 0 | n/a | DoDIY New York page: entries under NYC city headings (h4); names + city + short excerpt; personal contacts not stored | https://dodiy.org/usa/ny |  |
| C | donyc | listing | done | 735 | 4985 | 0 | 149 | 727 | 566 | 2621 | allowed | venue directory (/venues?page=N) + daily music listings + each /venues/<slug> page | https://donyc.com/venues |  |
| C | eventbrite | listing | skipped | 0 | 0 | 0 | 0 | 0 | 0 | 2 | allowed | re-probe only (status recorded; no collection) | https://www.eventbrite.com/d/ny--new-york/music--events/ | re-probe: HTTP 200; reachable but no collector (no venue records on page) |
| C | eventbrite_search | listing | blocked | 0 | 0 | 0 | 0 | 0 | 0 | 8 | allowed | NYC music search pages (schema.org JSON-LD event list), paged until empty | https://www.eventbrite.com/d/ny--new-york/music--events/ | ny--new-york p1: http_405; ny--brooklyn p1: http_405; ny--queens p1: http_405; ny--bronx p1: http_405; ny--staten-island p1: http_405 |
| C | eventworld | listing | blocked | 0 | 0 | 0 | 0 | 0 | 0 | 0 | allowed | re-probe only (status recorded; no collection) | https://www.eventworld.com/new-york/concerts/folk | re-probe 2026-12-02: http_403 |
| C | hothousejazz | listing | empty | 0 | 0 | 0 | 0 | 0 | 0 | 1 | allowed | re-probe only (status recorded; no collection) | https://www.hothousejazz.com/venue | re-probe: HTTP 200 but listings are JavaScript-rendered / no parseable records |
| C | humanitix | listing | empty | 0 | 0 | 0 | 0 | 0 | 0 | 4 | n/a | city music listing pages: schema.org ItemList of Events with locations | https://events.humanitix.com/us/events/us--ny--new-york/music | https://events.humanitix.com/us/events/us--ny--new-york/music -> 404; https://events.humanitix.com/us/events/us--ny--brooklyn/music -> 404; https://events.humanitix.com/us/events/us--ny--new-york/nightlife -> 404 |
| C | mood_musicofourdesire | listing | blocked | 0 | 0 | 0 | 0 | 0 | 0 | 0 | allowed | re-probe only (status recorded; no collection) | https://events.musicofourdesire.com/events/New-York-City/genre/experimental | re-probe 2026-12-02: http_403 |
| C | night_after_night | listing | skipped | 0 | 0 | 0 | 0 | 0 | 0 | 0 | allowed | re-probe only (status recorded; no collection) | https://nightafternight.substack.com/p/the-night-after-night-watch | re-probe: HTTP 200; reachable but no collector (no venue records on page) |
| C | niva_directory | directory | blocked | 0 | 0 | 0 | 0 | 0 | 0 | 0 | allowed | re-probe only (status recorded; no collection) | https://portal.nivassoc.org/directory/FindStartsWith?term=B | re-probe 2026-12-02: http_403 |
| C | nycjazzrecord | directory | done | 126 | 126 | 0 | 126 | 115 | 126 | 8 | n/a | current issue 'Club Directory' PDF (linked from homepage), parsed with pypdf | https://nycjazzrecord.com/ |  |
| C | nycom | directory | done | 51 | 51 | 0 | 50 | 10 | 51 | 0 | n/a | ny.com classical / popular / jazz venue directory pages (name, italic address, phone) | https://ny.com/music/ |  |
| C | ohmyrockness | listing | done | 2312 | 2312 | 0 | 0 | 0 | 2312 | 4625 | allowed | venues/all list, then each venue page (schema.org MusicEvent JSON-LD) | https://www.ohmyrockness.com/venues/all |  |
| C | ohmyrockness_shows_api | listing | blocked | 0 | 0 | 0 | 0 | 0 | 0 | 1 | allowed | re-probe only (status recorded; no collection) | https://www.ohmyrockness.com/api/shows.json | re-probe 2026-12-02: http_401 |
| C | resident_advisor | listing | blocked | 0 | 0 | 0 | 0 | 0 | 0 | 0 | allowed | re-probe only (status recorded; no collection) | https://ra.co/events/us/newyork | re-probe 2026-12-02: http_403 |
| C | seetickets | listing | blocked | 0 | 0 | 0 | 0 | 0 | 0 | 0 | allowed | re-probe only (status recorded; no collection) | https://www.seetickets.us/ | re-probe 2026-12-02: http_403 |
| C | shotgun | listing | blocked | 0 | 0 | 0 | 0 | 0 | 0 | 0 | allowed | re-probe only (status recorded; no collection) | https://shotgun.live/en/cities/new-york | re-probe 2026-12-02: http_429 |
| C | songkick | listing | done | 193 | 1774 | 0 | 0 | 190 | 193 | 453 | allowed | metro calendar pages (JSON-LD) + each venue page | https://www.songkick.com/metro-areas/7644-us-new-york-nyc |  |
| C | ticketweb_venues | listing | empty | 0 | 0 | 0 | 0 | 0 | 0 | 0 | allowed | re-probe only (status recorded; no collection) | https://www.ticketweb.com/venue/ | re-probe: 404 (route not available) |
| C | timeout | listing | done | 49 | 49 | 0 | 0 | 0 | 49 | 23 | n/a | Time Out New York venue listicles (live music, jazz, DIY, clubs, piano bars, record stores) | https://www.timeout.com/newyork/music | best-jazz-clubs-in-nyc -> 404; best-bars-with-live-music-in-nyc -> 404; best-diy-venues-in-nyc -> 404; the-best-small-music-venues-in-nyc -> 404; best-classical-music-venues-in-nyc -> 404; best-concert-venues-in-nyc -> 4 |
| C | tixr | listing | blocked | 0 | 0 | 0 | 0 | 0 | 0 | 0 | disallowed | re-probe only (status recorded; no collection) | https://www.tixr.com/ | robots.txt disallows |
| C | universe_explore | listing | empty | 0 | 0 | 0 | 0 | 0 | 0 | 0 | allowed | re-probe only (status recorded; no collection) | https://www.universe.com/explore/new-york-ny | re-probe: HTTP 200 but listings are JavaScript-rendered / no parseable records |
| C | wbgo_calendar | listing | empty | 0 | 0 | 0 | 0 | 0 | 0 | 1 | allowed | re-probe only (status recorded; no collection) | https://www.wbgo.org/jazz-calendar | re-probe: HTTP 200 but listings are JavaScript-rendered / no parseable records |

## Observations by borough

| borough | observations |
|---|---|
| Manhattan | 194,051 |
| Brooklyn | 128,115 |
| Queens | 86,006 |
| Bronx | 44,168 |
| (none) | 23,394 |
| Staten Island | 18,672 |
