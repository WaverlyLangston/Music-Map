# App checks ("Tuned in")

Independent checks of the web app against `docs/app/spec.md` (and the Dusk brief, Project doc
`claude/tuned-in-dusk-map-prompt.md`). Playwright end-to-end suite in `app/e2e/`, Vitest unit tests in `app/src/**`.

## How to run
```bash
bash scripts/fetch_app_assets.sh          # tiles / walk graph / subway into app/public/data (gitignored)
cd app && npm ci
npm test                                  # Vitest (pure logic)
npm run build && npm run e2e              # Playwright vs `vite preview` (starts it itself on :4173)
npm run e2e -- --project=phone-390 -g "first load"   # a subset
npm run e2e:summary                       # e2e/results/summary.md from e2e/results/results.json
E2E_BASE_URL=https://waverlylangston.github.io/Music-Map/ npm run e2e   # against the live site
```
- Chromium only, WebGL on SwiftShader (`--use-angle=swiftshader`), so it runs headless anywhere. Locally use the
  preinstalled browsers; CI runs `npx playwright install --with-deps chromium`.
- Screenshots: `app/e2e/screenshots/<viewport>/*.png` (DPR 2 on phones); results: `app/e2e/results/` (both gitignored). Measure the load budget alone (`npm run e2e:load`, one worker) — next to other tests the numbers are inflated.
- NYC GeoSearch is mocked (`page.route`), so no test depends on the live geocoder.
- **CI:** `.github/workflows/app-checks.yml` — after every successful `pages` deploy, on manual dispatch
  (`gh workflow run app-checks`) and on PRs touching `app/**`. Builds with the `app-assets` branch in
  `app/public/data/`, runs typecheck, Vitest and Playwright, writes the summary to the run page and force-pushes
  screenshots + results + summary as one commit to the orphan branch **`app-checks`** (not for PRs; also a run
  artifact). The job fails when a check fails.
- **Test hook:** `?debug=1` exposes `window.__tunedin` (only then): `snapshot()` = what the map draws in container px
  (dots with radius, routes, stubs, tube pipes and shafts, card and sign rects, origin, camera, layout counter),
  `view()` = the zoom-rule inputs (every venue with shows today and its walking metres) and the chosen ids,
  `engine`, `firstPaintAt()`. Cards carry `data-id`.

## What is checked
| group | spec file | what |
|---|---|---|
| First load | `compose.spec.ts` | 5 December evenings (12-04 20:00, 12-12 19:00, 12-13 00:30 after midnight, 12-24 21:00 near-empty, 12-31 23:30) × location granted at Astor Place / denied / Boston (fallback) on 390×844; Astor on every night + denied/Boston on 12-12 at 360×780 and 1440×900. **Today rule** re-implemented independently over `app.json` (not-yet-started events of today + before 06:00 tomorrow; untimed for their listing date; an event at its start minute has started). **Zoom rule** re-derived from the page's own walking distances (nearest 3 venues within 2.4 km, widening past it to reach 3). Origin = user location, else a fallback near ≥ 3 venues with shows. Cards = chosen venues, on screen, clear of search bar / reset / nav bar; card text `8:00 PM \| 4 min walk` / `time not listed`, ≤ 2 acts, `or (6) 9 min`, Instrument Serif name. **Overlaps** from the debug snapshot: hard = card×card, card×composition dot, card×you-dot, card×walking route, card cut off; soft (reported as annotations) = stubs, tube pipes/shafts, signs (rotated rects), other venues' dots. Text ≥ 11 px. Fallback random per session, kept on reload. |
| Interactions | `interact.spec.ts` | pan → routes and cards stay, dots glow; reset → same origin, venues, zoom and centre as the first load; tap a dot → route + detail card, no sheet, never zoomed out, route kept on pan / wheel / double tap (`card.spec.ts`); tap empty map → closed, composition back on screen without overlaps; address search (mocked GeoSearch) → search pin, origin moved, 3 venues, you-dot kept; venue search → its card reads "here"; outside NYC → friendly message; "show on map" from the search page → map, that venue's detail card; you-dot drawn at the origin. |
| State & history | `state.spec.ts` | search text, filter, scroll and map camera survive tab switches and reload; a new context starts at defaults. Star → Saved filter (1 row) → profile Upcoming. "attended?" disabled before the start, enabled from it (untimed event: from its date) → Recent shows. "Did you go?" not before 06:00, once at 10:00 the next day (new tab, same storage), Yes recorded, Ask me later re-asked only on a later day, No recorded, never again after. Back button closes the dot sheet, search event sheet, profile subpage, account second panel, then the menu. Known gap (expected-fail test): a started *timed* show can't be marked attended the same night. |
| Accessibility | `a11y.spec.ts` | axe (WCAG 2.1 A/AA) on map, dot sheet (starred), search, each filter editor, Saved, search event sheet, profile, subpage, account menu, sign-in panel, "Did you go?" popup — no serious/critical; text ≥ 11 px on each. |
| Console | every test | no console error / warning / page error (SwiftShader/GPU driver warnings ignored). |
| Load | `load.spec.ts` | 390×844, CDP 4G (9 Mbps / 1.5 Mbps / 150 ms RTT) + 4× CPU, cold cache. First map paint = style + visible tiles loaded and the you-dot on screen (target < 3 s); full composition = first layout + 320 ms fade. Also unthrottled. |
| Unit (Vitest) | `src/**/*.test.ts` | today rule (`time.test.ts`, `mapdata.test.ts`), zoom rule + search view + fallback (`zoom.test.ts`), routing (`astar`, `graph`, `stubs`), train rule (`train.test.ts`), search filters (`search.test.ts`), merge + sync (`saves.test.ts`, `sync.test.ts`), prompt, profile lists, session, card placement (`map/layout.test.ts`). |

