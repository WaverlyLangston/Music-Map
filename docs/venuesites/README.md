# Venue sites — the venue's own calendar as a source

Pulls each priority venue's events from its own website (or a ticket page the site embeds or links), accurately enough
to outrank every other automatic source in the event pipeline. Code `musicmap/venuesite/`, configs
`config/venuesites/`, data `data/venuesites/`, workflow `.github/workflows/venuesites.yml`.

## Run order (on command; no schedule)
| Step | Command | Where | Output |
|---|---|---|---|
| 1 Registry | `python -m musicmap.venuesite registry` | local | `data/venuesites/registry.parquet` (+ .csv): venue × URL, role, platform, evidence, status |
| 2 Ranking | `python -m musicmap.venuesite rank` | local | `data/venuesites/priority.parquet` (+ .csv) |
| 3 Discovery | `scripts/run_venuesites.sh "discover,top:40" --wait` | Actions | `data/venuesites/discovery/`, `probes/<venue_id>.json` |
| 4 Collect | `scripts/run_venuesites.sh "collect,<id> collect,<id> …" --wait` (or `collect,all`) | Actions | `observations/<collector>.parquet`, `runs/<run_id>/<collector>.json`, private text + raw pages |
| 5 Acceptance | `python -m musicmap.venuesite.accept stability|sample|record …` — by an agent that did not build the collector | local + browser | `acceptance.csv`, `docs/venuesites/acceptance/<venue_id>.md`, config `status: accepted` |
| 6 Emit | `python -m musicmap.venuesite emit` | local | `data/events/observations/{events,performers,venues}/venue_site.parquet` (accepted collectors only) |
| 7 Rebuild | `bash scripts/eventdedupe_all.sh 4`, `bash scripts/eventdisplay_all.sh`, `bash scripts/run_linking.sh` | local | events, display, map points, core datasets, master source list |
| 8 Vetting | `python -m musicmap.venuesite.vetting build` → Claude Sheet; `… vetting read <labels.csv>` | local | `data/venuesites/vetting/` |
Status table: `python -m musicmap.venuesite status` → `data/venuesites/venue_status.csv`.
The window (December 2026) is set only in `musicmap/venuesite/settings.py` (`VENUESITE_START`/`_END` env vars override).

## Rules (ids in [docs/rules.md](../rules.md))
- **VS0** only accepted collectors are emitted (latest run, in-window rows). **VS1** venue-site start time beats
  sellers and every other source; **VS2** price likewise, titles/names/order with trust 3.0; **VS3** the venue id is a
  highly certain linking key (`vs:<venue_id>`). Waverly's curated facts still win over all of it (G2).
- Robots.txt and crawl-delay are obeyed by the shared fetcher; never sign in, never touch bot checks.
- Never split performer names out of a title; sidemen ("Name / Instrument") are role `band`, kept as line-up, not acts.
- A field the site doesn't show stays empty; reservation links are not ticket links.

## Ranking (stage 2)
priority = volume × gap. Volume = deduped December performances attributed to the venue (linked > closed review >
unmatched-review top candidate > event-site id > unique BIN > unique loose name > unlinked name), weighted by the
event display's map-fit class (fit/likely 1, borderline 0.5, unlikely 0.15, out 0; Broadway houses' non-music 0), plus
a boost capped at 20: 12 for a documented list of nightly-show rooms (`rank.DAILY_ROOMS`), +1 per extra independent
event source, +0.25 × music evidence (≤ 8). Gap = weighted share of missing shown fields: date/time 9, price 8,
performers 7, ticket 6, name 5, description 4, performer description 3, performer links 2, other 1. Excluded:
Bethel Woods (not NYC).

## Vetting sheet
Vetting sheet: https://claude.ai/artifact/3oXQsCC7keKP5nocNPPQYx (10 events per accepted venue: site values, link to
the source page; label columns `ok` y/n, `wrong_fields` (date, time, price, performers, ticket, name), `correction`).
Read back: ask Claude to read the Sheet (Claude Docs connector) or download it as CSV, then
`python -m musicmap.venuesite.vetting read <labels.csv>` (precision per field with Wilson intervals); corrections that
should win go to `data/curated/events.csv`.

## Docs
[playbook.md](playbook.md) (add a venue) · [platforms.md](platforms.md) · [data-contract.md](data-contract.md) ·
[lessons-learned.md](lessons-learned.md) · [open-decisions.md](open-decisions.md) · [acceptance/](acceptance/) ·
[prompts/](prompts/) (build prompt, decisions log)
