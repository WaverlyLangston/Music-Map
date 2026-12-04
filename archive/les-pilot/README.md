# LES pilot (archived)

The first attempt (Nov–Dec 2026) was an end-to-end app for three Lower East Side / East Village ZIPs
(10002, 10003, 10009): event scraping, venue matching, artists, a walking-time grid and a phone PWA.
On 2026-12-01 the project pivoted to building a citywide venue dataset from downloaded lists
(see `docs/playbook/`). The pilot code is no longer used and was removed from `main`.

**Last commit with the full pilot:** `ec24ebdd8957e17a0bf2af57b7db452f16e5738a`
Browse it: https://github.com/WaverlyLangston/Music-Map/tree/ec24ebdd8957e17a0bf2af57b7db452f16e5738a
(A tag `les-pilot-final` was planned but the session could not push tags; create it with
`git tag -a les-pilot-final ec24ebd -m "LES pilot, last state" && git push origin les-pilot-final`.)

## What was removed from main
| Path at that commit | What it was |
|---|---|
| `musicmap/__main__.py`, `db.py`, `schema.sql`, `export.py` | Pilot pipeline runner, DuckDB schema, export to `web/data/*.json` |
| `musicmap/sources/` | Leads (Songkick, Dice, DoNYC, OMR), reference data (OSM, Overture, SLA, DOHMH) |
| `musicmap/match/` | Venue matching: rules + Splink (name ≥ 60 for Splink-only links) |
| `musicmap/events/` | Event parsers per platform, event resolution, artists, MusicBrainz |
| `musicmap/walk/` | H3 res-9 grid + r5py walking matrix (≤ 30 min) |
| `musicmap/geocode.py`, `quality.py`, `metrics.py`, `vetting.py`, `probe.py` | Geocoding, 15 quality checks, metrics, vetting sheet, probes |
| `web/` | The MapLibre PWA |
| `.github/workflows/pipeline.yml`, `check.yml`, `pages.yml` | Pilot pipeline, live-site check, Pages deploy |
| `triggers/run.txt`, `urls.txt`, `explore2-4.txt`; `scripts/run_remote.sh`, `check_live.py`, `rawdump.py` | Pilot triggers and helpers |
| `EXPERIMENTS.md`, `docs/{health,metrics,quality,vetting}.md`, `docs/screens/` | Pilot decisions (E1–E7), reports, screenshots |
| `data/*.parquet`, `data/leads`, `data/probe`, `data/reference`, `data/vetting` | Pilot data |

The `raw-cache` branch (gzipped pilot pages) is untouched.
The live PWA at https://waverlylangston.github.io/Music-Map/ stays at its last deploy; nothing redeploys it now.
Kept from the pilot and still used: `musicmap/fetch.py`, `musicmap/config.py`, `musicmap/parsers.py`
(moved from `musicmap/events/parsers.py`; `_zip` and `nextjs_events` moved in from `sources/leads.py`).

## Restore
- One file or folder: `git checkout ec24ebd -- musicmap/walk`
- Everything, on a branch: `git switch -c les-pilot ec24ebd`

Lessons from the pilot that still apply are in `docs/playbook/venues/pilot-appendix.md`.
