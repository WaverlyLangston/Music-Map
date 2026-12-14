# WordPress venue sites: events plugin sort (side work, not vetted)

Question: do the WordPress venue sites without a collector share an events plugin, so that one reader per plugin
could cover many venues?

## How it was checked (2026-12-14, GitHub Actions on branch `wordpress-collector`)

- Pool: every venue in `inventory/venue_platform_inventory.csv` with no collector yet, a website, not Ticketmaster,
  and a site builder of WordPress or unknown (211 venues).
- `probe.py`: home page, `/wp-json/` (REST index), `/wp-json/wp/v2/types` (post types), the calendar page. Plugins
  are read from `/wp-content/plugins/<name>/` asset paths, which is stricter than the inventory's fingerprints.
- `feeds.py` (WordPress sites only): first page of each event-like REST post type, Events Manager's `events.ics`
  and RSS feed, the calendar page and up to 3 event pages (JSON-LD count).
- Fetching used the venue-site `Ctx`: project User-Agent, 2 s or more between requests to a host, robots.txt read
  and logged, no retries around 403/429. Raw outputs are on the `wordpress-out` branch (`runs/`, `latest/`).

## Result: `wp_plugin_sort.csv`

- 65 of the 211 sites run WordPress. None of the 146 sites with an unknown builder do.
- Events plugins are rare: Events Manager 5 rows (4 sites, 2 of them outside NYC), Modern Events Calendar 2,
  The Events Calendar 2, and EventON, Eventin, EventPrime and ICS Calendar 1 each. 47 sites show no events plugin,
  and 5 more list shows through their theme's own post types.
- The inventory's 10 EventON tags were false: only The Stone Pony (Asbury Park, NJ) runs EventON.
- Where a plugin offers a feed, the Venue App project's existing readers already fit: Events Manager and Eventin
  publish iCal files (`ical`), Modern Events Calendar and EventON print JSON-LD (`jsonld`), The Events Calendar has
  its REST API (`tribe`). So no new plugin reader is needed for them.
- Theme post types (Arthur's Tavern, Young People's Chorus, Dream Downtown and others) are open in the REST API but
  carry no event dates, so the dates must be read from the page. Their page layouts differ (Elementor, Divi, block
  themes), so there is no shared WordPress page reader to build.
