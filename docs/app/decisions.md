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
- 2026-12-07 — **Saves (M5/6):** `app/src/state/saves.ts`, localStorage `tunedin.saves.v1`, one row per event shaped like
  Supabase `user_events` (+ optional `snapshot.pids` for performer cards). Unstar deletes the row unless attended is set.
  Attended only once started (`hasStarted`, `?now=` aware). `merge(device, account)`: latest `starred_at` (stars union),
  attended by later `attended_set_at` (set beats null, tie → true), prompt_state asked > later > pending, device snapshot.
- 2026-12-07 — **"Did you go?":** due from 06:00 on the day after the event's night (`isNightOver`; night = listing
  date, or the previous date for 00:00–05:59 starts); once per app open (session `promptsShown`); "Ask me later"
  stores the day in localStorage `tunedin.prompt.v1` and re-asks on a later calendar day; oldest show first.
- 2026-12-07 — **Search:** time filters use the night clock (00:00–05:59 counts after 23:59) and drop untimed events;
  date filter is the listing date, never before today. Results render in steps of 120 rows (IntersectionObserver +
  "show more"), rows use `content-visibility:auto`. Filter editors open one at a time under the chips.
- 2026-12-07 — **Overlays on scrolling pages** (search/profile sheets, profile subpages) are `position: fixed` above the
  nav bar so they don't scroll with the page content. Map focus from other pages: `requestMapFocus(venueId, eventId)`
  → `session.map.focusRequest` (map consumes with `consumeMapFocus()`). Shared data signal: `data/store.ts`.
- 2026-12-07 — **Accounts (M7) switch on by build variables:** `VITE_SUPABASE_URL` + `VITE_SUPABASE_ANON_KEY` (repo
  Actions variables, or secrets of the same name, passed to `npm run build` in `pages.yml`). Unset → `ACCOUNTS_ENABLED`
  is a compile-time false, the `import('@supabase/supabase-js')` is dead code and guest builds ship no Supabase chunk
  (checked by `npm run e2e:accounts`). Table + RLS: `supabase/migrations/0001_user_events.sql`; setup steps:
  `supabase/README.md`. The anon key is public by design; no service key anywhere.
- 2026-12-07 — **Magic link, implicit flow:** the link carries tokens in the URL hash, so it works even when opened in
  another browser (PKCE would need the same browser). `captureAuthCallback()` runs before `initHistory()` (whose
  `replaceState` would drop the hash), strips only auth parameters (keeps `?p=` / `?now=` and `history.state`), and
  `setSession()` installs the tokens (`detectSessionInUrl: false`). Redirect = base URL + `?p=profile`.
