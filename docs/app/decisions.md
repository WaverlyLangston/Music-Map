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
- 2026-12-07 — **Exported event range:** `export_app_data.py` exports from the 1st of the current New York month (not
  "today − 1") so `?now=` works across the month; `--all` / `--from` override. Cancelled/postponed dropped.
- 2026-12-07 — **Night vs calendar day:** the listing `date` is the night of the show; starts before 06:00 get
  `startAt` on the next calendar day. The only 'am' starts (two GatherNYC 11 am Sunday concerts) are morning shows on
  their listed day.
- 2026-12-07 — **Event name rule:** `name` is null when the folded name is only performer names plus joiners
  (with/and/feat/x/b2b…), incl. a dropped leading "the"; names that add anything ("Trio", "Christmas") are kept.
- 2026-12-07 — **Tiles:** tippecanoe (apt) from GeoJSON written by pyosmium; NYC sign abbreviations in Python
  (`scripts/app_assets/nycsign.py`); class min-zooms via `-j` filters. Sea/harbour water from osmdata water polygons.
- 2026-12-07 — **Walk graph:** sidewalks/crossings dropped (street centre lines carry the street names); path-like dead
  ends linked to the nearest edge ≤ 30 m (bridge walkways, park paths); components < 300 nodes dropped. uint16
  coordinates at 1e-5°. Raw `.bin`, no gzip (Pages does not compress it; ~5 MB is acceptable, cached CacheFirst).
- 2026-12-07 — **Subway:** NYC Subway relations only (incl. SIR, excl. PATH); one route per line pattern; part-time
  variants dropped when a full-time one exists. Muted colour = official MTA mixed 50 % toward `#BEB9B8` (gives the
  design's 6-train sage `#5FA67A` exactly). Tiles keep OSM's `colour`.
- 2026-12-07 — **Router:** snapping to the nearest edge point (grid index); the destination is snapped within the
  origin's component; off-street legs count in `meters`; `routeMany` is one bounded Dijkstra (default 4 km). Train
  options are computed in `route` only, with stations within 1.5 km (8 nearest) of each end.
