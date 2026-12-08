# Venue sites — data contract (v1, 2026-12-07)

What a venue-site collector must produce. Written before collection; changes bump `CONTRACT_VERSION` in
`musicmap/venuesite/extract.py` and are logged at the bottom.

## Unit
**One observation = one event (one dated performance slot) on one source page.** The same show seen on the
venue's calendar and on its embedded Dice widget is two observations (two `source_url`s, two `url_role`s). Two sets
of one act on one night are two observations only when the page lists two times.

## Files
| File | Repo | Content |
|---|---|---|
| `data/venuesites/observations/<venue_id>.parquet` | public | every observation of every run (append-only, `run_id`) |
| `data/venuesites/runs/<run_id>/<venue_id>.json` | public | run stats: requests, bytes, seconds, counts, field fill, health flags |
| `data/venuesites/venue_status.parquet` (+ .csv) | public | one row per venue: tier, adapter, last runs, acceptance, health |
| `venuesites/text/<venue_id>.parquet` | **private** | `obs_id`, full event description, performer bios (as published) |
| `venuesites/raw/<venue_id>/…json.gz` | **private** | raw responses (gzip JSON: url, status, fetched_at, body) — reparse input, regression fixtures |

## Columns (public observation)
Every parsed value keeps its raw text alongside it (`*_raw`). Empty = the page doesn't show it.

| Column | Type | Rule |
|---|---|---|
| `obs_id` | str | sha1(venue_id, source_url, source_event_id or event_url, date, start) — stable across runs |
| `run_id`, `fetched_at` | str | Actions run id; UTC ISO time of the list/detail fetch |
| `venue_id` | str | the venue the site belongs to (registry) |
| `room` | str | room / stage name for multi-room or umbrella sites (Smalls / Mezzrow / Jazzcultural on SmallsLIVE) — the event is attributed to the venue_id of that room |
| `source_url`, `url_role` | str | page the observation came from; `venue_calendar` / `venue_website` / `third_party_listing` |
| `tier`, `adapter`, `adapter_version`, `config_version` | int, str | 1 JSON-LD · 2 platform adapter · 3 per-venue config · 4 bespoke |
| `source_event_id`, `event_url`, `ticket_url`, `ticket_platform` | str | ticket URL is the purchase link the site gives (never a guess) |
| `date` | date | **America/New_York**; a start before 06:00 belongs to the previous night (`date` is the night) |
| `start_local`, `doors_local`, `end_local` | str `HH:MM` | local clock; `time_raw` keeps the text ("8:30 & 10:30 PM") |
| `date_raw`, `time_raw` | str | as shown |
| `price_min`, `price_max`, `price_advance`, `price_door`, `free`, `currency`, `price_raw` | | `free` only when stated; a cover/minimum is kept in `price_raw`, numbers from the cover |
| `performers` | JSON list | `[{"name", "role": headliner/support/opener/unknown, "order", "links": {kind: url}}]` in listed order. **Names are never split out of a title alone**: a performer comes from a lineup field, a performer list, or a page structure that lists acts |
| `performers_raw` | str | lineup text as shown |
| `title` | str | event name as shown |
| `description_len`, `description_hash`, `description_excerpt` | | excerpt ≤200 chars, contacts redacted; full text private |
| `performer_text_n` | int | performer bios found (text private) |
| `age_restriction`, `age_raw` | str | `21+`, `18+`, `all ages` |
| `status`, `status_raw` | str | `scheduled` / `cancelled` / `postponed` / `sold_out` / `moved` |
| `in_window` | bool | date within the configured window (`musicmap/venuesite/settings.py`) |
| `extras` | JSON | anything else the page states (sets, minimums, series) |

## Ranking downstream
Observations enter the event pipeline as source `venue_site` (sub-source `venue_site:<venue_id>`), ranked below
Waverly's curated facts and above every other source; the venue id is a strong linking signal.

## Health checks (each run, per venue)
Flag when: in-window count falls > 40% below the previous run for the same window; a required field (date, title or
performers when the site shows them) is empty on > 10% of rows; the platform fingerprint changed; HTTP errors or
robots blocks.

## Change log
- v1 (2026-12-07): first version.
- v1.1 (2026-12-08): reservation links (Resy, OpenTable, Tock, SevenRooms) are never `ticket_url`; kept as
  `extras.reservation_url`. Sidemen listed as "Name / Instrument" under a leader get role `band` (with `instrument`).
