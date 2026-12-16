# Event change monitor (`sidework/eventchanges/`)

A light monitor that builds up statistics on how often events are edited and what kind of edit it is. It reads only
the event observations the Venue App pipelines already commit to main; it fetches no venue or ticket site, uses no
Claude, and never writes to main.

- Code: `monitor.py` (one file, pandas + pyarrow). Tests: `test_monitor.py` (made-up snapshots with known edits).
- Workflow: `.github/workflows/eventchanges.yml`, every 3 hours at minute 23 (UTC) and from the Actions tab.
- Output: the **`eventchanges-data`** branch (`SUMMARY.md`, `changes/<YYYY-MM>.csv`, `comparisons.csv`,
  `summary_counts.csv`, `state.json`). A push to `run.txt` on the `eventchanges` branch runs a test that writes to
  `eventchanges-data-test` instead.

## What it reads

| Stream | File on main | One snapshot is |
|---|---|---|
| `venuesites` | `data/venuesites/observations/<venue_id>.parquet` (append-only) | one `run_id` of one venue |
| `events` | `data/events/observations/events/<source>.parquet` (+ `performers/<source>.parquet`, OCR `__img` files skipped) | the file's run of one aggregator source |

Venue-site files keep every run, so the first run of the monitor replays their stored history (Dec 7 onward).
Aggregator files keep only their latest run, so each source starts with a baseline and is compared from its next
finished run on (the previous version is read back from git by commit).

## How a comparison works

1. **Only finished runs.** A run is used once its GitHub Actions run has completed, and completed before the monitor
   read main, so a half-written ("partial") file is never compared. A run that did not succeed is used but flagged.
2. **Upcoming listings only**: event date on or after the run's own fetch day (New York time).
3. **Matching**: by listing id + date (the listing id is the source's event id, else the event link, else the title).
   Leftovers are re-paired by a listing id seen once in each run, then the ticket link, then the event link, then
   title + date, so a show moved to another night is a `date_changed`, not a removal plus a new listing (`rekeyed`).
   Exact duplicate rows are merged; keys that stay ambiguous are dropped and counted (`ambiguous_keys`).
4. **Fields compared** (normalised: case and spaces in text, `HH:MM` times, links without query strings, prices to
   cents): date, start, doors, end, title, performers (as a set of names), price (min-max), free, status, ticket link,
   description hash, age policy, room.
5. **Listings gone or new** are counted only inside the dates both runs covered (from the later fetch day to the
   earlier of the two runs' last in-window dates), so a window shift or a shorter calendar page is not read as
   cancellations. A listing that vanishes on its own show day is `listing_removed_show_day` (many sites hide tonight's
   shows once they start). A new listing past the old run's last date is `new_listing_beyond_prev_range`.

## Change types

`date_changed`, `start_changed|added|removed`, `doors_…`, `end_…`, `title_changed|added|removed`, `performer_added`,
`performer_removed` (one row per name), `price_changed|added|removed`, `free_…`, `status_<old>_to_<new>` (scheduled,
sold_out, cancelled, postponed, rescheduled), `ticket_url_…`, `description_hash_…`, `age_…`, `room_…`,
`listing_removed`, `listing_removed_show_day`, `new_listing`, `new_listing_beyond_prev_range`.

Each row carries `lead_days` (show date minus the day the change was seen) and `gap_hours` (time between the two runs;
an edit is only known to have happened somewhere in that gap). `comparisons.csv` holds the denominators (listings
matched, events changed) so rates can be worked out later.

## Flags (rows kept, but left out of the summary's main tables)

| Flag | Meaning |
|---|---|
| `collector_changed` | The collector, not the event, may have changed: a venue-site adapter or config version differs, or a commit touched that unit's code or config between the two runs (`musicmap/venuesite/` shared files, its `plat/` or `bespoke/` module, `config/venuesites/<id>.yaml`; for aggregators `musicmap/events/`). |
| `code_unchecked` | GitHub could not be asked about code commits for this comparison. |
| `mass_change` | One field changed for more than half of 10+ matched listings at once (usually a parser change). |
| `short_run` | The new run had under 70% of the old run's listings inside the shared dates (failed or cut-short scrape). |
| `incomplete_run` | The Actions run that produced the new snapshot did not succeed. |

The stored history from Dec 7 to 16 was mostly collector development, so almost all of it is flagged; clean
statistics build up as the collectors settle.

## Known limits

- An edit is seen only at the next run of that venue or source; aggregator runs that happen twice between two monitor
  runs are compared across the longer gap (venue-site runs are never skipped, their files keep every run).
- Multi-set listings (for example Smalls' `#set1`/`#set2`) count once per set.
- Aggregator code changes are detected by commits under `musicmap/events/` as a whole, which flags more than needed.
- Venue-site drafts in `data/venuesites/side/` and the private repo are not read.
