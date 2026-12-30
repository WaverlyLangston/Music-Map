# app-checks

Latest Playwright run of `app/e2e` (one force-pushed commit, no history).
Target: live · source commit: 3239076ff0d580a25f76a8c0c5407eec4efb49c6 · run: https://github.com/WaverlyLangston/Music-Map/actions/runs/52836518825

# App checks — 2026-12-30 21:14 UTC

132 passed · 4 failed · 3 known gaps · 29 skipped

| file | test | viewport | result | details |
|---|---|---|---|---|
| load.spec.ts | load budget (4G + 4x CPU) | phone-390 | pass |  |
| load.spec.ts | load budget (unthrottled) | phone-390 | pass |  |
| searchload.spec.ts | search finds a far-off show soon after load | phone-390 | pass |  |
| a11y.spec.ts | axe: map, dot sheet, search, filters, event sheet, profile, subpage, menu, panel, popup | phone-390 | pass |  |
| a11y.spec.ts | axe: "Did you go?" popup | phone-390 | pass |  |
| a11y.spec.ts | axe: map, dot sheet, search, filters, event sheet, profile, subpage, menu, panel, popup | phone-360 | pass |  |
| a11y.spec.ts | axe: "Did you go?" popup | phone-360 | pass |  |
| a11y.spec.ts | axe: map, dot sheet, search, filters, event sheet, profile, subpage, menu, panel, popup | desktop-1440 | pass |  |
| a11y.spec.ts | axe: "Did you go?" popup | desktop-1440 | pass |  |
| card.spec.ts | tap a dot: details on the map card, no sheet, entire route in view | phone-390 | pass | tap: Five Spot Jazz: zoom 15.04 → 15.98, card 252×148.875 in 390×802<br>tap: Webster Hall: zoom 15.04 → 16.20, card 252×178.875 in 390×802<br>tap: Knickerbocker Bar & Grill: zoom 15.04 → 15.77, card 252×148.875 in 390×802 |
| card.spec.ts | the highlighted route stays while the map is panned and zoomed | phone-390 | pass |  |
| card.spec.ts | subway tubes keep their size on screen while zooming | phone-390 | **FAIL (timeout)** | Test timeout of 90000ms exceeded. |
| card.spec.ts | far venues and searches show entire routes | phone-390 | pass |  |
| card.spec.ts | tap a dot: details on the map card, no sheet, entire route in view | phone-360 | pass | tap: Five Spot Jazz: zoom 14.90 → 15.83, card 252×148.875 in 360×738<br>tap: Webster Hall: zoom 14.90 → 16.20, card 252×178.875 in 360×738<br>tap: Knickerbocker Bar & Grill: zoom 14.90 → 15.62, card 252×148.875 in 360×738 |
| card.spec.ts | the highlighted route stays while the map is panned and zoomed | phone-360 | pass |  |
| card.spec.ts | subway tubes keep their size on screen while zooming | phone-360 | pass |  |
| card.spec.ts | far venues and searches show entire routes | phone-360 | pass |  |
| card.spec.ts | tap a dot: details on the map card, no sheet, entire route in view | desktop-1440 | pass | tap: Five Spot Jazz: zoom 16.59 → 16.20, card 290×148.875 in 1440×858<br>tap: Webster Hall: zoom 16.59 → 16.20, card 290×178.875 in 1440×858<br>tap: Knickerbocker Bar & Grill: zoom 16.59 → 16.20, card 290×148.875 in 1440×858 |
| card.spec.ts | the highlighted route stays while the map is panned and zoomed | desktop-1440 | pass |  |
| card.spec.ts | subway tubes keep their size on screen while zooming | desktop-1440 | **FAIL (timeout)** | Test timeout of 90000ms exceeded. |
| card.spec.ts | far venues and searches show entire routes | desktop-1440 | pass |  |
| compose.spec.ts | first load 2026-12-04T20:00 astor | phone-390 | pass |  |
| compose.spec.ts | first load 2026-12-04T20:00 denied | phone-390 | pass |  |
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
| compose.spec.ts | first load 2026-12-31T23:30 astor | phone-390 | pass |  |
| compose.spec.ts | first load 2026-12-31T23:30 denied | phone-390 | **FAIL** | Error: fallback origin near a cluster of venues with shows today |
| compose.spec.ts | first load 2026-12-31T23:30 boston | phone-390 | **FAIL** | Error: fallback origin near a cluster of venues with shows today |
| compose.spec.ts | fallback point is random per session and kept across reloads | phone-390 | pass |  |
| compose.spec.ts | first load 2026-12-04T20:00 astor | phone-360 | pass |  |
| compose.spec.ts | first load 2026-12-12T19:00 astor | phone-360 | pass |  |
| compose.spec.ts | first load 2026-12-12T19:00 denied | phone-360 | pass |  |
| compose.spec.ts | first load 2026-12-12T19:00 boston | phone-360 | pass |  |
| compose.spec.ts | first load 2026-12-13T00:30 astor | phone-360 | pass |  |
| compose.spec.ts | first load 2026-12-24T21:00 astor | phone-360 | pass |  |
| compose.spec.ts | first load 2026-12-31T23:30 astor | phone-360 | pass |  |
| compose.spec.ts | first load 2026-12-04T20:00 astor | desktop-1440 | pass |  |
| compose.spec.ts | first load 2026-12-12T19:00 astor | desktop-1440 | pass |  |
| compose.spec.ts | first load 2026-12-12T19:00 denied | desktop-1440 | pass |  |
| compose.spec.ts | first load 2026-12-12T19:00 boston | desktop-1440 | pass |  |
| compose.spec.ts | first load 2026-12-13T00:30 astor | desktop-1440 | pass |  |
| compose.spec.ts | first load 2026-12-24T21:00 astor | desktop-1440 | pass |  |
| compose.spec.ts | first load 2026-12-31T23:30 astor | desktop-1440 | pass |  |
| controls.spec.ts | the date control stays in the middle; quick taps on the arrow keep going forward | phone-390 | pass |  |
| controls.spec.ts | train line labels: small, shrinking with zoom, never overlapping | phone-390 | pass |  |
| controls.spec.ts | header, card address, divider and menu bar (Waverly, 2026-12-29) | phone-390 | pass |  |
| controls.spec.ts | the date control stays in the middle; quick taps on the arrow keep going forward | phone-360 | pass |  |
| controls.spec.ts | train line labels: small, shrinking with zoom, never overlapping | phone-360 | pass |  |
| controls.spec.ts | header, card address, divider and menu bar (Waverly, 2026-12-29) | phone-360 | pass |  |
| controls.spec.ts | the date control stays in the middle; quick taps on the arrow keep going forward | desktop-1440 | pass |  |
| controls.spec.ts | train line labels: small, shrinking with zoom, never overlapping | desktop-1440 | pass |  |
| controls.spec.ts | double click zooms in and keeps the route; clicking another venue changes it | desktop-1440 | pass |  |
| controls.spec.ts | header, card address, divider and menu bar (Waverly, 2026-12-29) | desktop-1440 | pass |  |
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
| orbs.spec.ts | orbs: opens with one orb per venue, tap, third colour, reset, back | phone-390 | pass | slow: undefined |
| orbs.spec.ts | orbs: show route on map | phone-390 | pass |  |
| orbs.spec.ts | orbs: two fingers travel and pinch | phone-390 | pass |  |
| orbs.spec.ts | orbs: a searched address is the main orb | phone-390 | pass |  |
| orbs.spec.ts | orbs: no button without the test link | phone-390 | pass |  |
| orbs.spec.ts | orbs: opens with one orb per venue, tap, third colour, reset, back | phone-360 | pass | slow: undefined |
| orbs.spec.ts | orbs: show route on map | phone-360 | pass |  |
| orbs.spec.ts | orbs: two fingers travel and pinch | phone-360 | pass |  |
| orbs.spec.ts | orbs: a searched address is the main orb | phone-360 | pass |  |
| orbs.spec.ts | orbs: no button without the test link | phone-360 | pass |  |
| orbs.spec.ts | orbs: opens with one orb per venue, tap, third colour, reset, back | desktop-1440 | pass | slow: undefined |
| orbs.spec.ts | orbs: show route on map | desktop-1440 | pass |  |
| orbs.spec.ts | orbs: a searched address is the main orb | desktop-1440 | pass |  |
| orbs.spec.ts | orbs: no button without the test link | desktop-1440 | pass |  |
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
| searchload.spec.ts | search finds a far-off show soon after load | phone-390 | pass |  |
| state.spec.ts | page state survives tab switches and reload, resets in a new session | phone-390 | pass |  |
| state.spec.ts | star → Saved filter → profile Upcoming | phone-390 | pass |  |
| state.spec.ts | "attended?" is disabled before the start and enabled after (untimed: from its date) | phone-390 | pass |  |
| state.spec.ts | known gap: a started timed show can be marked attended the same night | phone-390 | known gap | Error: expect(locator).toBeVisible() failed |
| state.spec.ts | "Did you go?" once on the next day; Yes recorded; "Ask me later" re-asks on a later day | phone-390 | pass |  |
| state.spec.ts | page state survives tab switches and reload, resets in a new session | phone-360 | pass |  |
| state.spec.ts | star → Saved filter → profile Upcoming | phone-360 | pass |  |
| state.spec.ts | "attended?" is disabled before the start and enabled after (untimed: from its date) | phone-360 | pass |  |
| state.spec.ts | known gap: a started timed show can be marked attended the same night | phone-360 | known gap | Error: expect(locator).toBeVisible() failed |
| state.spec.ts | "Did you go?" once on the next day; Yes recorded; "Ask me later" re-asks on a later day | phone-360 | pass |  |
| state.spec.ts | page state survives tab switches and reload, resets in a new session | desktop-1440 | pass |  |
| state.spec.ts | star → Saved filter → profile Upcoming | desktop-1440 | pass |  |
| state.spec.ts | "attended?" is disabled before the start and enabled after (untimed: from its date) | desktop-1440 | pass |  |
| state.spec.ts | known gap: a started timed show can be marked attended the same night | desktop-1440 | known gap | Error: expect(locator).toBeVisible() failed |
| state.spec.ts | "Did you go?" once on the next day; Yes recorded; "Ask me later" re-asks on a later day | desktop-1440 | pass |  |
| state.spec.ts | closes the dot sheet on the map | phone-390 | pass |  |
| state.spec.ts | closes the search event sheet, the profile subpage and the account panels | phone-390 | pass |  |
| state.spec.ts | closes the dot sheet on the map | phone-360 | pass |  |
| state.spec.ts | closes the search event sheet, the profile subpage and the account panels | phone-360 | pass |  |
| state.spec.ts | closes the dot sheet on the map | desktop-1440 | pass |  |
| state.spec.ts | closes the search event sheet, the profile subpage and the account panels | desktop-1440 | pass |  |

**Load (4G + 4x CPU)**: first map paint 2149 ms · full composition 7715 ms · MapLibre first render 1568 ms · KB at first paint {"other":19,"js":349,"fonts":50,"app-data":78,"tiles":82}

**Load (unthrottled)**: first map paint 493 ms · full composition 2504 ms · MapLibre first render 191 ms · KB at first paint {"other":19,"js":349,"fonts":50,"app-data":128,"tiles":356}
