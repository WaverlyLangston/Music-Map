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
The window is the one in `config/window.json` (rule G8; `MUSICMAP_START`/`MUSICMAP_END` override it for a run).
Side collectors (drafts): `scripts/run_venuesites.sh "side,<ids|all>"` → `data/venuesites/side/`, never emitted.
Window comparison with December, by script: `python -m musicmap.venuesite.compare` → `data/venuesites/window_compare.csv`.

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

## Phase 2 ordering (round 2): small, hip, DIY rooms first
`python -m musicmap.venuesite.diy` → `data/venuesites/phase2_rank.csv` (pool: venues past the stage-2 top 40 without a
collector config). phase2 = 2^(DIY points / 2) × volume2 × √gap.
- **volume2** = max(stage-2 volume, own × music share) — *own* = December events the venue's own site shows at
  discovery (aggregators under-list small rooms); *music share* = the venue's in-scope share of its aggregator events
  (0.5 if unknown). The own count is used only for venues with ≥ 2 DIY points, so a church's or comedy club's own
  calendar doesn't inflate it.
- **DIY points** (signals only, no hand boosts): bar / club / nightclub / lounge / cafe / gallery / small music venue
  +1; arena / stadium / concert hall / campus / museum / church −2; Oh My Rockness venue +2; Dice venue +1; DoNYC
  +0.5; ≥ 20% of its events from NYC Noise / Club Free Time / Oh My Rockness +0.5; capacity ≤ 400 +1, 400–1000 −0.5,
  > 1000 −2; ticketing seen at discovery Dice / VenuePilot / Viewcy / Eventbrite / Squarespace / Partiful / none +1,
  Ticketmaster / Live Nation / AXS / SeeTickets / Etix / Eventim −1.5.
- **Calibration** (Waverly's examples, `diy.CALIBRATION`, checked never boosted), 2026-12-11: Wonderville 2, Public
  Records 6, Baby's All Right 13, The Stone 17, TV Eye 19, Gold Sounds 26, Trans-Pecos 31, Littlefield 33, IBEAM 56,
  Nublu Classic 58, Basement 126, Rubulad 141 of 713. The last two have tiny aggregator counts and no own-site count
  (Dice widget / no calendar page), which no signal can recover. Nublu 151 has no venue id yet (`n:nublu151`).
- Group (A collector exists / B known platform without one / C custom) comes from discovery (`probes/<id>.json`);
  a group-A tag is a hint that the build step confirms. Correction (2026-12-11): discovery tagged Dice-widget venues
  as group A (`jsonld`) because dice.fm event pages carry JSON-LD; only the venue's own pages count, so 36 of them
  are group B (`dice`; no collector yet; ≥2 venues share it, so it is the first group-B collector to build).
  Corrected groups: `data/venuesites/phase2_groups.csv`.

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

## Genre round ordering (2026-12-20)
`python -m musicmap.venuesite.genre_rank` → `data/venuesites/genre_rank.csv`: one row per venue × target family
(targets and their order in `config/venuesites/genre_targets.csv`; avant-garde from genre and title words, as it has
no family in `config/genres.csv`; DIY = diy points ≥ 4). Family membership: ≥ 15% of a venue's known-genre shows
and ≥ 2 shows (GN shares, else title words), or its one family when it has ≤ 3 known shows (`thin`). Targeting
labels only, not vetted genre. Volume = January–February nights with a music show (fit / likely / borderline) in
the event display, or 2 × the venue's own-site December count from discovery for DIY-profile rooms when larger; sets
are never counted. Accepted venues are left out. Order: family priority, then group A before B before C (reuse
first; a C venue with ≥ 3× the top A/B volume moves up), then volume. Columns: access (`browser` = DICE / VenuePilot
widgets for duet), status, queue batch. First run: 98 venue × family rows; evidence for hip hop, latin, african and
avant-garde is thin because GN mostly covers the jazz rooms; Step 1 research adds evidence.

### Venues outside the core set (genre round, 2026-12-21)
Many genre venues are already in the full venue dataset (`data/display/venue_display.parquet`, ~30,400 records) but
not in `data/core/venues` (confident, open music candidates), mostly because their status is `unknown` or was set
`closed` by mistake, or the record has no address. A collector can't be accepted for them until that is fixed.
`data/venuesites/genre_noncore_listed.csv`: venues outside core whose exact normalised name has January–February
listings on aggregators (49; e.g. Cassette, Wood Shop, Bossa Nova Civic Club, Harlem Stage Gatehouse). Fixes go in
`data/curated/venues.csv` (`set_status`, `set_field`, `merge`) with the venue's own calendar as evidence, then
`python -m musicmap.venuefix apply` (first step of linking). Done so far: ISSUE Project Room (vf018–vf021), Hostos
(vf022). Exact-name matching misses renamed or differently written venues; Step 1 research should check by site too.
