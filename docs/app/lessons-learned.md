# Lessons learned — app build

- **Write the data contract first.** Parallel builders (data, shell, pages, map) stayed compatible because
  `docs/app/data-contract.md` existed before any code; update it whenever an output changes.
- **Heavy assets off `main`.** Tiles and the walk graph live on the orphan branch `app-assets` (force-pushed), so
  rebuilds don't grow history; Pages merges them at build time.
- **Geofabrik can refuse Actions runners.** Retries and mirror fallbacks are in `app-assets.yml`; a failed run is
  usually fine to re-run 15 minutes later.
- **tippecanoe per-feature zoom limits dropped features**; use layer filters instead.
- **Workflow-level concurrency cancels real deploys** when a `workflow_run`-triggered run is skipped; keep
  concurrency at job level.
- **Actions artifacts can't be downloaded from the Claude workspace** (proxy blocks GitHub's storage); commit
  results to a branch instead.
