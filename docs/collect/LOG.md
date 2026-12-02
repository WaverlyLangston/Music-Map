# Citywide collection — running log

## Potential issues
- 2026-12-02: Dice venue pages were fetched by 3 parallel shards on one host (≈1.5 req/s combined, below the 2 s/host rule). Same-host sources now run unsharded; only cross-host work (venue websites) is sharded.
- 2026-12-02: First Wikipedia, MusicBrainz and OSM runs used APIs whose robots.txt disallows bots (/w/api.php, /ws/2, Overpass). Their output was discarded; they were re-collected from robots-allowed routes (/wiki/ pages, MetaBrainz JSON dump, Geofabrik extract). Wikidata SPARQL is robots-disallowed → marked blocked.
- 2026-12-02: GeoSearch is an API, not a crawl; ~79k distinct addresses, so it runs as 2 jobs at 0.5 s/request each (≈4 req/s total); a 2 s interval would need ~2 days. Listing/DIY addresses go first.

## Went well
- 2026-12-02: Actions matrix + per-step commits + checkpoints worked first try for SLA (24,821 NYC licences in 8 s).
- 2026-12-02: Socrata catalog sweep found DCWP historical licences, both CO datasets, permitted events (current + historical) and Parks event tables.

## Could be improved
- 2026-12-02: Several listing sites (NIVA portal, BrooklynVegan tag pages, Eventworld, Mood) sit behind Cloudflare challenges → blocked.
