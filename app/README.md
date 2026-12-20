# Tuned in — web app

Phone-first NYC live-music app (working name "Tuned in"). Spec: `docs/app/spec.md`; data files:
`docs/app/data-contract.md`. TypeScript + Vite + Preact (+ `@preact/signals`); MapLibre GL + PMTiles + three.js are
installed for the map milestone. Live at https://waverlylangston.github.io/Music-Map/.

## Run, test, build
```bash
cd app
npm ci
npm run dev          # http://localhost:5173/Music-Map/   (add ?now=2026-12-12T19:00 to fix "now";
                     #  on a wide window ?layout=a / ?layout=b show the two alternative desktop layouts;
                     #  ?details=card shows a tapped venue in one docked card instead of the dot sheet)
npm run typecheck
npm test             # Vitest (pure logic: src/**/*.test.ts)
npm run build        # -> dist/ ; BASE_PATH=./ npm run build for the native wrap
npm run preview      # serve dist/ (service worker active)
npm run icons        # regenerate public/icons/*.png + favicon.svg (sharp); outputs are committed
npm run e2e          # Playwright checks (app/e2e; needs the map assets + a build): docs/app/checks.md
npm run e2e:accounts # Playwright: guest build has no Supabase; mocked-Supabase sign-in merge + sync (needs Chromium)
```
Accounts are off unless `VITE_SUPABASE_URL` and `VITE_SUPABASE_ANON_KEY` are set (e.g. in `app/.env.local`, git-ignored;
in CI from the repo's Actions variables). Setup: `../supabase/README.md`.
Map assets for local dev: `bash scripts/fetch_app_assets.sh` (fills `public/data/tiles|graph|transit`, git-ignored).
The small app data (`public/data/app/*.json`) is committed by the export script.

## Deploy
`.github/workflows/pages.yml` runs on pushes to `main` touching `app/**`, on manual dispatch, and after a successful
`app-assets` run. It checks out the `app-assets` branch into `public/data/` (skipped if missing), runs `npm ci`,
typecheck, tests and `npm run build`, then deploys `dist/` with `actions/deploy-pages`. Pages source must be
"GitHub Actions" (Settings → Pages).

## Layout
```
src/main.tsx, App.tsx       shell: three pages kept mounted + bottom nav + toasts
src/pages/                  MapPage (Dusk map), SearchPage, ProfilePage, Page container
src/map/                    map engine (MapLibre), static layer, three.js tubes, card/sign layout, GeoSearch
src/components/             NavBar, SearchBar, Sheet, SidePanel, Subpage, Popup, Toast, Star, focus trap,
                            EventSheet (EventBlock / EventSheet / VenueSheet), EventRow, DidYouGo
src/state/session.ts        per-session page state (sessionStorage)
src/state/layout.ts         phone / desktop layout (+ test-only ?layout=a|b), mirrored to <html data-layout>;
                            styles in src/components/desktop.css
src/state/history.ts        tabs, ?p= URL, history entries for overlays
src/state/saves.ts          stars / attended / prompt state (localStorage; Supabase user_events shape; merge())
src/state/account.ts        Supabase auth (magic link, lazy-loaded only when configured), account signal, sign out
src/state/sync.ts           account sync engine: merge on first sign-in, change queue (localStorage), retries
src/components/AccountPanel Sign in / Sign out panel of the account menu
src/state/mapFocus.ts       requestMapFocus(venueId, eventId) / consumeMapFocus() for "show on map"
src/logic/time.ts           America/New_York time rules (today, future, night, formatting), ?now= override
src/logic/search.ts         search filtering; logic/prompt.ts "Did you go?"; logic/profile.ts profile lists;
                            logic/events.ts event view model + display rules
src/data/load.ts            typed loaders for data/app/*.json; data/store.ts shared appData signal
src/routing/                walking/train routing (separate work stream)
tools/make-icons.mjs        icon generator
```

## Decisions
- **Base path / native:** `vite.config.ts` reads `BASE_PATH` (default `/Music-Map/`). Every runtime URL is built
  from `import.meta.env.BASE_URL` (`dataUrl()` in `src/data/load.ts`), so the Capacitor build (`./`) uses the same code.
- **Router: query parameter, not hash or path.** The visible tab is `?p=search` / `?p=profile` (map = bare URL).
  GitHub Pages has no SPA fallback, so path routes would 404 on reload; a query string always serves `index.html`,
  keeps other parameters like `?now=` intact, and works from the native bundle's `index.html`. Overlays (sheets,
  subpages, panels) are not in the URL — they live in the session state.
- **History:** switching tabs *replaces* the current entry (no history spam). Opening a sheet, a full-list subpage or a
  side panel *pushes* an entry, so the back gesture closes the topmost overlay; UI close buttons call
  `history.back()` so entries never pile up. Invariant: overlay entries above the base = open overlays on the visible
  page (`history.state.d`). Overlays stay open on a page you leave; returning re-pushes their entries, and leaving
  steps history back so no dead entries remain. Opening a second sheet replaces the first in place.
- **Per-session state:** `src/state/session.ts` keeps one `SessionState` (page, map camera/origin/home/selected venue/
  search text, search text + filters, profile prompt bookkeeping, overlay stacks per page, scroll offsets by key) in
  a signal persisted (debounced, flushed on `pagehide`) to `sessionStorage`. It survives tab switches and reloads,
  and resets when the browser tab or app is closed. Pages stay mounted (hidden ones are `visibility:hidden` + `inert`)
  so inputs and scroll survive switching; scroll offsets are also restored after a reload, including when content
  loads late. API: `session`, `pageState(p)`, `updatePage(p, patch)`, `updateSearchFilters`, `getScroll/setScroll`,
  `layersOf/topLayer`; navigation via `goTo(p)`, `openLayer(layer)`, `closeLayer()`, `patchTopLayer()`.
- **Time:** all rules compare New York wall-clock strings (`YYYY-MM-DDTHH:MM`) from `Intl`, so the device zone never
  matters. `?now=2026-12-12T19:00` (New York time, fixed — the clock doesn't advance) overrides `now()`.
  "Today" = not-yet-started events on today's date + events before 06:00 the next date; untimed events count for their
  whole listing date and sort after the timed events of their night.
- **Service worker (vite-plugin-pwa, generateSW, autoUpdate):** precaches the app shell only (JS, CSS, HTML, latin
  font subsets, icons). Nothing under `data/` is precached. Runtime: `data/app/*.json` NetworkFirst (fresh online,
  works offline); `*.pmtiles` **NetworkOnly** — PMTiles reads byte ranges and a SW cache can't reliably store or
  serve 206 partial responses, so tiles rely on the browser HTTP cache; `data/graph|transit/*` CacheFirst (whole
  files, 7 days).
- **Accounts:** see `docs/app/decisions.md` (M7 bullets): build-variable switch, implicit-flow magic link captured
  before the router touches the URL, merge on first sign-in, queued debounced upserts/deletes, sign-out keeps the
  device copy as guest data.
- **Type:** Instrument Serif for names, DM Mono for details *and* all UI chrome (one consistent voice with the Dusk
  cards), Overpass 700 reserved for street signs. Fonts are self-hosted via Fontsource.
- **Theme:** dark only; CSS variables in `src/styles/theme.css`; text colours checked for WCAG AA on the plum
  backgrounds; reduced motion disables transitions; safe-area insets via `env(safe-area-inset-*)` and
  `viewport-fit=cover`.
