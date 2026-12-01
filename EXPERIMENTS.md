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

## E3 — Event extraction: platform parsers vs per-venue (2026-12-01)
**Approach:** JSON-LD first, then platform parsers, custom parsers last. Platforms found on pilot venue sites:
a WordPress ticketing plugin with `tw-*` markup (Mercury Lounge, Bowery Ballroom, Bowery Palace, Berlin), WordPress
event cards (Drom), Ticketweb (Night Club 101), Dice widget (Nublu, Pianos), Squarespace (`?format=json`).
**First full run:** 47 venue websites → 13 parsed (5 JSON-LD, 4 `tw-*` plugin, 2 Dice, 1 WP cards, 1 Ticketweb);
405 source records → **257 resolved events at 23 venues**, 83 confirmed by ≥2 sources, starts_at 98% complete.
Weak fields: cover 10%, doors 6%, age 3% (listing sites rarely carry them).
**Decision:** add Dice prices (cents in `__NEXT_DATA__`; 0 = free); ignore JSON-LD performers given only as URLs
(DoNYC) — they were being stored as artist names. No custom per-venue parsers yet: the remaining venues either have
no events page (hotel bars, restaurants that host the odd DJ night) or block bots (Webster Hall 403).

## E4 — Walking times (2026-12-01)
r5py on a Geofabrik New York extract clipped with osmium; 4.8 km/h; H3 res-9 grid over the pilot + 2.5 km
(464 cells; 196 reach ≥1 venue within 30 min — the rest is river or > 2.4 km from every pilot venue).
Network/crow-fly detour p50 1.24, p95 1.44 (Manhattan grid ≈ 1.2–1.4, plausible).
Sanity routes: Astor Pl → Webster Hall 4 min, Delancey/Essex → Bowery Ballroom 7, Union Sq → Irving Plaza 5,
Grand/Chrystie → Nublu 26, Tompkins Sq → Mercury Lounge 8 (my expected range was wrong: it's ~550 m).
**Decision:** keep r5py; cache the OSM extract between runs (the download was most of the 26-minute step).

## E5 — PWA on a phone viewport (2026-12-01)
A post-deploy workflow (`check-live`) opens the live site at 390×844 in Chromium, types an address, taps a dot,
and tries an outside-pilot address; screenshots land in `docs/screens/`.
**Bugs it caught:** (1) `NaN` in exported JSON broke data loading → export now sanitizes and uses `allow_nan=False`;
(2) "85 Avenue A" autocompleted to "85 Avenue U, Brooklyn" → focus point at the pilot, distance ranking, and a
", Manhattan" retry; (3) basemap failure left a blank page → plain-background fallback keeps dots/lists usable.
MapLibre and h3-js are vendored (no CDN dependency; better offline behaviour).

## E6 — Coverage push: targeted DoNYC venue sweep (2026-12-01)
**Problem:** major pilot venues (Rockwood Music Hall, Nuyorican Poets Cafe, Club Cumming…) were absent — the
citywide listing feeds only reach a fraction of venues.
**Tried:** for every bar/pub/nightclub/theatre/arts-centre in OSM and every club/bar/theatre/F&B SLA licensee already
known to be in the pilot, request DoNYC's `/venues/<slug>` page (≤ 900 slugs, cached 30 days).
**Result:** 291 DoNYC venue pages found citywide → pilot leads 81 → 155, **venues 54 → 116** (website for 102).
Also fixed: DoNYC address parse required a neighborhood+phone (Rockwood's page has neither); NaN room ids made
identical shows look like different rooms (duplicate event ids).
**VenuePilot** (Close Up, Baker Falls): handler mirrors the widget's own GraphQL call (`paginatedEvents`, fallback
`publicEvents`, endpoint `server + /graphql`, read from the widget bundle). Both accounts currently return 0 events,
so these venues rely on listing sources for now.
**Events:** 345 resolved events at 29 venues; most of the newly found venues are bars/lounges whose sites post no
machine-readable calendar — that is the main coverage gap for M2 (see README "Known gaps").

## E7 — Data-quality pass (2026-12-01)
**Added:** a `quality` step (15 rule-based checks, `docs/quality.md`, previous-run column) run on every pipeline run.
Baseline = the published data before this pass.

| check | before | after | fix |
|---|---|---|---|
| Venue phone with non-NYC area code | 7 | 2 | phone chosen by vote across sources; a single-source out-of-area number is dropped (the 2 left are confirmed by 2 sources) |
| Website on gov/parks/directory host | 1 | 0 | blocked hosts; candidates ranked by name↔domain match, then source agreement |
| ALL-CAPS venue name | 1 | 0 | mixed-case spelling from another source |
| Same venue split in two | 2 | 0 | same name within 400 m → one venue (Dice had 194 for 149 2nd Ave) |
| Title carries venue name ("X @ Venue") | 7 | 0 | title cleanup (302 listing titles changed) |
| Implausible 5–11 a.m. start | 2 | 0 | prefer a plausible time from another source; else show "time TBA" rather than guess |
| Same show at two venues | 2 | 0 | keep the venue named in the title / with a venue-site record; raw records re-pointed |
| Artist that is an event title | 26 | 0 | conservative billing split; event words and placeholders are never artists |
| Placeholder artist (TBD…) | 3 | 0 | stop-list |
| Risky MusicBrainz link | 5 | 1 | MB only for performer lists or distinctive names; 79 old links cleared |

**Bug found while checking a counter:** name-only listing links used token-set similarity, so "Heaven" (a London club
on Dice) matched Lucinda's licence alias "CONEY ISLAND BABY; LOLA; HEAVEN CAN WAIT" — 26 such events, plus Brooklyn's
"Basement" → Bowery Palace (12). Fix: split multi-DBA aliases, drop legal-entity names from the name index, strict
whole-name ratio ≥ 92, and reject a name-only link when the listing's own address is outside the pilot.

**Completeness:** detail pages on the venue's own site (≤ 200/run) for events missing cover/doors/age:
cover 24% → 28%, doors 5% → 9%, age 2% → 11%.
**Trade-off accepted:** phones known 102 → 98 venues and MusicBrainz-linked artists 128 → ~105 — fewer, but
the dropped values were the unverifiable ones.