## Latest results
2026-12-07: Actions runs [47865695312](https://github.com/WaverlyLangston/Music-Map/actions/runs/47865695312)
(after `pages`, commit `dbb5ef0`: 74 pass, 0 fail, 3 known gaps) and
[47869563497](https://github.com/WaverlyLangston/Music-Map/actions/runs/47869563497) (dispatch, commit `2f0f521`:
71 pass, 3 fail — two NYE overlap cases and an axe contrast reading taken mid-fade, since fixed in the test), plus
local runs the same day. Full table of the latest run: `app-checks` branch, `README.md` / `results/summary.md`.

| group | 390×844 | 360×780 | 1440×900 | notes |
|---|---|---|---|---|
| First load: today rule, zoom rule, origin/fallback, card text | pass (15/15) | pass (7/7) | pass (7/7) | |
| Cards: hard overlaps (cards, composition dots, you-dot, routes, edges) | **fail 0–2/15** (varies by run) | pass | pass | NYE 23:30 when the random fallback point lands in the West Village jazz cluster: a card over a neighbour's dot/route (5 venues within ~300 m). Before the layout fix: 5/15. |
| Cards: soft overlaps (stubs, tubes, signs, other venues' dots) | reported on 6/15 | 3/7 | 0/7 | mostly another venue's dot or a tube under a card on dense nights (annotations in the summary) |
| Text ≥ 11 px (all pages, sheets, panels) | pass | pass | pass | fixed (was 9.5–10.5 px) |
| Pan fade, glow, reset, tap-to-route, tap empty, search zoom (address, venue, outside NYC), show on map | pass | pass | pass | |
| State: tab switch / reload / new session; star → Saved → Upcoming; attended; "Did you go?"; back button | pass | pass | pass | known gap below (expected-fail test) |
| axe (WCAG 2.1 A/AA), serious/critical | pass | pass | pass | fixed card label mismatch; scans now wait for slide/fade-in animations |
| Console errors/warnings | pass | pass | pass | |
| Vitest | 106 pass (14 files) | | | added `mapdata.test.ts`, `map/layout.test.ts` |

**Load (390×844, 4G 9/1.5 Mbps, 150 ms RTT, CPU 4×, cold cache, SwiftShader WebGL):**

| where | first map paint (target < 3 s) | full composition | MapLibre first render | transferred before first paint |
|---|---|---|---|---|
| Actions (ubuntu-latest), 2 runs | 2.95 s / 2.91 s (pass, barely) | 10.7 s | 1.8–1.9 s | JS 338 KB, tiles 139 KB, app data 125 KB, fonts 51 KB |
| Workspace, run alone | **3.5 s (fail)** | 12.5 s | 1.8 s | same |
| Workspace, unthrottled | 1.3 s | 3.3 s | 0.4 s | |

Full composition waits for the walk graph (~5 MB raw `walk.bin`, fetched in the routing worker after the first
paint — not in the byte counts above) and the routes; on 4G that is ~5 s of download alone.

**Known gaps / open (not fixed — design or spec decisions):**
- *Attended the same night (medium):* a starred timed show leaves Upcoming, search and the map at its start, so its
  "attended?" box (enabled from the start) can't be reached until "Did you go?" the next morning. Untimed shows are
  fine (listed all day). Expected-fail test `known gap: …` flips to failing once fixed.
- *Load (medium):* first paint is at the 3 s line (JS 338 KB before paint: MapLibre chunk loads after the app
  shell; PMTiles header → directory → tiles are three sequential round trips); full composition 11–13 s on 4G
  because of the 5 MB walk graph.
- *Dense clusters (medium):* 5 venues inside ~300 m (West Village jazz clubs, Astor/East Village) give long leaders
  (up to 240 px) and occasional card-over-tube/dot; a different card arrangement (e.g. a stacked callout column) is a
  design decision.
- *After midnight (low/medium):* at 00:30 the "today" cards show the new date's evening shows ("6:30 PM") with no
  day — reads like tonight. Consider "Sun 6:30 PM" after midnight.
- *Browse mode (low):* composition venues keep their ringed dots after the fade; other venues glow as plain dots.
- *Data (low):* non-music listings appear (e.g. a Jerry Seinfeld show at the Beacon Theatre on Dec 12).
