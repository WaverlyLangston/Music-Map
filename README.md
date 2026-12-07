# app-assets (generated — do not edit)

Map assets for the Music Map web app, built from OpenStreetMap by the `app-assets` workflow on `main`
(`.github/workflows/app-assets.yml`, generators in `scripts/`). This orphan branch is force-pushed as a single
commit on every build; `MANIFEST.json` says when and from which extract.

| Path | What |
|---|---|
| `tiles/nyc.pmtiles` | Vector tiles (MVT in PMTiles), z10–15: `water`, `park`, `street` (`name`, `sign`, `class`), `subway` (`ref`, `colour`), `station` (`name`, `lines`) |
| `graph/walk.bin`, `graph/walk.json` | Pedestrian routing graph; layout in `walk.json` |
| `transit/subway.json` | Subway lines (colours), stations with entrances, one route shape per line pattern |

Contract: `docs/app/data-contract.md` on `main`. How to rebuild: `docs/app/data-pipeline.md`.
Local dev copy: `bash scripts/fetch_app_assets.sh` (on `main`).

Data © OpenStreetMap contributors, available under the Open Database License (ODbL 1.0).
