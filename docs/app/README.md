# App — "waves" (working name; "Tuned In" until 2026-12-29)

The phone-first web app (installable PWA) that shows live music near you in NYC. The native apps will later wrap
this same build with Capacitor. Live: **https://waverlylangston.github.io/Music-Map/**

| Read | For |
|---|---|
| [spec.md](spec.md) | The UI spec (repo copy of the Project doc `claude/app-ui-spec.md`; keep in sync) |
| [data-contract.md](data-contract.md) · [data-pipeline.md](data-pipeline.md) | What the build scripts produce and how to rebuild it |
| [decisions.md](decisions.md) · [open-decisions.md](open-decisions.md) · [lessons-learned.md](lessons-learned.md) | Choices made, choices waiting on Waverly, next time |
| [prompts/](prompts/app-web-build-prompt.md) | The build prompt (verbatim) |
| [../../app/README.md](../../app/README.md) · [../../supabase/README.md](../../supabase/README.md) | Developer notes (code layout, routing, state); account setup |

## Run locally
```bash
bash scripts/fetch_app_assets.sh      # map tiles, walk graph, subway data from the app-assets branch (gitignored)
cd app && npm ci && npm run dev       # http://localhost:5173/Music-Map/  (add ?now=2026-12-12T19:00 to fix "now")
npm run typecheck && npm test && npm run build
```

## Rebuild data
- **Events, venues, performers** (`app/public/data/app/`): rebuilt by `bash scripts/run_linking.sh` (last step:
  `python scripts/export_app_data.py`). Commit and push; the `pages` workflow redeploys.
- **Map assets** (tiles, walk graph, subway): change `triggers/app-assets.txt` (or Actions → app-assets → Run
  workflow). ~7 min in Actions; force-pushes the `app-assets` branch, then `pages` redeploys automatically.

## Deploy
Any push to `main` touching `app/**` runs `.github/workflows/pages.yml`: checks out `app-assets` into
`app/public/data/`, typecheck, Vitest, build, deploy to GitHub Pages. Accounts switch on when the repo has the
Actions variables `VITE_SUPABASE_URL` and `VITE_SUPABASE_ANON_KEY` (see `supabase/README.md`).
