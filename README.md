# app-checks

Latest Playwright run of `app/e2e` (one force-pushed commit, no history).
Source commit: 85fb7afeb17c0a2b3d43f81be9d4c7314cbe5cfb · run: https://github.com/WaverlyLangston/Music-Map/actions/runs/51846569733

# App checks — 2026-12-25 21:13 UTC

98 passed · 12 failed · 3 known gaps · 22 skipped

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
| card.spec.ts | tap a dot: details on the map card, no sheet, entire route in view, venue street labelled | phone-390 | pass | tap: Five Spot Jazz: zoom 15.10 → 16.18, card 252×147.875 in 390×784<br>tap: Webster Hall: zoom 15.10 → 16.20, card 252×177.875 in 390×784<br>tap: Knickerbocker Bar & Grill: zoom 15.10 → 15.93, card 252×147.875 in 390×784 |
| card.spec.ts | the highlighted route stays while the map is panned and zoomed | phone-390 | pass |  |
| card.spec.ts | subway tubes keep their size on screen while zooming | phone-390 | pass |  |
| card.spec.ts | far venues and searches show entire routes with the venue streets labelled | phone-390 | pass |  |
| card.spec.ts | tap a dot: details on the map card, no sheet, entire route in view, venue street labelled | phone-360 | pass | tap: Five Spot Jazz: zoom 14.97 → 16.05, card 252×147.875 in 360×720<br>tap: Webster Hall: zoom 14.97 → 16.20, card 252×177.875 in 360×720<br>tap: Knickerbocker Bar & Grill: zoom 14.97 → 15.77, card 252×147.875 in 360×720 |
| card.spec.ts | the highlighted route stays while the map is panned and zoomed | phone-360 | pass |  |
| card.spec.ts | subway tubes keep their size on screen while zooming | phone-360 | pass |  |
| card.spec.ts | far venues and searches show entire routes with the venue streets labelled | phone-360 | pass |  |
| card.spec.ts | tap a dot: details on the map card, no sheet, entire route in view, venue street labelled | desktop-1440 | pass | tap: Five Spot Jazz: zoom 16.59 → 16.20, card 290×147.875 in 1440×840<br>tap: Webster Hall: zoom 16.59 → 16.20, card 290×177.875 in 1440×840<br>tap: Knickerbocker Bar & Grill: zoom 16.59 → 16.20, card 290×147.875 in 1440×840 |
| card.spec.ts | the highlighted route stays while the map is panned and zoomed | desktop-1440 | pass |  |
| card.spec.ts | subway tubes keep their size on screen while zooming | desktop-1440 | pass |  |
| card.spec.ts | far venues and searches show entire routes with the venue streets labelled | desktop-1440 | pass |  |
| compose.spec.ts | first load 2026-12-04T20:00 astor | phone-390 | pass | soft-overlap: card "Night Club 101" covers sign "125 E 11 St" |
| compose.spec.ts | first load 2026-12-04T20:00 denied | phone-390 | pass | soft-overlap: card "Close Up" covers sign "154 Orchard St" |
| compose.spec.ts | first load 2026-12-04T20:00 boston | phone-390 | pass |  |
| compose.spec.ts | first load 2026-12-12T19:00 astor | phone-390 | pass |  |
| compose.spec.ts | first load 2026-12-12T19:00 denied | phone-390 | pass |  |
| compose.spec.ts | first load 2026-12-12T19:00 boston | phone-390 | pass |  |
| compose.spec.ts | first load 2026-12-13T00:30 astor | phone-390 | pass |  |
| compose.spec.ts | first load 2026-12-13T00:30 denied | phone-390 | pass |  |
| compose.spec.ts | first load 2026-12-13T00:30 boston | phone-390 | pass |  |
| compose.spec.ts | first load 2026-12-24T21:00 astor | phone-390 | pass |  |
| compose.spec.ts | first load 2026-12-24T21:00 denied | phone-390 | pass |  |
| compose.spec.ts | first load 2026-12-24T21:00 boston | phone-390 | pass |  |
| compose.spec.ts | first load 2026-12-31T23:30 astor | phone-390 | **FAIL** | Error: train line |
| compose.spec.ts | first load 2026-12-31T23:30 denied | phone-390 | **FAIL** | Error: train line |
| compose.spec.ts | first load 2026-12-31T23:30 boston | phone-390 | **FAIL** | Error: train line<br>soft-overlap: card "Brooklyn Bowl" covers sign "61 Wythe Av" |
| compose.spec.ts | fallback point is random per session and kept across reloads | phone-390 | pass |  |
| compose.spec.ts | first load 2026-12-04T20:00 astor | phone-360 | pass |  |
| compose.spec.ts | first load 2026-12-12T19:00 astor | phone-360 | pass |  |
| compose.spec.ts | first load 2026-12-12T19:00 denied | phone-360 | pass |  |
| compose.spec.ts | first load 2026-12-12T19:00 boston | phone-360 | pass |  |
| compose.spec.ts | first load 2026-12-13T00:30 astor | phone-360 | pass |  |
| compose.spec.ts | first load 2026-12-24T21:00 astor | phone-360 | pass |  |
| compose.spec.ts | first load 2026-12-31T23:30 astor | phone-360 | **FAIL** | Error: train line |
| compose.spec.ts | first load 2026-12-04T20:00 astor | desktop-1440 | pass |  |
| compose.spec.ts | first load 2026-12-12T19:00 astor | desktop-1440 | pass |  |
| compose.spec.ts | first load 2026-12-12T19:00 denied | desktop-1440 | pass |  |
| compose.spec.ts | first load 2026-12-12T19:00 boston | desktop-1440 | pass |  |
| compose.spec.ts | first load 2026-12-13T00:30 astor | desktop-1440 | pass |  |
| compose.spec.ts | first load 2026-12-24T21:00 astor | desktop-1440 | pass |  |
| compose.spec.ts | first load 2026-12-31T23:30 astor | desktop-1440 | **FAIL** | Error: train line<br>soft-overlap: card "Terminal 5" covers sign "610 W 56 St" |
| interact.spec.ts | pan keeps the routes; dots glow; reset brings the first-load view back | phone-390 | pass |  |
| interact.spec.ts | tap a dot: route and detail card; tap empty map closes them | phone-390 | pass |  |
| interact.spec.ts | choosing a night: its shows on the map and in the sheet; back to tonight | phone-390 | pass |  |
| interact.spec.ts | search an address: pin, origin moves, 3 venues, you-dot stays | phone-390 | pass |  |
| interact.spec.ts | show on map from the search page | phone-390 | pass |  |
| interact.spec.ts | origin and you-dot at the user location | phone-390 | pass |  |
| interact.spec.ts | pan keeps the routes; dots glow; reset brings the first-load view back | phone-360 | pass |  |
| interact.spec.ts | tap a dot: route and detail card; tap empty map closes them | phone-360 | pass |  |
| interact.spec.ts | choosing a night: its shows on the map and in the sheet; back to tonight | phone-360 | pass |  |
| interact.spec.ts | search an address: pin, origin moves, 3 venues, you-dot stays | phone-360 | pass |  |
| interact.spec.ts | show on map from the search page | phone-360 | pass |  |
| interact.spec.ts | origin and you-dot at the user location | phone-360 | pass |  |
| interact.spec.ts | pan keeps the routes; dots glow; reset brings the first-load view back | desktop-1440 | pass |  |
| interact.spec.ts | tap a dot: route and detail card; tap empty map closes them | desktop-1440 | pass |  |
| interact.spec.ts | choosing a night: its shows on the map and in the sheet; back to tonight | desktop-1440 | pass |  |
| interact.spec.ts | search an address: pin, origin moves, 3 venues, you-dot stays | desktop-1440 | pass |  |
| interact.spec.ts | show on map from the search page | desktop-1440 | pass |  |
| interact.spec.ts | origin and you-dot at the user location | desktop-1440 | pass |  |
| search.spec.ts | a venue by name: its card and the route from the user; closing brings the first routes back | phone-390 | pass |  |
| search.spec.ts | an address where a venue is: that venue; typed address suggests it | phone-390 | pass |  |
| search.spec.ts | a venue without an event: route, and the card says so; the chosen night counts | phone-390 | pass |  |
| search.spec.ts | another address: the 3 nearest from there; then a venue is routed from the user again | phone-390 | pass |  |
| search.spec.ts | a neighbourhood that a venue is named after: the place, not the venue | phone-390 | pass |  |
| search.spec.ts | no event today: the next show turns the map to its night; directions link | phone-390 | pass |  |
| search.spec.ts | two venues at one address: both on the card, by address and by tap | phone-390 | pass |  |
| search.spec.ts | a known venue without listed events | phone-390 | pass |  |
| search.spec.ts | a venue by name: its card and the route from the user; closing brings the first routes back | phone-360 | pass |  |
| search.spec.ts | an address where a venue is: that venue; typed address suggests it | phone-360 | pass |  |
| search.spec.ts | a venue without an event: route, and the card says so; the chosen night counts | phone-360 | pass |  |
| search.spec.ts | another address: the 3 nearest from there; then a venue is routed from the user again | phone-360 | pass |  |
| search.spec.ts | a neighbourhood that a venue is named after: the place, not the venue | phone-360 | pass |  |
| search.spec.ts | no event today: the next show turns the map to its night; directions link | phone-360 | pass |  |
| search.spec.ts | two venues at one address: both on the card, by address and by tap | phone-360 | pass |  |
| search.spec.ts | a known venue without listed events | phone-360 | pass |  |
| search.spec.ts | a venue by name: its card and the route from the user; closing brings the first routes back | desktop-1440 | pass |  |
| search.spec.ts | an address where a venue is: that venue; typed address suggests it | desktop-1440 | pass |  |
| search.spec.ts | a venue without an event: route, and the card says so; the chosen night counts | desktop-1440 | pass |  |
| search.spec.ts | another address: the 3 nearest from there; then a venue is routed from the user again | desktop-1440 | pass |  |
| search.spec.ts | a neighbourhood that a venue is named after: the place, not the venue | desktop-1440 | pass |  |
| search.spec.ts | no event today: the next show turns the map to its night; directions link | desktop-1440 | pass |  |
| search.spec.ts | two venues at one address: both on the card, by address and by tap | desktop-1440 | pass |  |
| search.spec.ts | a known venue without listed events | desktop-1440 | pass |  |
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

**Load (4G + 4x CPU)**: first map paint 3263 ms · full composition 10158 ms · MapLibre first render 2373 ms · KB at first paint {"other":19,"js":344,"fonts":51,"app-data":523,"tiles":83}

**Load (unthrottled)**: first map paint 622 ms · full composition 3306 ms · MapLibre first render 389 ms · KB at first paint {"other":19,"js":344,"fonts":51,"app-data":523,"tiles":83}
