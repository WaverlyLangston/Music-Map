# Coverage-lead collectors (side work, rough drafts, NOT VETTED)

Built 2026-12-31 on branch `coverage-collectors` (QUEUE row cov-1) for the top leads of the coverage research
(`data/research/continued-by-duet.md` on branch `research-coverage`). Same pattern as `sidework/custom/`: new files
only, nothing is read by the daily collection, nothing reaches the map.

- Venue-site drafts: `configs/<venue_id>.yaml`, `status: building`, not in `config/venuesites`.
- Multi-venue drafts (event sources): `sources.py`, registered only by `run_events.py`, never by the events workflow.
- Test workflow: `.github/workflows/sidework-coverage.yml`, started only by a push to `coverage-collectors` that
  changes `run.txt`. Output goes to the `coverage-out` branch.

## Status: not vetted
Bringing any of these into the project needs the Venue App acceptance process (`accept.py`, a checker who did not
build it) and Waverly's yes.
