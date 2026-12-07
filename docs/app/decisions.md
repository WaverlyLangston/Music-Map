# App build decisions

Short dated bullets; newest at the bottom. Details live in `app/README.md` and `docs/app/data-contract.md`.

- 2026-12-07 — **Stack:** TypeScript + Vite + Preact 10 + `@preact/signals`; Vitest; vite-plugin-pwa. MapLibre GL,
  `pmtiles` and three.js installed for the map milestone. (Preact 11 was tried and dropped back to 10 for ecosystem
  compatibility — `@preact/signals` and the Vite preset target 10.)
- 2026-12-07 — **Base path:** `BASE_PATH` env (default `/Music-Map/`; `./` for the Capacitor wrap); all runtime URLs from
  `import.meta.env.BASE_URL`. No native-only code paths.
- 2026-12-07 — **Router:** tab in the query string (`?p=search|profile`, map = bare URL). Pages has no SPA fallback, so
  no path routes; query strings keep `?now=` intact and work from the native `index.html`. Overlays are not in the URL.
- 2026-12-07 — **History:** tab switches replace the entry; sheets, subpages and side panels push one, so the back
  gesture closes the topmost overlay of the visible page; UI close = `history.back()`. History depth above the base
  always equals the visible page's open overlays.
- 2026-12-07 — **Session state:** one typed store in `sessionStorage` (`app/src/state/session.ts`): page, map camera /
  origin / home / selected venue / search text, search text + filters, overlay stacks per page, scroll offsets. Pages
  stay mounted; survives tab switches and reloads, resets with a new tab / app launch.
- 2026-12-07 — **Time:** New York wall-clock strings via `Intl`; `?now=` is New York time and fixed. Untimed events are
  "today" for their whole listing date and sort after the timed events of their night (`startSortKey`).
- 2026-12-07 — **Service worker:** precache app shell only (latin font subsets); `data/app/*.json` NetworkFirst;
  `.pmtiles` NetworkOnly (range requests; HTTP cache only); `data/graph|transit` CacheFirst.
- 2026-12-07 — **Type in chrome:** DM Mono for all UI chrome (nav, search, sheets, tables) alongside Instrument Serif
  names; Overpass only for street signs.
- 2026-12-07 — **Pages deploy:** `.github/workflows/pages.yml` (push to `app/**`, dispatch, after `app-assets`) checks out
  the `app-assets` branch into `app/public/data/`, tests, builds and deploys with `actions/deploy-pages`; replaces the
  old LES-pilot PWA.
