# Decisions log (appended to the Project copy of the prompt)

## Progress and decisions so far (updated 2026-12-07, for a fresh chat)
- **Repos:** this session's GitHub credential reaches `Music-Map` only. `Music-Map-private` is written from Actions with
  the `PRIVATE_DATA_TOKEN` secret (workflow `venuesites.yml`, folder `venuesites/`: `raw/` page cache, `text/`
  descriptions and bios); without the secret it falls back to a 90-day artifact.
- **Stage 1 done:** `python -m musicmap.venuesite registry` → 26,470 rows / 16,912 venues (seeds: venue display and
  dedupe websites, venue-crawl calendar/iCal/ticketing links, event-site venue-id ledger, ticket links on linked
  events). Discovery rows (`data/venuesites/discovery/`) and `data/curated/venue_sources.csv` (add / reject /
  set_status / set_role) merge in.
- **Stage 2 done:** `python -m musicmap.venuesite rank`. Attribution of every deduped performance: linked >
  closed review > unmatched-review top > ledger id > unique BIN > unique loose name > unlinked name. Volume = events
  weighted by map fit (fit/likely 1, borderline 0.5, unlikely 0.15, out 0; Broadway houses' non-music 0) + boost
  (12 for a documented daily-show room list, +1 per extra event source, +0.25 × music evidence ≤ 8; cap 20).
  Gap weights 9..1 in the stated order. Excluded: Bethel Woods (not NYC). Top 30 sent to Waverly 2026-12-07.
- **Umbrella sites:** one collector per site with `rooms` → venue ids: SmallsLIVE (Smalls, Mezzrow, Jazzcultural),
  Birdland (Jazz Club + Theater, one venue id, room field), jazz.org (JALC + Dizzy's Club).
- **Framework:** `musicmap/venuesite/` — `extract.py` (contract v1 builder), `adapters.py` (jsonld, tribe,
  squarespace, ical, html, tw_wp, bespoke), `plat/<platform>.py` (new platform modules), `bespoke/<name>.py`,
  `collect.py` (runner, run stats, health flags, status table), `discover.py`. Workflow `venuesites.yml`, trigger
  `triggers/venuesites.txt`, `scripts/run_venuesites.sh "collect,<id> ..." --wait` (jobs space-separated, words in a
  job comma-separated). Fetcher obeys robots.txt + crawl-delay; `post_form` added to `musicmap/fetch.py`.
- **SmallsLIVE:** calendar JSON is under robots-disallowed `/search/`; collector walks `/sitemap-events.xml`
  (newest show date first) + event pages; one observation per set; no price on the site (TicketWeb has it).
  Performer roles: leader `headliner`, sidemen `band` (with `instrument`).
- **Discovery (top 40):** blocked/unreachable from Actions: Zinc Bar, Brooklyn Bowl (429), Juilliard (403), The Bell
  House (429), TV Eye (403), mezzrow.com. Builder agents work in batches: Squarespace; WordPress/custom; Wix/widgets.
- **Stage 4 plan:** emit accepted venues' observations into `data/events/observations/*/venue_site.parquet`
  (source `venue_site`, sub-source in extras), add `venue_site` to the event display's most-reliable tier (above
  sellers, below curated), venue id as a linking key.

## Update 2026-12-08 (evening)
- **Acceptance so far** (independent checkers; `data/venuesites/acceptance.csv`): accepted — Birdland, Five Spot,
  Bar Bayeux, Cellar Dog, Village Vanguard, Mercury Lounge, Berlin, Terra Blues, Jazz Gallery (9). Failed and fixed
  since, awaiting re-check — SmallsLIVE (Smalls, Mezzrow, Jazzcultural), Barbès, Close Up, Cafe Wha?, The Bitter End,
  The Django, Blue Note, The Pocket, Jazz at Lincoln Center + Dizzy's Club, Smoke. Failed for good this round —
  Bar LunAtico (rest of December only via robots-disallowed API), Groove, Sour Mouse, Zinc Bar.
- **Fix pattern:** the main session fixes what the checker finds (cheaper than another builder agent); a re-check
  needs two runs made after the fix. Contract v1.1: reservation links (Resy, OpenTable, Tock, SevenRooms) are never
  ticket links; sidemen get role `band` and stay out of the event pipeline's acts (`extras.band`).
- **Shared-code fixes worth knowing:** Squarespace `detail: missing_lineup`; livestream times are not sets; Viewcy v3
  inline lineups; Eventbrite $0 minimum ≠ free (page charge used); VenuePilot "w/" support names; Blue Note
  "Name – Instrument m/d"; Pocket musician block + doors sentence; JALC per-performance seating price + Sold Out;
  Smoke "|" tiers, day ranges, per-seating base price; TicketWeb WP plugin `calendar2` popup variant (Berlin).
- **Stage 4 code is in** (not yet run on the final set): `emit` (accepted collectors only, latest run, in-window);
  display rules VS1 (start) and VS2 (price) put `venue_site` above sellers, trust 3.0 for titles/names/order;
  VS3 linking key `vs:<venue_id>` counted as a highly certain platform id; rules register rows VS0–VS3. A dry run
  with 4 venues: 204 rows → 144 merged into existing events, 57 new.
- **Vetting sheet:** `python -m musicmap.venuesite.vetting build` → CSV → Claude Sheet (import), label columns ok /
  wrong_fields / correction; read back with `vetting read`.
- **Usage:** each builder/checker agent costs ~300–450k tokens; the weekly limit was hit on 12/8. Prefer one checker
  agent per round, and the main session for fixes and integration.

## Final state (2026-12-08 evening)
- 20 venue ids accepted (18 collectors); failed: Bar LunAtico, JALC Main Stage, The Bitter End, Groove, Sour Mouse,
  Zinc Bar. Last fix: SmallsLIVE "No cover" only from the show subtitle on live pages (archived pages drop ticket links).
- Stage 4 rerun on main `7dd378a` → commit `8736952`: map 1,212 → 1,426 performances, 96 conflicts (start 87,
  price 9), app 1,424 events. Report `docs/venuesites/integration-report.md`; record `claude/venue-site-record.md`.

## Round 2 decisions (Waverly, 2026-12-10/11)
- Window: December 2026 only. Acceptance unchanged (recall ≥98%, every checked field correct on the sampled events,
  stable across two runs, checked by an agent that did not build the collector); no pooling across venues; no Wilson
  intervals in reports — counts checked out of the total plus which page formats / variants the sample covered.
- Accuracy first: tune each collector to its own site; harvest every event, venue and performer field the site shows.
- robots.txt may be ignored; every disallowed request flagged `robots_disallowed` (rule VS5); crawl-delay honoured;
  403/429, sign-ins, CAPTCHAs, bot walls stay blocked.
- SmallsLIVE price (Smalls, Mezzrow, Jazzcultural): no price on the venue page = no price, except the price on the
  venue's own ticket link page (TicketWeb) — config `site_price_authoritative`, rule VS4.
- Second sources for tier-4 venues: record each in the registry now (`data/venuesites/second_sources.csv`), build as
  capacity allows; agreement between the two is the ongoing accuracy check.
- **Expansion order:** (1) improve the 20 accepted venues (Phase 1); (2) venues on platforms we already collect
  (group A, Phase 2); (3) later rounds alternate group B (known platform without a collector — build one when ≥2
  venues share it) and group C (custom sites), most important venues and events first.
- Phase 2 targets small, hip, DIY venues (calibration list in the round 2 prompt); discovery counts each venue's own
  December events and scoring uses that count where it beats aggregator volume.
- `PRIVATE_DATA_TOKEN` is set and working (it was wrongly listed as missing).

## Round 2 Phase 1 result (2026-12-11, session 2)
- Two independent checker agents (initial + re-check). All 20 accepted venue ids stay accepted: the fields checked in
  round 1 still pass, and every defect found in the new v1.2 fields was fixed and re-checked, except Five Spot NYE roles
  and Terra Blues "Doc / Bryan Band" co-leader roles (open, minor). Bar LunAtico, Groove and Sour Mouse not accepted
  (reasons in `acceptance.csv`).
- New-field vetting rows (4 per accepted venue, 68) are the "Round 2 changes" tab of the vetting sheet.

## SmallsLIVE price source order (Waverly, 2026-12-11 13:14 ET)
- Where SmallsLIVE is confirmed as officially affiliated with a room and consistently matches it, SmallsLIVE counts as
  the third price/event source for that room: the venue's own website, then its ticket page, then SmallsLIVE.
  Pending: SmallsLIVE is already the collector for Smalls, Mezzrow and Jazzcultural (VS4); see open decision 11.

## Checker fetch access (Waverly, 2026-12-11 14:18 ET)
- Claude pings Waverly at the start of each independent check; she approves the checker's fetch prompts for the venue
  domains as they appear. Venues whose pages still can't be reached stay unaccepted.
