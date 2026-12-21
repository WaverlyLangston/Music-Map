# Venue sites — data contract (v1.2, 2026-12-11)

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
| `performers` | JSON list | `[{"name", "role": headliner/support/opener/band/unknown, "order", "links": {kind: url}, "host"?, "group"?, "name_basis"?}]` in listed order. `links` kinds: website, instagram, spotify, bandcamp, youtube, facebook, soundcloud, tiktok, … (emit maps them to the event pipeline's `website` / `socials`). A link for a whole act ('MOMENTUM WEBSITE') makes the group a performer (`group: true`) with that URL; the players become `band`. **Names are never split out of a title alone**, except through a per-venue pattern in config (`title_performers`) that the checker verified (`name_basis: title_pattern`). A lineup line that won't split cleanly may be kept as one performer string, headliner first (`name_basis: bill_string`; The Bitter End, Waverly 2026-12-21) |
| `performers_raw` | str | lineup text as shown |
| `title` | str | the clean event name (= `event_name`, v1.2; was the title as shown) |
| `title_raw` | str | the title exactly as published (v1.2) |
| `event_name` | str | clean name: a leading day / date / set-time prefix removed ('SAT 8 & 9:30 - X' -> 'X'); venue-specific rules in config (`title_performers.prefix`) or the collector (Five Spot: bracket name + all-caps subtitle line) |
| `event_type`, `event_type_raw` | str | `jam_session` / `album_release` / `happy_hour` / `residency` / `holiday_show` / `other` / null, and the site's own words that show it. Evidence only from the site's words: title, series label, type label; a description only for jam sessions and releases |
| `purchase_minimum`, `purchase_minimum_parsed` | str, JSON | 'one drink minimum', '$20 food & drink minimum' as published; parsed `{kind: drink / food / food_drink / table / purchase, count or amount, per}` where clear |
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

## Requests log and robots.txt (round 2)
robots.txt is read but no longer enforced (Waverly, 2026-12-10). Every request it would disallow is fetched with
`robots_disallowed = true`: in `runs/<run_id>/<venue_id>.requests.jsonl` (url, status, cache, flag), in the run json
(`robots_disallowed_requests`, `robots_disallowed_urls`, `robots_disallowed_obs_in_window`) and on each observation it
fed (`extras.robots_disallowed`; emitted to the event pipeline in extras). Crawl-delay is still honoured; 403/429,
sign-ins, CAPTCHAs and bot walls stay off limits.

## Second sources (round 2)
`data/venuesites/second_sources.csv` (merged into the registry, column `second_source`) lists where a custom-collected
venue also publishes its events. A second source collected in the same config carries `extras.check_only = true`: it
is not emitted; `python -m musicmap.venuesite.accept agree <collector>` compares it with the emitted source.

## Change log
- v1 (2026-12-07): first version.
- v1.1 (2026-12-08): reservation links (Resy, OpenTable, Tock, SevenRooms) are never `ticket_url`; kept as
  `extras.reservation_url`. Sidemen listed as "Name / Instrument" under a leader get role `band` (with `instrument`).
- v1.2 (2026-12-11): `title_raw`, `event_name` (title = clean name), `event_type` (+ raw words), `purchase_minimum`
  (+ parsed); performer links per performer incl. group acts (`group`), host (`host`), per-venue title patterns
  (`name_basis: title_pattern`); robots_disallowed provenance; check-only second sources.
