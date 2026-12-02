# Citywide collection — running log

## Potential issues
- 2026-12-02: Dice venue pages were fetched by 3 parallel shards on one host (≈1.5 req/s combined, below the 2 s/host rule). Same-host sources now run unsharded; only cross-host work (venue websites) is sharded.
- 2026-12-02: First Wikipedia, MusicBrainz and OSM runs used APIs whose robots.txt disallows bots (/w/api.php, /ws/2, Overpass). Their output was discarded; they were re-collected from robots-allowed routes (/wiki/ pages, MetaBrainz JSON dump, Geofabrik extract). Wikidata SPARQL is robots-disallowed → marked blocked.
- 2026-12-02: GeoSearch is an API, not a crawl; ~79k distinct addresses, so it runs as 2 jobs at 0.5 s/request each (≈4 req/s total); a 2 s interval would need ~2 days. Listing/DIY addresses go first.

- 2026-12-02: Historical permitted events: Socrata 503s on deep offsets; fixed by paging one year at a time with 5xx backoff.
- 2026-12-02: Two venue_sites shards stalled for hours: some sites set robots Crawl-delay in the thousands of seconds, which the fetcher honoured. Sites with Crawl-delay > 20 s are now skipped (logged as blocked), and the crawler abandons in-flight sites at the deadline.
- 2026-12-02: DOB certificate-of-occupancy datasets carry no occupancy group or occupant load, so capacity from DOB is missing; assembly occupancy comes from BIS job filings (A-* / job type PA) instead. DOB NOW job filings have no occupancy columns.
- 2026-12-02: Foursquare OS Places: the public S3 bucket is now empty and the data needs a Hugging Face account, so it was skipped.
- 2026-12-02: Overture and the DOS keyword filter are broad (clinics, gyms, every "CAFE LLC"), so a lot of noise needs filtering downstream.
## Went well
- 2026-12-02: Actions matrix + per-step commits + checkpoints worked first try for SLA (24,821 NYC licences in 8 s).
- 2026-12-02: Socrata catalog sweep found DCWP historical licences, both CO datasets, permitted events (current + historical) and Parks event tables.

- 2026-12-02: GeoSearch matched ~88% of ~102k distinct addresses to a BIN in two passes.
- 2026-12-02: Venue-website crawl (42k sites, 16 host-sharded jobs × 8 threads, 3 s/host) finished in ~2 rounds of ≤1 h per shard.
- 2026-12-02: New directory sources found: DoNYC venue sitemap, NYC Jazz Record club directory PDF, Big Apple Jazz, ny.com, DoDIY, City Parks Foundation venue API.
## Could be improved
- 2026-12-02: Listing pages often give only a venue name (OMR venues with no upcoming shows, Time Out); these need name matching downstream.
- 2026-12-02: Name/address split in the NYC Jazz Record PDF parser is heuristic (some names absorb a street number).
- 2026-12-02: Explore digests (structure only) were committed temporarily as scaffolding and deleted at the end; git history still has them.
- 2026-12-02: Several listing sites (NIVA portal, BrooklynVegan tag pages, Eventworld, Mood) sit behind Cloudflare challenges → blocked.