- 2026-12-07 — **Sync (`state/sync.ts`, testable with a fake client):** first sign-in of a user on a device →
  `merge(device, account)`, written to both (only rows that differ are upserted, every row with the user's id). Later
  opens with the same user → the account wins, except rows changed here and not yet pushed; rows synced before and
  gone from the account were deleted on another device and go here too (no resurrection). Every saves change queues
  its event id (localStorage `tunedin.syncq.v1`, per uid) and is pushed debounced (800 ms): row present → upsert, gone →
  delete; failures retry with backoff (2 s → 60 s) and on the `online` event, one friendly toast per failure streak.
  Sync bookkeeping: `tunedin.account.v1` (uid + synced ids).
- 2026-12-07 — **Sign-out keeps a device copy:** pending changes get ≤ 3 s to push, then the local session
  (`scope: 'local'`, this device only) and the sync bookkeeping are cleared; the saves stay on the device as guest data
  (nothing deleted). Signing in again — same or another account — merges them in like any first sign-in.
- 2026-12-07 — **Map page (M4) structure:** `pages/MapPage.tsx` decides what to show (origin, items, mode, selection,
  search); `map/engine.ts` (MapLibre, lazy chunk) decides how: camera solving, fades, tube nudging, card/sign layout.
  three.js (`map/tubes.ts`) is a second lazy chunk, loaded only when a train option is drawn (or warmed after the
  first composition). The walk graph worker starts after MapLibre's first render, so tiles load first. MapLibre 6
  needs its worker file: `setWorkerUrl(…maplibre-gl-worker.mjs?url)`.
- 2026-12-07 — **Camera:** pitch 52, bearing 0, rotation/pitch gestures off. The camera is solved by trial `jumpTo`s
  (binary search on zoom) so the origin sits ~36 % down the screen, centred, and every chosen venue fits inside the
  screen minus card padding (top: search bar + 62 px, sides 26, bottom 84). The origin may slide sideways (to 24/76 %)
  or lower (to 56 %) when that zooms in noticeably (small preference penalties). Min span 450 m across.
- 2026-12-07 — **Zoom rule** (`logic/zoom.ts`, tested): candidates are one per venue (its next show today), so "the
  nearest 5" are five places; cap 2.4 km walking; at least 3 (widening past the cap); min span 450 m. Search keeps the
  home view's span (bounds metres) unless it holds > 5 venues (→ nearest 5) or none (→ first-load rule). Camera is
  framed first from straight-line ×1.25 estimates, then reframed if walking distances change the set.
- 2026-12-07 — **Fallback origin** (`logic/fallback.ts`): venues with shows today; cluster = venues within 700 m;
  pick a cluster head with 3+ (weighted by size; biggest clusters on quiet nights), centroid + up to 140 m random
  jitter, snapped onto the street graph (`nearest` worker call). Stored as `session.map.home` (kind `fallback`), so tab
  switches and reloads keep it; a new session picks again. NYC test = rough five-borough polygon (`logic/geo.ts`).
- 2026-12-07 — **Static:** a 2D MapLibre custom layer, full-screen fragment shader (value-noise TV snow at ~1.15 CSS
  px grain, plum-grey, alpha 0.42, gentle large-scale variation). The clearing comes from a 1/3-resolution screen
  mask canvas redrawn every frame (routes projected and stroked in 4 widening, fading passes: 10/18/28/40 m with
  pixel minimums 12/21/32/46 px so it reads at the composition zoom; stubs 10/18 m; origin thinning = radial gradient
  of max(300 m, 80 px)), uploaded as a texture and sampled with a 9-tap blur — soft edges, cheap on phones.
- 2026-12-07 — **Routes/stubs:** GeoJSON line layers above the static: route #EFE6DA 3 px over a blurred dark shadow;
  stubs (first 28 m of each named street meeting the route, `routing/stubs.ts` in the worker) 2.2 px with a fading
  line-gradient. Basemap streets #3E3749 at 0.6 under the static; water #130F1A, parks #221D2A, both translucent
  so tubes read beneath them.
- 2026-12-07 — **Tubes:** three.js custom layer in local metres around the origin (one model matrix onto MapLibre's
  mercator `mainMatrix`). Depth = 150 CSS px and diameter = 16 CSS px converted to metres at the composition zoom
  (perspective-aware px/m at the origin). One swept TubeGeometry per train option: shaft down → quadratic bend →
  centripetal Catmull-Rom along the stop-to-stop slice → bend → shaft up (no joints). Glossy shader (wrapped diffuse,
  tight specular toward the tilted camera, rim), back-face additive halo, floor glow ribbons in the line colour at
  1.75× depth, faint grid floor fading out, dark veil at half depth. The tube scene clears depth before/after itself.
  Each tube may be shifted by ≤ 60 m (25 candidates) to minimise on-screen overlap with walking routes (underground
  points projected with the last frame's matrix). Line circles = flat (`icon-pitch-alignment: map`) symbol icons
  drawn on a canvas per line (Overpass 700; dark letter on N/Q/R/W).
- 2026-12-07 — **Cards and signs:** DOM overlay, positioned every frame from geo anchors + screen offsets. Layout runs
  on `idle`: an occupancy grid (4 px) of chrome (hard), routes, stubs, pipes, shafts, circles, dots, signs and
  earlier cards (hard); each card tries 16 directions × 8 gaps and takes the cheapest (overlap ≫ leader crossing >
  gap). Signs: each destination's two longest named stretches ≥ 45 m, one sign per street name across routes, slid
  along the stretch to avoid dots/circles/other signs, rotated to the street's screen angle (kept readable).
- 2026-12-07 — **Modes:** user pan/zoom (`movestart` with an originalEvent) → `mode: 'browse'`: composition fades
  (320 ms; instant with reduced motion), every venue with shows today glows. Tapping a dot routes from the current
  origin (and frames origin + venue above the half sheet), shows its card/route only and opens the `VenueSheet`;
  empty-map tap / back / close returns to the base mode. Reset restores home and the first-load view.
- 2026-12-07 — **Search:** venue names/aliases first (prefix > word start > substring), then NYC GeoSearch
  autocomplete (250 ms debounce, aborts, results outside NYC dropped); submit = exact venue, else GeoSearch `search`;
  friendly messages for no match and for network failure. A searched venue's own card reads "here".
- 2026-12-07 — **M8 map polish — framing:** `engine.frame()` now also fits the drawn walking routes (thinned vertices)
  and each tube slice with its shafts (tube points dropped by `TUBE_DEPTH_PX · sin(pitch)` at the local scale must stay on
  screen; tubes may reach into the bottom card padding, never under a sheet). After the zoom is solved the whole
  composition is centred in the free area (origin moves up/down/sideways, re-solved; a zoom loss ≤ 0.4 is accepted
  because lower on screen is nearer the camera), so wide, flat compositions no longer leave the bottom 35–40 % empty.
  `compose()` reframes once routes and trains are known; tapping a dot reframes with its route and tube.
- 2026-12-07 — **Search keeps "at least 3":** after a search, a home span that holds only 1–2 venues widens just enough
  to include the nearest 3 by walking distance (`searchView`), consistent with the first-load zoom rule. (Spec: Build
  decisions.)
- 2026-12-07 — **Cards:** placement scores every 4 px grid position within 150 px of the dot with a summed-area table:
  cover soft cells 12 each, hard (chrome, other cards, edge) 480, leader 0.45 per px, leader crossing drawn cells 18 each,
  +3 below the dot. Several orders (given, reverse, edge-first, 5 fixed shuffles) and two re-placement passes pick the
  cheapest set. Tube pipes, shafts, openings and discs are card obstacles; signs avoid shafts and pipes too.
- 2026-12-07 — **Tubes sharing a station** share their nudge and draw one opening (two rides from Astor Pl rise through
  one shaft).
- 2026-12-07 — **Line circles:** a flat opening on the street (`line-openings`, map-pitched: dark hole, rim in the line
  colour, 34 px) with an upright, readable 23 px glossy line disc standing in it (`line-circles`, viewport-aligned,
  anchored at its foot). Replaces the single flat, squashed disc.
- 2026-12-07 — **Desktop (M8):** `src/state/layout.ts` sets `<html data-layout>`: `phone` below 900 × 560 px, else
  `desktop` (provisional) or the test-only `?layout=a|b` alternatives (ignored on phones); CSS in
  `components/desktop.css`. Provisional = simplest faithful translation: map fills the window, the bottom bar kept with
  its emblems grouped in the centre, phone-width (400 px) sheets anchored bottom left as floating cards, search and
  profile the existing centred 960 px column with the full table. **A (split view):** slim left nav rail (map, search,
  profile), a persistent 440 px left column holding search / profile / the dot sheet, the map beside it (always visible;
  clicking it returns to the map tab), event sheets stack beside the column. **B (map-centred):** top bar with brand,
  the map's search bar and labelled tabs; search / profile as a 560 px right-hand panel over the map; the dot sheet a
  floating right panel; event sheets stack left of the panel. Result rows switch between phone and wide columns by the
  list's own width (container query `rows`, 728 px) instead of the window, so columns and panels get the phone rows.
  The account menu's second panel is capped at 440 px on wide screens (phones unchanged).
- 2026-12-07 — **Checks (M9, independent tester):** Playwright suite in `app/e2e/` (run: `npm run e2e`; CI:
  `.github/workflows/app-checks.yml`, screenshots on the orphan branch `app-checks`); details and latest results in
  `docs/app/checks.md`. Test hook `window.__tunedin` only with `?debug=1` (engine `debugSnapshot()`: projected dots,
  routes, stubs, tubes, card/sign rects; page `view()`: zoom-rule inputs and choice); replaces the always-on
  `window.__tunedInMap`. Cards carry `data-id`.
- 2026-12-07 — **Fixes from the checks:** "today"/"future" now drop an event at its start minute (it has started, as
  `hasStarted` already said — the map showed 8 pm shows at 8 pm while their "attended?" box was enabled). Map text
  ≥ 11 px (card acts/meta, train line, signs, attribution, sold-out tag, table heads were 9.5–10.5 px; card max width
  212 px). Card layout: routes, composition dots and the you-dot are hard obstacles (were soft), tubes/shafts/openings
  a new *firm* tier (cost 10/cell), leaders may reach 240 px (was 150) — hard overlaps on the test nights fell from 5/15
  to ≤ 1/15 compositions. Closing a dot sheet reframes to the composition (cards of off-screen venues piled up at the
  screen edge before). Map cards drop their `aria-label` (axe label-content-name-mismatch).
- 2026-12-10 — **Map card, several shows at one venue (Waverly's choice, Option A of the card drafts,
  https://claude.ai/artifact/RwdtTYre5fpQgh9PyN7JEB):** one card per venue per night listing each show still to start
  (time + up to two performers), later sets of one act as faint "2nd set" lines, at most three lines then "+ N more
  tonight", walk/train once at the bottom. Not chosen: a paged card with left/right arrows (Option B). Spec "Map
  cards", rule A10, data contract `show.cardLines` (planned). Not built yet.
- 2026-12-11 — **Waverly's design edits:** search page shows no result count (screen readers still hear it when
  filtering); the date chip reads "date"; results stay sorted earliest first (they already were). "Tuned In" (working name) logo top
  left of every page (`components/Logo.tsx`; layout B keeps it in the top bar). Bottom-bar emblems grouped in the
  centre with wider gaps (`column-gap: clamp(56px, 26vw − 30px, 160px)`). **Add to calendar** after starring
  (`components/AddToCalendar.tsx`, `logic/calendar.ts`): iPhone = the build's static `data/ics/<id>.ics` (served as
  text/calendar, which Safari opens in the Calendar add sheet; a data: URL for saved shows that left the data); Android
  = Google Calendar template link (the Calendar app takes it when installed); computer = a choice of Google, .ics,
  Outlook.com. Times are written in UTC from the New York start; end = start + 2 h; untimed = all-day. The build
  writes one .ics per event (Vite plugin `icsFiles` in `vite.config.ts`). For the native wrap, a calendar plugin
  (EventKit / CalendarContract) would add events without leaving the app.
- 2026-12-11 — **Waverly's map edits:** (1) Transit always on a tapped venue: `planTrain` now finds trips with up to
  two changes of line (Dijkstra over route × stop × changes; 4 min per change, inside one station complex — subway.json
  merges complexes into one station) and, with `always`, returns slower trips marked `slower`; the composition still
  shows only trips not slower than walking. Check before the change (6 origins × 148 venues): every venue within the
  30-min cap had a one-line trip, but 30–60 % were hidden as slower; beyond the cap 4–35 venues per origin had no
  one-line trip. After: every venue reachable on foot gets a trip (about half of the far ones need a change). No buses
  needed. Exception: St. George Theatre (Staten Island) — the walking network has no ferry, so no route at all.
  (2) Tubes 12 px (was 16). (3) Tubes drawn above water, parks, streets and the static (inserted before `stubs`, was
  before `water`): the line colour was being covered by the 82 % water fill, parks and the static, so it turned grey
  in places; the dark "veil" plane is gone with it. (4) Street labels: setlist style by default (see spec), offset
  beside the street; `?labels=ticket|liner` alternatives. (5) Search filters: no placeholders in venue/performer;
  date/time inputs drop the platform look (`appearance: none`), raised plum background, coral focus; time note reads
  "Shows without a listed time are excluded from results when a time filter is set." (6) e2e pan test starts its drag
  on empty map (it started on a card and failed before these edits too).
- 2026-12-11 (later) — **Waverly:** the subway is shown only when it is not slower than walking, for tapped venues too
  (reverses "always"; changes of line stay, so far venues still get a trip). Search: venue and performer filters have
  no suggestion list (datalists removed, `suggestions()` dropped). The time-filter note moved out of the editor to a
  line under the filters, shown while a time is set, so the time editor is the same size as the date editor
  (142 px at 390 px wide). Street labels: setlist stays the default; `?labels=ticket` noted as the best alternative.
- 2026-12-18 — **Night control on the map (Waverly wants to explore January and February on the map):** `NightPicker.tsx`
  under the search bar, `session.map.date` (null = tonight), `logic/mapdata.ts` `chosenNight` / `nightMoment` / `stepNight`.
  A future night is drawn as seen from 05:59 that morning, so every show of the night is ahead. "Show on map" from search
  turns the map to the show's night. Checked at 390 × 844 and 1280 × 800 on tonight, Dec 19, Jan 9 and Feb 13.
- 2026-12-20 — **Waverly: the dot sheet takes half the phone and the route framing shrinks the route; the tube is too
  deep and too focal.** (1) `?details=card` (`state/details.ts`, `components/DetailCard.tsx`): the docked detail card
  replaces the sheet on phone and the provisional desktop layout (`?layout=a|b` keep their panels). It uses the same
  history layer as the dot sheet, so back, tap-on-empty and night/search/reset close it. The tapped item is drawn with
  `noCard` (no flat card on the map, a `dest-ring` marker instead); `insets(true)` measures the card, so the route is
  framed between the search bar and the card's top (tubes too: `frame(… { deepBottom })`), and it reframes when the
  card changes height. Default stays the sheet until Waverly picks. (2) Tubes: `TUBE_DEPTH_PX` 150 → 48 (engine.ts and
  tubes.ts), `TUBE_DIAMETER_PX` 12 → 9; halo 2.3 → 1.9 × radius at 0.30 (was 0.42), floor ribbons 0.5/0.35 → 0.3/0.25,
  grid 0.22 → 0.12. Bends and shafts unchanged in form. e2e `card.spec.ts` checks the card mode and takes screenshots.
- 2026-12-21 — **Waverly: the zoom rule fits the nearest 3 venues, not 5** (less on screen, more room for the cards and
  routes). `ZOOM_RULE.want` 5 → 3 (`atLeast` stays 3), so the view always holds exactly 3 when there are 3, widening
  past the 2.4 km cap if it must (a long walk usually has a shorter train). Same on phone and desktop for now; every
  other venue with shows today stays on the map as a dot. Search keeps the home span unless it holds > 3 (→ nearest 3).
  Map and app design changes in this channel go straight to main (Waverly, 2026-12-21); collector/data work stays apart.
- 2026-12-23 — **Waverly: highlighted routes stay on pan/zoom; no bottom sheet on the map; tapping never zooms out.**
  (1) `onUserMove` no longer hides the composition; after a user zoom the engine lays cards, labels and tubes out again
  without a fade (`RELAYOUT_ZOOM`), cards of off-screen venues keep their offset. Applies to the first-load routes and to
  a tapped route. A tap on empty map waits 350 ms so a double-tap zoom does not close the card. Closing a card after
  moving the map brings the first routes back without moving the camera. (2) The dot sheet and the docked
  `?details=card` card are gone on phone and the provisional desktop layout: `DetailCard` is drawn by MapPage into one
  element (`CompItem.card`) that the engine places like any map card. (3) `MapEngine.focus` centres the route with the
  zoom at the tap as its lower limit (cap 16.2), keeping room for the card beyond the venue. e2e `card.spec.ts`.
- 2026-12-23 (later) — **Waverly: the pipes don't change size with zoom; the size they first have when a venue is tapped
  is the right one.** The composition's first layout fixes the scale (`MapEngine.tubeScale`); the tube shaders scale
  thickness and depth to the current zoom every frame (`uK`), so 9 px / 48 px hold during and after a zoom. Geometry is
  rebuilt only past a 1.3× zoom change (bend shape). Side nudges are kept when the same composition is laid out again,
  so a zoom doesn't shift a tube. When the origin is off screen the scale is taken at the screen centre. e2e in
  `card.spec.ts` samples the drawn diameter on every frame.
- 2026-12-23 (later) — **Waverly: show the entire route on a tap or search; always label the venue's street with its
  number.** (1) `MapEngine.focus` no longer has the tap's zoom as its lower limit: it fits the whole route and tube with
  room for the card (cap 16.2); framing uses every route vertex. (2) `routing/venueStreet.ts` finds the address's street on
  the walk graph (spelling normalised, Sixth/Lenox aliases, within 200 m; 196 of 202 venues, the rest get a level label);
  `placeVenueSign` always places it, avoiding routes, tubes, dots and other labels, and never nearer another venue. The
  plain label of the same street is dropped. (3) **Map design changes are published without asking each time.**
- 2026-12-23 (evening) — **Waverly: the blue pipe looks best; make the others look as good.** Same geometry for every line,
  so the difference was colour: measured on one pipe, blue read as 8 px across and red / orange / yellow / purple as
  12–12.5 (bright silhouettes and glow bleed into the dark map; a bright body also hides the highlight). `tone()` in
  `tubes.ts` compares each colour's brightness with the A/C/E blue: brighter ones get a darker, richer edge
  (`EDGE`), less halo and floor glow (`GLOW`), and all but keep their middle (`CORE`). Blue is unchanged. Now 8–9.5 px
  for those; greens, brown and greys 6–7.5. Badges and station openings keep their colours.
- 2026-12-23 (evening) — **Waverly: a searched venue acts like a tapped dot; an address with a venue is that venue; other
  addresses show the 3 nearest; a venue without an event that night still gets its route and says so.** Replaces "the
  origin moves to the searched venue / here". Address text in `logic/address.ts` (shared with the venue street label).
  `compose` and `selectVenue` have separate tokens, so the first routes are worked out behind a tapped venue and return on
  close. `searchVenue` = the venue a search opened, kept through night changes. A venue label that ends up under its own
  card moves out from under it, and labels avoid the "you" dot. e2e `search.spec.ts`.
- 2026-12-23 (night) — **Waverly: searches are independent (route from the user); two venues in one building: show both; a
  small "next show" line and "directions" link on the card; closed / silent venues say "no upcoming events listed".**
  Only two pairs share a pin (Sony Hall / Paramount Times Square, DiMenna / Baryshnikov). `quiet` list: 276 venues; the
  other ~4,800 core venues rest on one weak music signal (mostly their own site) and would turn ordinary address searches
  into venue cards, so they stay out (rule A11).
- 2026-12-29 — **Waverly: an orb view beside the map** (spec "Orb view"). All of the night's venues with far ones pulled in;
  one orb per venue; the card closes on a tap elsewhere or any movement; slow idle drift and "show route on map". Behind
  `?orbs=1` (`ORBS` in `MapPage.tsx`) until Waverly has tried it. Orbs are shaded billboards in one instanced draw, sorted
  back to front; spots are worked out from the whole night, so they stay put as shows start. The view is a `panel` layer
  (`orbs`), loaded on demand (8 KB gz + the shared three.js).
- 2026-12-29 (later) — **Waverly: orb view whiter, hazier, more spread out, camera closer.** Events soft white, main orb misty
  purple (its ring dropped), touched orbs dusty rose (mauve was too near the purple). Nearest 8 reach 17 units (were 10),
  camera at 15 (was ~26 on a phone). Spacing tuned on 8 nights × 4 starting points by counting orbs in view.
- 2026-12-29 (later still) — **Waverly: slightly less hazy, main orb a little more defined.** Mist, blur and distance haze down
  about a fifth; the main orb has a crisper edge and a little more shading, still matte.
- 2026-12-29 (map edits) — **Waverly: the date control stays in the middle; "back to tonight" at its right.** Three-column
  grid with equal sides, so a second quick tap on the arrow hits the arrow. On phones the button's words take two lines.
- 2026-12-29 (map edits) — **Waverly: train line labels smaller, shrinking faster with zoom, never overlapping.** 15 px when
  the route is first drawn (was a fixed 23), halved every two zoom levels, 8 px at least; also small when a route is
  first drawn closer than zoom 15. Station openings follow (22 → 13 px, were 34). The labels left the MapLibre symbol
  layer for the overlay so `badges.ts` can keep them apart on every frame, also from the shown venues' dots and the user's
  dot. Two of the same line that would touch become one. The pipes keep their size.
- 2026-12-29 (map edits) — **Waverly: on a computer a double click is only a zoom.** The second click is ignored, and the
  first acts after 500 ms unless it is right on a dot (12 px): the old 350 ms was shorter than a computer's double-click
  time, and a double click within 22 px of any dot opened that venue. e2e `controls.spec.ts`.
- 2026-12-29 (map edits, trial) — **Waverly: turn the view so Manhattan runs straight up and down.** She guessed about 15°; the
  avenues run 29° east of north and still lean at 15, so the default is 29 (`DEFAULT_BEARING` in `app/src/map/bearing.ts`).
  `?bearing=15` or `?bearing=0` compares other turns. **To go back to north up:** set `DEFAULT_BEARING` to 0, or revert this
  one commit; branch `before-map-rotation` is the map just before it. Tube light, framing, card room and the glow at the
  user's dot follow the bearing.
- 2026-12-29 (map edits) — From far away a venue's street label no longer lies across its dot: it may stand further along the
  street's line. On phones a quick second tap at one spot is only the zoom gesture.
- 2026-12-29 (second round) — **Waverly: 15° is the best turn; keep north up and 29° as backups.** `DEFAULT_BEARING` = 15 in
  `app/src/map/bearing.ts`; the other two are that one number, or `?bearing=0` / `?bearing=29` to look at them.
- 2026-12-29 (second round) — **Waverly: the working name is "waves".** Shown in the header, page title, home-screen name,
  About text and calendar files. Left as they were, because changing them would lose people's saved shows or duplicate
  calendar entries: storage keys (`tunedin.*`), calendar ids (`@tuned-in`); also the test hook and the web address.
- 2026-12-29 (second round) — **Waverly: name and search bar in one row, equally tall; smaller menu bar.** The name is an outline
  cut to the letters' height, so 44 px means the letters themselves. Icons keep their size in the 42 px menu bar.
- 2026-12-29 (second round) — **Waverly: addresses move from the map to the cards**, after the time and before walk and train.
  Replaces the venue street label of 2026-12-23 (`venueStreet.ts` removed; last in commit `48f033e`). The tapped
  card already had the address above walk and train, and keeps it there, since its times belong to single shows.
- 2026-12-29 (second round) — **Waverly: the line between the venue and its first show is bolder and coral** (2 px); lines
  between shows unchanged.
- 2026-12-29 (third round) — **Waverly: "waves" about half the size** (20 px letters, were 44), near the old "Tuned In". The search
  bar keeps its size and place.
- 2026-12-29 (fourth round) — **Waverly: search bar wider, reaching left to 16 px from "waves"**, the same distance as from the
  name to the left edge of the screen.
