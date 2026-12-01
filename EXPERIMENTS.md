# Experiments log

Each entry: what was tried, what changed, metrics, decision. Newest at the bottom.

## E0 — Network path & source reachability (2026-12-01)
**Tried:** the dev workspace shell vs GitHub Actions for every source (`python -m musicmap probe`).
**Result:** the workspace reaches only package registries and GitHub; **Actions reaches everything**. The probe identifies as
`MusicMapPilotBot/0.1` and checks robots.txt.

| source | result | decision |
|---|---|---|
| Songkick metro pages | 200, 50 schema.org events/page with venue addresses | **primary lead source**; also venue `/calendar` pages |
| DoNYC | 200; no JSON-LD on listings, clean cards (title/time/venue/neighborhood); event pages have JSON-LD | card parser + venue pages for address/phone |
| Oh My Rockness | listing is JS / API needs auth (401); **venue pages have JSON-LD** | targeted venue pages (names matching known pilot places) |
| Dice | `/browse/new-york` has `__NEXT_DATA__` with venue addresses (~30 events); venue sitemap available | browse + targeted venue pages |
| Eventbrite | 405 (bot wall) | dropped for now |
| Resident Advisor | 403 | dropped for now |
| Bandsintown | 403 | dropped for now |
| Ticketmaster public pages | robots.txt disallows | **needs Discovery API key** (hook ready) |
| Hot House Jazz | calendar is JS-rendered, search endpoint 404 | dropped; jazz covered via venue sites / Songkick / DoNYC |
| Venue sites (sample of 10) | 8 reachable; Berlin 403, Webster Hall 403, Nuyorican calendar 403; most no JSON-LD on homepage | platform parsers: `tw-` WordPress plugin (Mercury East), WP event cards (Drom), Dice widget (Pianos), Squarespace |
| NYC GeoSearch, MusicBrainz, NYC/NYS Open Data | 200 | used |
| Overpass | 502 on status endpoint, interpreter worked | OSM via Overpass with fallback mirror |
| Overture | `overturemaps` CLI works; schema changed (`basic_category`, `taxonomy`) | adapted loader |

## E1 — Reference data volume (2026-12-01)
Pilot bbox: SLA 1,375 active licenses · DOHMH 1,821 establishments (ship BIN/BBL) · OSM 4,549 named POIs · Overture 55,639 places.
**Decision:** don't geocode all of Overture/OSM. Assign ZCTA by point-in-polygon; send to GeoSearch only places whose
name (token-set ≥ 80), phone or website domain resembles a pilot lead. Lead discovery from Dice/OMR directories is
*targeted* the same way (directory names fuzzy-matching known pilot places, ratio ≥ 92) instead of crawling 2,311 OMR venues.

## E2 — Venue matching: rules vs Splink (2026-12-01, first real run)
**Data:** 65 event-source leads in the pilot + 21.7k reference records (Overture 17.3k, OSM 2.2k, DOHMH 1.8k, SLA 1.3k).
**A (rules):** BIN + name, phone, domain, name-key within 150 m, fuzzy name within 60 m.
**B (Splink 5, EM on BIN and name-prefix blocks):** name JW, BIN, house no., street, phone, domain, distance.

| | pairs |
|---|---|
| candidate pairs | 43,253 |
| both accept | 198 |
| rules only | 7 |
| Splink only | 197 |

**Finding:** almost all Splink-only accepts were *different businesses in the same building* (Drom↔Takahachi,
Berlin↔Old Flings, Night Club 101↔Baker Falls, Webster Hall↔a caterer). EM learned "same BIN ⇒ match" because in NYC
mixed-use buildings BIN agreement is common among non-matches too, and our blocks are dominated by BIN.
These false links also leaked wrong websites onto venues.
**Decision:** Splink-only acceptance now also requires name similarity ≥ 60; venue website/phone are taken only from
cluster records whose name resembles the venue (token-set ≥ 70); `.gov` URLs are never venue websites.
Result: 52 clusters, splits look right on inspection; labeled precision pending (vetting round 1).

**Also fixed:** OMR addresses contain newlines → GeoSearch returned 711 E 11th St for Webster Hall (125 E 11th).
Geocoder now normalizes whitespace and, on a house-number mismatch, retries once then drops the BIN rather than block on a wrong building.
Permanent-ID registry: when a prior cluster splits, the larger part keeps the ID.
