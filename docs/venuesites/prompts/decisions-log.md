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
