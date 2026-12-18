# app-checks

Latest Playwright run of `app/e2e` (one force-pushed commit, no history).
Source commit: 713d0fb4420d6757e3485d58ae948a76569f64ad · run: https://github.com/WaverlyLangston/Music-Map/actions/runs/50407598785

# App checks — 2026-12-18 23:24 UTC

63 passed · 14 failed · 3 known gaps · 22 skipped

| file | test | viewport | result | details |
|---|---|---|---|---|
| load.spec.ts | load budget (4G + 4x CPU) | phone-390 | **FAIL** | Error: first map paint under 3 s on 4G + 4x CPU |
| load.spec.ts | load budget (unthrottled) | phone-390 | pass |  |
| a11y.spec.ts | axe: map, dot sheet, search, filters, event sheet, profile, subpage, menu, panel, popup | phone-390 | pass |  |
| a11y.spec.ts | axe: "Did you go?" popup | phone-390 | pass |  |
| a11y.spec.ts | axe: map, dot sheet, search, filters, event sheet, profile, subpage, menu, panel, popup | phone-360 | pass |  |
| a11y.spec.ts | axe: "Did you go?" popup | phone-360 | pass |  |
| a11y.spec.ts | axe: map, dot sheet, search, filters, event sheet, profile, subpage, menu, panel, popup | desktop-1440 | pass |  |
| a11y.spec.ts | axe: "Did you go?" popup | desktop-1440 | pass |  |
| compose.spec.ts | first load 2026-12-04T20:00 astor | phone-390 | pass | soft-overlap: card "Webster Hall" covers another venue's dot (v_59d4c680045c); card "Webster Hall" covers another venue's dot (v_71616b486c4f) |
| compose.spec.ts | first load 2026-12-04T20:00 denied | phone-390 | pass |  |
| compose.spec.ts | first load 2026-12-04T20:00 boston | phone-390 | pass |  |
| compose.spec.ts | first load 2026-12-12T19:00 astor | phone-390 | pass |  |
| compose.spec.ts | first load 2026-12-12T19:00 denied | phone-390 | pass |  |
| compose.spec.ts | first load 2026-12-12T19:00 boston | phone-390 | pass |  |
| compose.spec.ts | first load 2026-12-13T00:30 astor | phone-390 | pass | soft-overlap: card "Five Spot Jazz" covers another venue's dot (v_71616b486c4f); card "Zinc Bar" covers another venue's dot (v_59d4c680045c); card "Zinc Bar" covers another venue's dot (v_94fdb939a14a) |
| compose.spec.ts | first load 2026-12-13T00:30 denied | phone-390 | pass |  |
| compose.spec.ts | first load 2026-12-13T00:30 boston | phone-390 | pass |  |
| compose.spec.ts | first load 2026-12-24T21:00 astor | phone-390 | pass |  |
| compose.spec.ts | first load 2026-12-24T21:00 denied | phone-390 | pass | soft-overlap: card "Blue Note" covers the A tube; card "Blue Note" covers a A shaft |
| compose.spec.ts | first load 2026-12-24T21:00 boston | phone-390 | pass |  |
| compose.spec.ts | first load 2026-12-31T23:30 astor | phone-390 | **FAIL** | Error: train line |
| compose.spec.ts | first load 2026-12-31T23:30 denied | phone-390 | **FAIL** | Error: train line |
| compose.spec.ts | first load 2026-12-31T23:30 boston | phone-390 | **FAIL** | Error: train line |
| compose.spec.ts | fallback point is random per session and kept across reloads | phone-390 | pass |  |
| compose.spec.ts | first load 2026-12-04T20:00 astor | phone-360 | pass | soft-overlap: card "Terra Blues" covers another venue's dot (v_71616b486c4f) |
| compose.spec.ts | first load 2026-12-12T19:00 astor | phone-360 | pass | soft-overlap: card "Webster Hall" covers a 6 shaft; card "Knickerbocker Bar & Grill" covers another venue's dot (v_59d4c680045c); card "Knickerbocker Bar & Grill" covers the 6 tube; card "Blue Note" covers another venue's dot (v_e19d59485aaa) |
| compose.spec.ts | first load 2026-12-12T19:00 denied | phone-360 | pass |  |
| compose.spec.ts | first load 2026-12-12T19:00 boston | phone-360 | pass |  |
| compose.spec.ts | first load 2026-12-13T00:30 astor | phone-360 | pass | soft-overlap: card "Terra Blues" covers another venue's dot (v_59d4c680045c); card "Terra Blues" covers another venue's dot (v_71616b486c4f); card "Terra Blues" covers another venue's dot (v_94fdb939a14a) |
| compose.spec.ts | first load 2026-12-24T21:00 astor | phone-360 | pass | soft-overlap: card "Blue Note" covers the 6 tube |
| compose.spec.ts | first load 2026-12-31T23:30 astor | phone-360 | **FAIL** | Error: train line |
| compose.spec.ts | first load 2026-12-04T20:00 astor | desktop-1440 | pass |  |
| compose.spec.ts | first load 2026-12-12T19:00 astor | desktop-1440 | pass |  |
| compose.spec.ts | first load 2026-12-12T19:00 denied | desktop-1440 | pass |  |
| compose.spec.ts | first load 2026-12-12T19:00 boston | desktop-1440 | pass |  |
| compose.spec.ts | first load 2026-12-13T00:30 astor | desktop-1440 | pass |  |
| compose.spec.ts | first load 2026-12-24T21:00 astor | desktop-1440 | pass |  |
| compose.spec.ts | first load 2026-12-31T23:30 astor | desktop-1440 | **FAIL** | Error: train line |
| interact.spec.ts | pan fades the composition; dots glow; reset brings the first-load view back | phone-390 | pass |  |
| interact.spec.ts | tap a dot: route, card and dot sheet; tap empty map closes them | phone-390 | pass |  |
| interact.spec.ts | choosing a night: its shows on the map and in the sheet; back to tonight | phone-390 | pass |  |
| interact.spec.ts | search an address: pin, origin moves, 3–5 venues, you-dot stays | phone-390 | pass |  |
| interact.spec.ts | search a venue: its card reads "here" | phone-390 | pass |  |
| interact.spec.ts | show on map from the search page | phone-390 | pass |  |
| interact.spec.ts | origin and you-dot at the user location | phone-390 | pass |  |
| interact.spec.ts | pan fades the composition; dots glow; reset brings the first-load view back | phone-360 | **FAIL** | Error: composition hidden after a pan |
| interact.spec.ts | tap a dot: route, card and dot sheet; tap empty map closes them | phone-360 | pass |  |
| interact.spec.ts | choosing a night: its shows on the map and in the sheet; back to tonight | phone-360 | pass |  |
| interact.spec.ts | search an address: pin, origin moves, 3–5 venues, you-dot stays | phone-360 | pass |  |
| interact.spec.ts | search a venue: its card reads "here" | phone-360 | pass |  |
| interact.spec.ts | show on map from the search page | phone-360 | pass |  |
| interact.spec.ts | origin and you-dot at the user location | phone-360 | pass |  |
| interact.spec.ts | pan fades the composition; dots glow; reset brings the first-load view back | desktop-1440 | pass |  |
| interact.spec.ts | tap a dot: route, card and dot sheet; tap empty map closes them | desktop-1440 | **FAIL** | Error: card above the sheet |
| interact.spec.ts | choosing a night: its shows on the map and in the sheet; back to tonight | desktop-1440 | pass |  |
| interact.spec.ts | search an address: pin, origin moves, 3–5 venues, you-dot stays | desktop-1440 | pass |  |
| interact.spec.ts | search a venue: its card reads "here" | desktop-1440 | pass |  |
| interact.spec.ts | show on map from the search page | desktop-1440 | pass |  |
| interact.spec.ts | origin and you-dot at the user location | desktop-1440 | pass |  |
| state.spec.ts | page state survives tab switches and reload, resets in a new session | phone-390 | pass |  |
| state.spec.ts | star → Saved filter → profile Upcoming | phone-390 | **FAIL** | Error: expect(received).toEqual(expected) // deep equality "e_c4ad91f4ba5bf297", |
| state.spec.ts | "attended?" is disabled before the start and enabled after (untimed: from its date) | phone-390 | pass |  |
| state.spec.ts | known gap: a started timed show can be marked attended the same night | phone-390 | known gap | Error: expect(locator).toBeVisible() failed |
| state.spec.ts | "Did you go?" once on the next day; Yes recorded; "Ask me later" re-asks on a later day | phone-390 | **FAIL** | TypeError: Cannot read properties of undefined (reading 'attended') |
| state.spec.ts | page state survives tab switches and reload, resets in a new session | phone-360 | pass |  |
| state.spec.ts | star → Saved filter → profile Upcoming | phone-360 | **FAIL** | Error: expect(received).toEqual(expected) // deep equality "e_c4ad91f4ba5bf297", |
| state.spec.ts | "attended?" is disabled before the start and enabled after (untimed: from its date) | phone-360 | pass |  |
| state.spec.ts | known gap: a started timed show can be marked attended the same night | phone-360 | known gap | Error: expect(locator).toBeVisible() failed |
| state.spec.ts | "Did you go?" once on the next day; Yes recorded; "Ask me later" re-asks on a later day | phone-360 | **FAIL** | TypeError: Cannot read properties of undefined (reading 'attended') |
| state.spec.ts | page state survives tab switches and reload, resets in a new session | desktop-1440 | pass |  |
| state.spec.ts | star → Saved filter → profile Upcoming | desktop-1440 | **FAIL** | Error: expect(received).toEqual(expected) // deep equality "e_c4ad91f4ba5bf297", |
| state.spec.ts | "attended?" is disabled before the start and enabled after (untimed: from its date) | desktop-1440 | pass |  |
| state.spec.ts | known gap: a started timed show can be marked attended the same night | desktop-1440 | known gap | Error: expect(locator).toBeVisible() failed |
| state.spec.ts | "Did you go?" once on the next day; Yes recorded; "Ask me later" re-asks on a later day | desktop-1440 | **FAIL** | TypeError: Cannot read properties of undefined (reading 'attended') |
| state.spec.ts | closes the dot sheet on the map | phone-390 | pass |  |
| state.spec.ts | closes the search event sheet, the profile subpage and the account panels | phone-390 | pass |  |
| state.spec.ts | closes the dot sheet on the map | phone-360 | pass |  |
| state.spec.ts | closes the search event sheet, the profile subpage and the account panels | phone-360 | pass |  |
| state.spec.ts | closes the dot sheet on the map | desktop-1440 | pass |  |
| state.spec.ts | closes the search event sheet, the profile subpage and the account panels | desktop-1440 | pass |  |

**Load (4G + 4x CPU)**: first map paint 3775 ms · full composition 11484 ms · MapLibre first render 2556 ms · KB at first paint {"other":18,"js":340,"fonts":51,"app-data":384,"tiles":186}

**Load (unthrottled)**: first map paint 899 ms · full composition 4952 ms · MapLibre first render 518 ms · KB at first paint {"other":18,"js":340,"fonts":51,"app-data":384,"tiles":186}
