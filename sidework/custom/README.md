# Custom venue sites (side work, rough drafts, NOT VETTED)

Built 2026-12-15 on branch `custom-collector` for venues that had no collector and whose platform had no progress in
the Venue App project or the earlier side work (WordPress, AEG and Tockify were left out). Venues ranked under 50 in
`phase2_rank.csv` were skipped so this work stays out of the Venue App project's way.

- Configs: `configs/<venue_id>.yaml`, all `status: building`. They are not in `config/venuesites`; the test workflow
  copies them in only inside its own runner.
- New readers (new files, nothing existing was changed): `musicmap/venuesite/plat/month_grid.py`, `date_lines.py`,
  `spektrix.py`, `wix_warmup.py`, `card_dates.py`, `next_data.py`.
- Test workflow: `.github/workflows/sidework-custom.yml`, runs only on pushes to `custom-collector` that change
  `sidework/custom/run.txt`. `fetch URL...` saves pages; `collect [ids]` runs the drafts. Output goes to the
  `custom-out` branch and a run artifact, never to `main`.
- Offline check: `PYTHONPATH=. python3 sidework/wordpress/local.py sidework/custom/configs/<id>.yaml <fetch_out dir>`.
- Per-site time, approach, hard parts and quick-check result: `SITES.md`.

## Status: not vetted

Quick checks only, against pages fetched from GitHub's runners on 2026-12-15. Before any config joins the venuesites
workflow it needs the Venue App project's acceptance process (`accept.py` and a checker who did not build it).
