# Prompt: build the web app (clickable, phone-first)

Read `claude/music-map-playbook.md`, `claude/app-ui-spec.md` (the spec — follow it exactly) and
`claude/tuned-in-dusk-map-prompt.md` (the map look), then the repo README, `docs/linking/` and `docs/design/`.
Build the clickable web version of my NYC live-music app in `WaverlyLangston/Music-Map`. It is phone-first; the
native app will later wrap this same build, so don't fork anything for it.

## Permissions and limits
- You can push to the repo, add and run GitHub Actions workflows, and deploy to GitHub Pages (this replaces the old
  LES-pilot PWA still served there). You don't need to ask first.
- Don't create accounts or sign up for services. Supabase needs a project I create; until I add its URL and anon key
  (I'll put them in repo config / secrets), build and test in guest mode only and say what's waiting on me.
- Free tools only. The workspace shell can't reach most sites: fetch OSM, fonts and browsers through Actions.
- Public fields only — nothing from `Music-Map-private` goes into the app or Pages.

## Work plan (one milestone at a time; deploy and send me the Pages link after each)
1. **Plan:** check the spec against the data (core datasets, `event_points`, performer cards) and say in a short
   message what stack and file layout you'll use and anything in the spec the data can't support. Ask only if
   something is contradictory; otherwise continue.
2. **Data and map assets:** export script for app data (wired into `scripts/run_linking.sh`), NYC PMTiles basemap,
   pedestrian graph and station/line data — all built in Actions, re-runnable, documented.
3. **App shell:** bottom nav, per-session page state, history/back behaviour, theme, fonts, PWA manifest, Pages
   deploy workflow.
4. **Map page:** first load with geolocation and fallback origin, zoom rule, Dusk composition, fade on pan/zoom, dots,
   tap-to-route with card and dot sheet, reset button, search bar with suggestions.
5. **Search page:** filters, Saved toggle, results (wide table and three-column phone rows), event sheet.
6. **Profile page:** upcoming / recent shows / performers seen, full-list subpages, stars and "attended?", the
   "Did you go?" popup, account menu and second-panel frames.
7. **Accounts:** Supabase auth and synced saves with row-level security, guest-to-account merge (once keys exist).
8. **Desktop:** the provisional layout, plus screenshots of two alternatives for me to choose.
9. **Test and polish:** the full check list below; fix what fails.

## Agents
Keep the main chat lean: decisions and results only. Use background subagents for heavy pieces (data/tiles/graph,
map engine, pages, tests). Testing and review go to a separate agent that didn't build the piece it checks.

## Checks (Playwright in Actions; screenshots back to you for review)
- Viewports 390×844, 360×780 and 1440×900. Location: granted at Astor Place, denied, and outside NYC (Boston).
  Time fixed with the `?now=` override on several December evenings, including after midnight and a near-empty day.
- Zoom rule (5 events, 30-minute cap, at least 3), the today definition, search zoom, reset, fade and tap-to-route.
- Cards never cover routes, streets, tubes, dots or each other; text stays readable on the tilted plane.
- Page state survives tab switches and resets in a new session; star → Saved filter → profile Upcoming; attended
  checkbox; the popup appears once on the next day and records the answer.
- Unit tests (Vitest) for pure logic: today rule, zoom rule, routing, train rule, search filters, merge.
- No console errors; accessibility scan (axe); load budget: first map on a mid phone over 4G in under ~3 s.
- Before calling anything done, compare screenshots against the spec and the Dusk artboards (#23, #30).

## Deliverables
- Live Pages URL; app code in `app/`, build scripts in `scripts/`, generators re-runnable with no workspace paths.
- `docs/app/`: README (how to run, rebuild data, deploy), `spec.md` (copy of the Project spec, kept in sync),
  `decisions.md`, `open-decisions.md`, `lessons-learned.md`, `prompts/` (this prompt). A row in the repo README's
  "How to run" table.
- Project doc `claude/app-build-record.md` (outcome, links, versions, what waits on me), and a row in
  `claude/music-map-playbook.md`.
- Before the chat gets long, update `claude/app-ui-spec.md` with any new decisions so a fresh chat can continue.
- End with a short report: what works, the link, screenshots worth looking at, open questions.
