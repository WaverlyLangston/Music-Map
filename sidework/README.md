# Side work (vet-venue-map-work)

Collector work done outside the Venue App project's own sessions, kept apart so it never changes their collectors,
configs, data or workflows.

- New files only. Nothing here is read by the daily venue-site collection (`config/venuesites/` is not touched).
- Each platform gets a folder: `sidework/<platform>/` with its configs, hand-checked samples and notes. The platform
  module itself is a new file in `musicmap/venuesite/plat/` (found by `adapters.resolve`; no shared code is edited).
- Test runs: `.github/workflows/sidework-<platform>.yml`, started only by a push that changes
  `sidework/<platform>/run.txt` on the side branch. Output is committed to `sidework/<platform>/out/` on the side branch only, never to main.
- `claims.csv` lists the venues this side work has taken, so the Venue App project can skip them.
- Bringing a vetted collector into the project (moving configs into `config/venuesites/`, samples into
  `scrapercheck/samples/`, accepting it) is left to Waverly and the Venue App project.

## AEG Presents (`sidework/aeg/`)

- Adapter: `musicmap/venuesite/plat/aeg.py` (shared by all four venues; per-venue settings in `sidework/aeg/configs/`).
- `run.txt` first word: `probe` (find the data files), `schema` (read them in full), `collect` (tests, collect the four
  configs in the runner, score against `sidework/aeg/samples/`).
- Samples were read in a browser: the AEG pages are drawn by script, so a plain fetch shows no shows.
