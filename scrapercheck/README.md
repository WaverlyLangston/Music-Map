# scrapercheck: venue scraper test kit

Checks each venue-site scraper (`musicmap/venuesite`, configs in `config/venuesites/`) against a small sample of
events checked by hand on the venue's own page, so scraper accuracy can be verified on free GitHub compute instead of
a Claude session. It only reads the repo: no fetching, no edits to collectors, configs or data.

## What's here
- `samples/<collector>.yaml`: the hand-checked sample for one venue (format: [SAMPLE_FORMAT.md](SAMPLE_FORMAT.md)).
  Usually 2–4 shows on 2–3 nights, every field as the page showed it, with the page and time it was read.
- `score.py`: compares the latest committed run in `data/venuesites/observations/<collector>.parquet` with the
  sample, field by field: `match`, `mismatch`, `missing` (page has it, scraper empty), `extra` (page shows nothing,
  scraper filled it). Fields the checker marked `unsure` are shown but not counted.
- `reports/latest.md`: the last local report (the Action writes its own to the job summary and an artifact).
- `.github/workflows/scrapercheck.yml`: runs the scorer after every `venuesites` run, daily at 06:30 New York, or by
  hand from the Actions tab (optionally for some collectors, optionally failing below an accuracy share).

## Reading the report
"Core fields" are start, event_name, performers, price, ticket_url, doors and status; the headline accuracy per venue
is core fields correct / core fields checked. title_raw, event_url, age and performer links are reported but do not
change the headline. A sampled show the scraper doesn't have at all is "show not in scraper output". On nights the
sample lists as complete, scraper shows that aren't on the page are "extra shows".

Not counted as errors:
- nights outside the scrape window (`VENUESITE_START`–`VENUESITE_END`);
- nights the collector's own config drops on purpose (`exclude_title_all`, `exclude_title`, a title-only
  `include_title` music filter) or that the checker marked `music: false`; they are listed as "not scored";
- performers that appear only in the title: the data contract leaves those empty unless a checked
  `title_performers` pattern is configured (`by_design`).

The note column says how many days the scraper run is older than the hand check. Differences on venues with an older
run can be site edits since the run rather than scraper errors; rerun the collector to confirm.

## Keeping samples fresh
Shows that have passed are skipped (sites drop them). When every sampled show has passed the venue reports `expired`,
and it warns when only one future show is left. To refresh a sample, open the venue's page, pick 2–4 upcoming music
shows on 2–3 nights, and record what the page shows (never guess; put doubtful fields in `unsure`). Don't sign in,
buy, press booking buttons or work through bot checks to get a value: leave the field out instead.

## Run locally
```
pip install pandas pyarrow pyyaml
python -m scrapercheck.score                      # every sample
python -m scrapercheck.score v_1205f1b20c0b       # one venue
python -m scrapercheck.score --today 2026-12-20   # score as of another day
python -m pytest -q tests/test_scrapercheck.py
```
