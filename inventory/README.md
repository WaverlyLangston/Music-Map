# Venue platform inventory

An inventory of the 670 ranked venues in `data/venuesites/phase2_rank.csv` that have no collector config in `config/venuesites/` yet. Each venue is sorted by the platform its events live on, with a note on whether the repo already has a collector for that platform, or marked as needing a custom collector.

**To pick work:** the venues an existing collector covers are split into batches in
[docs/QUEUE.md](../docs/QUEUE.md) (lists in `docs/queue-batches.csv`). Check a batch out there first.

This folder only adds files. It doesn't change any collector, config, workflow or data file.

## Files

- `venue_platform_inventory.csv`: one row per venue, in phase-2 rank order.
- `platform_summary.csv`: one row per platform, with the venue count, whether a collector exists, a confidence breakdown and example venues.

## Columns in `venue_platform_inventory.csv`

| column | meaning |
|---|---|
| phase2_rank, venue_key, venue_name | from `phase2_rank.csv` |
| website | the venue's own site(s) from the registry and probes |
| calendar_url | the page that looked most like the event list |
| platform | where the events come from (calendar plugin, widget, ticket seller page, or "custom site (builder)") |
| platform_type | calendar platform on own site, ticket seller page, custom site, undetermined, or no website |
| existing_collector | yes if an adapter in `musicmap/venuesite/adapters.py` already handles that platform |
| collector | the adapter name when one exists |
| needs | existing collector (a config only), new platform collector: <platform>, custom site collector, undetermined, or find the venue's website first |
| confidence | high = seen on a calendar page; medium = seen on the site or a seller page with events; low = guessed from the site builder alone, or the site couldn't be read |
| other_sellers | other ticket sellers linked from the site |
| site_builder | Wix, Squarespace, WordPress, BentoBox and so on |
| evidence | what was seen, and on which page |
| note | caveats, such as a second platform on the site, possible duplicate venues, or several registry websites |
| earlier_tag, earlier_probe | the tag and probe result from the earlier discovery pass, where there was one |
| rendered | how many pages loaded in the browser pass |

## How it was made

1. The 353 venues that had never been probed were run through the repo's own `discover.py` probe.
2. All 670 venues were then opened in a headless browser (up to 4 pages each: home page plus calendar-looking pages), recording scripts, network hosts, frames, ticket links and JSON-LD events. Sites that timed out were tried again with a longer limit.
3. A classifier combined both passes and preferred evidence found on calendar pages.

Fetching followed `docs/rules.md`: the project User-Agent, 2 seconds or more between pages, and no retries around 403, 429, sign-ins or bot walls. Those sites are marked undetermined.

The probe outputs, browser digests and scripts are on the `inventory-probe` branch (`inventory/probe_out/`, `inventory/render_out/`, `inventory/scripts/`). `python inventory/scripts/build.py` on that branch rebuilds the CSV without fetching anything.

## Caveats

- Includes the 33 venues flagged `blocked` in `phase2_rank.csv`, so the total is 670 rather than 637.
- 58 are undetermined (blocked, down, or timed out) and 28 have no website in the registry. Some of those 28 look like permit-derived or duplicate venues.
- Some registry URLs point to the wrong site (for example Brooklyn Paramount points to an athletics site). These rows are kept as found, with a note where noticed.
- "Ticket seller page" means the venue's own site showed no calendar platform, but it sells through that seller. A seller collector may already cover it.
- Restaurant sites on BentoBox and SpotHopper share templates, so one collector might cover several of them.
- Detection is from page markup and network calls, not from collecting events, so a medium or low row is a lead to check, not a fact.
