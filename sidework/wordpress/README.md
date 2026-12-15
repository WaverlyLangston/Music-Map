# WordPress venue sites: events plugin sort and per-site drafts (side work, not vetted)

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
- Theme post types (Arthur's Tavern, Young People's Chorus and others) are open in the REST API but mostly carry no
  event dates, so the dates must be read from the page (Dream Downtown is the exception: its dates sit in ACF fields). Their page layouts differ (Elementor, Divi, block
  themes), so there is no shared WordPress page reader to build.

## Per-site drafts (2026-12-15)

Waverly's plan: a quick draft per site that gets the right information most of the time, a quick check, then the
next site; a deeper check comes later. `SITES.md` has one entry per site (time, approach, what was hard, check
result) and the list of sites looked at but not built.

| Venue | Config | Reader | December shows (quick check) |
|---|---|---|---|
| Arthur's Tavern | `configs/v_37ed6b24d697.yaml` | `html` | 45 of 45 cards (saved page); live runs often get a bot-check page instead |
| 54 Below | `configs/v_76e0e3ba076d.yaml` | `wp_cards` (new) | 55 of 55 performances (live) |
| First Unitarian Congregational Society | `configs/v_628781ca0031.yaml` | `ical` | 4 (live run 1); run 2 got a bot-check page |
| Ace Hotel Brooklyn | `configs/v_2e999167f9b4.yaml` | `tribe` | 0: none of acehotel.com's December events are at a Brooklyn room |
| St. Frances Cabrini Shrine | `configs/v_b45201d93c5f.yaml` | `tribe` | 1 (live run 1); run 2 got a bot-check page |
| Kvartira Books | `configs/v_b7cbd9b92112.yaml` | `ical` | 0: December has only children's music classes |
| Brooklyn Society for Ethical Culture | `configs/v_d2ecd9e6a7d9.yaml` | `html` | 2 (live) |
| Flairmaison Bar and Lounge | `configs/v_b71fc643f8dd.yaml` | `html` | 2 (live) |
| The Record Shop | `configs/v_1fc8ba7e8857.yaml` | `text_lines` (new) | 4 of 4 (live) |
| The Gallery at Dream Downtown | `configs/v_53d7d10bdd6a.yaml` | `wp_rest` (new) | 1 (live) |

New readers (new files in `musicmap/venuesite/plat/`, nothing shared is edited): `wp_cards.py` (page cards whose
date sits in a month-grid day cell or in the event link), `text_lines.py` (calendars typed as plain lines),
`wp_rest.py` (theme post types with dates in ACF fields). Offline tests: `tests/test_sidework_wordpress.py`.
`local.py` runs a config against pages saved by `fetch.py`, with no network and nothing written to `data/`.

Workflow `run.txt` first word: `probe`, `feeds`, `fetch URL...`, or `collect [venue ids]` (all configs when none).

### Bot-check pages

Arthur's Tavern, First Unitarian and the Cabrini Shrine sometimes answer with a "One moment, please..." page (about
12 KB, a script challenge from the web host) instead of the calendar or feed. It came back on 2 of 3 Arthur's runs and
on the second run of the other two. The collectors do not work around it (rule G5); the run then has 0 shows and the
`no_in_window_events` health flag. A clearer flag for this page, and whether these venues can be collected at all
from GitHub's runners, are questions for the deeper check.

### Status: not vetted — do not add to the venuesites workflow yet

These are rough drafts. They need the Venue App project's acceptance process (`docs/venuesites/playbook.md`
section 6, `musicmap/venuesite/accept.py`), by a checker who did not build them, before anyone copies a config into
`config/venuesites`, sets `status: accepted`, or adds it to the venuesites workflow. Gaps: no hand-read samples in
`samples/` and no scrapercheck score; quick checks compared each output with the same page it was read from (not an
independent reading); one or two live runs per site; performers are split only where a title pattern was obvious;
prices are not read.

robots.txt: read, not enforced (project decision 2026-12-10). acehotel.com disallows `/wp-json/`, which the Ace Hotel
Brooklyn config uses; those requests are logged and the observations flagged.
