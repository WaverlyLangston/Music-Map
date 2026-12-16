# Side work (vet-venue-map-work)

Collector work done outside the Venue App project's own sessions, kept apart so it never changes their collectors,
configs, data or workflows.

- New files only. Nothing here is read by the daily venue-site collection (`config/venuesites/` is not touched).
- Each platform gets a folder: `sidework/<platform>/` with its configs, hand-checked samples and notes. The platform
  module itself is a new file in `musicmap/venuesite/plat/` (found by `adapters.resolve`; no shared code is edited).
- Test runs: `.github/workflows/sidework-<platform>.yml`, started only by a push that changes
  `sidework/<platform>/run.txt` on the side branch. Output is committed to `sidework/<platform>/out/` on the side branch only, never to main.
- `claims.csv` listed the venues this side work had taken. **Retired 2026-12-16:** check venues out in
  [docs/QUEUE.md](../docs/QUEUE.md) instead.
- Since 2026-12-16 the drafts also run from main: `scripts/run_venuesites.sh "side,<venue ids|all>"` writes to
  `data/venuesites/side/`, which `emit` never reads.
- Bringing a vetted collector into the project (moving configs into `config/venuesites/`, samples into
  `scrapercheck/samples/`, accepting it) is left to Waverly and the Venue App project.

## AEG Presents (`sidework/aeg/`)

- Adapter: `musicmap/venuesite/plat/aeg.py` (shared by all four venues; per-venue settings in `sidework/aeg/configs/`).
- `run.txt` first word: `probe` (find the data files), `schema` (read them in full), `collect` (tests, collect the four
  configs in the runner, score against `sidework/aeg/samples/`).
- Samples were read in a browser: the AEG pages are drawn by script, so a plain fetch shows no shows.

### Status: not vetted — do not add to the venuesites workflow yet

These four collectors (Racket, Webster Hall, Brooklyn Steel, Terminal 5) have **not** been through the Venue App
project's acceptance process (`docs/venuesites/playbook.md` section 6, `musicmap/venuesite/accept.py`). They need that
vetting, by a checker who did not build them, before anyone copies the settings into `config/venuesites`, sets
`status: accepted`, or adds them to the venuesites workflow. Waverly will tell the venue project when to pick this up.

What was checked here (2026-12-14): 10 hand-read December shows, scored with scrapercheck: 10/10 found, 64/64 core
fields right (second run).

Gaps against the acceptance process:
- Built and checked by the same agent; acceptance needs a separate checker.
- Full live-calendar recall was confirmed only for Racket and Webster Hall; Brooklyn Steel's and Terminal 5's whole
  December calendars were not counted.
- 10 shows in total (Terminal 5: 1, Brooklyn Steel: 2), far below the ~30 per venue that `accept.py sample` draws.
  Adding January shows would give enough.
- No `accept.py stability` comparison: the two runs were about an hour apart, with a code change between them.
- Two Racket shows (Holidelic, DJ Amsal) had performers left unscored because the headliner is only in the title.
- Nothing recorded in `data/venuesites/acceptance.csv` or `docs/venuesites/acceptance/`.

## Tockify (`sidework/tockify/`)

- Adapter: `musicmap/venuesite/plat/tockify.py`, shared by Seeds, The Red Lion and Sunny's (settings in
  `sidework/tockify/configs/`). Details, results and gaps: `sidework/tockify/README.md`.

### Status: not vetted — do not add to the venuesites workflow yet

Same as AEG: these three collectors need the Venue App project's acceptance process, by a checker who did not build
them, before anyone copies the settings into `config/venuesites`, sets `status: accepted`, or adds them to the
venuesites workflow. Waverly will tell the venue project when to pick this up.

## WordPress venues (`sidework/wordpress/`)

- One rough draft per venue (10 so far), most on existing readers; new readers `wp_cards.py`, `text_lines.py` and
  `wp_rest.py` in `musicmap/venuesite/plat/`. Plugin sort, drafts table and status in `sidework/wordpress/README.md`;
  per-site time and notes in `sidework/wordpress/SITES.md`.
- `run.txt` first word: `probe`, `feeds`, `fetch URL...` or `collect [venue ids]`. Output goes to the `wordpress-out`
  branch, not to this folder.

### Status: not vetted — do not add to the venuesites workflow yet

Quick checks only (2026-12-15). These drafts need the Venue App project's acceptance process, by a checker who did not
build them, before anyone copies a config into `config/venuesites`. Three venues sometimes get a bot-check page from
GitHub's runners; see `sidework/wordpress/README.md`.

## Custom venue sites (`sidework/custom/`)

- One rough draft per venue (29) for venues with no collector and no platform progress, mostly hand-built
  sites plus a few shared platforms nobody had started (Spektrix, Live Nation, Wix, EventON). New readers
  `month_grid.py`, `date_lines.py`, `spektrix.py`, `wix_warmup.py`, `card_dates.py` and `next_data.py` in `musicmap/venuesite/plat/`. Configs in
  `sidework/custom/configs/`; per-site time and notes in `sidework/custom/SITES.md`; overview in
  `sidework/custom/README.md`.
- `run.txt` first word: `fetch URL...` or `collect [venue ids]`. Output goes to the `custom-out` branch.

### Status: not vetted — do not add to the venuesites workflow yet

Quick checks only (2026-12-15). These drafts need the Venue App project's acceptance process, by a checker who did not
build them, before anyone copies a config into `config/venuesites`.
