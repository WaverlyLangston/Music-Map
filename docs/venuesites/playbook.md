# Venue sites — playbook: how to add a venue

Read first: [data-contract.md](data-contract.md), [platforms.md](platforms.md), [lessons-learned.md](lessons-learned.md).

## 0. Pick the venue
`data/venuesites/priority.csv` (rank, volume, gap); `data/venuesites/registry.csv` (known URLs);
`data/venuesites/probes/<venue_id>.json` (discovery digest from Actions: what the site serves to our bot — status,
robots, platform fingerprints, JSON-LD counts, iframes, ticket links, DOM skeletons). To rediscover:
`scripts/run_venuesites.sh "discover,<venue_id>" --wait` (add URLs to `config/venuesites/hints.yaml` first).

## 1. Look at the live page (development only)
The workspace cannot reach venue sites. Use the built-in browser on Waverly's computer to read the calendar and its
network calls (prefer the JSON endpoint behind the page). Never sign in, create accounts or touch CAPTCHAs/bot walls.
Check `robots.txt` (disallowed paths are off limits even if the browser can load them; note `Crawl-delay`).
What the browser sees may differ from what Actions gets (Cloudflare, 403/429) — the probe digest is what counts.

## 2. Choose the cheapest tier that will pass acceptance
1. `jsonld` — schema.org Event JSON-LD on list pages (+ `detail.fields` to fetch event pages only for missing fields).
2. Platform adapter — built-in (`tribe`, `squarespace`, `ical`, `tw_wp`) or a module in `musicmap/venuesite/plat/`.
   Add a platform module as soon as two venues share a platform; one file per platform, `collect(ctx, cfg)` + `VERSION`.
3. `html` — CSS selectors in the config, read by the shared parser (`adapters.html`).
4. `bespoke` — `musicmap/venuesite/bespoke/<name>.py`, small, with a fixture test.
Fetch through `ctx.get` / `ctx.get_json` / `ctx.post_form` only (robots, ≥2 s per host, raw cache, run stats).

## 3. Write the config
`config/venuesites/<venue_id>.yaml` — `venue_id`, `name`, `config_version`, `status: building`, optional `rooms`
(room label -> venue_id for umbrella sites), `min_interval` (≥ robots Crawl-delay), `sources:` list (adapter, tier,
url_role, urls / adapter options), `note`. Window dates come from `musicmap/venuesite/settings.py` only.

## 4. Fixture test
Save a trimmed, public-fields-only page or JSON (no descriptions, no contact details) under
`tests/fixtures/venuesites/` and add a test in `tests/test_venuesite*.py` asserting date, times, price, performers
(names and order), ticket link and title. Full raw pages live only in the private cache.

## 5. Run in Actions, twice
`scripts/run_venuesites.sh "collect,<venue_id>" --wait` then `git pull`. Read
`data/venuesites/runs/<run_id>/<venue_id>.json` (counts, fill rates, health flags, requests/bytes/seconds) and
`data/venuesites/observations/<venue_id>.parquet`. A second run on another run id is the stability check.
Every collect run's Actions summary lists venues that dropped to zero in-window shows, or below half of their
previous run (health flags `alarm_zero` / `alarm_half`, also shown as warnings). Treat one as a likely site or vendor
change: look at the page before trusting the run. Private-feed collectors (Inffuse, VenuePilot, DICE, Eventbrite
organizer, Viewcy, Turntable, Tockify, AEG, Wix page data) fail this way without an error.

## 6. Acceptance (by a different agent)
Recall ≥ 98% of December events visible on the live rendered page; field precision ≥ 97% for date/time, price,
performers (names + order), ticket link, event name (a field the site doesn't show = correctly absent); stable across
two runs; all as self-estimates with Wilson 95% intervals. The checker writes a row to
`data/venuesites/acceptance.csv` and its notes to `docs/venuesites/acceptance/<venue_id>.md`. Then set the config's
`status: accepted`.

## 7. If it fails
Record why in the config (`status: failed`, `note`) and in `docs/venuesites/lessons-learned.md`
(blocked from Actions, no usable calendar, bot wall, JS-only with no endpoint…), and take the next venue in rank.
