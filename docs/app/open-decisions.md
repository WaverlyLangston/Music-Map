# Open decisions and things waiting on Waverly

## What waits on Waverly
- **Accounts (milestone 7) — create the Supabase project.** Everything is built and tested in guest mode and against a
  mocked Supabase; it switches on by itself once the build has the two values. Steps (≈10 min, free plan):
  `supabase/README.md` — create the project, run `supabase/migrations/0001_user_events.sql` in the SQL editor, keep
  email magic links on, set Site URL / redirect URLs to `https://waverlylangston.github.io/Music-Map/` (+ `/**`,
  localhost for dev), then add repo Actions variables `VITE_SUPABASE_URL` and `VITE_SUPABASE_ANON_KEY` and re-run
  the `pages` workflow. Optional later: own SMTP (Supabase's built-in sender is rate-limited to a few emails an hour).
- **Desktop proportions** — choose between the provisional layout and the two alternatives (screenshots in the
  Project record `claude/app-build-record.md`).
- **App name** ("waves" is the working name since 2026-12-29, used in the logo), **account menu contents**, **attendance beyond self-report**.
- **Apple / Google developer accounts** before store builds (the native wrap).

## Feature ideas (not designed yet; Waverly, 2026-12-31)
A running list of features planned for the app. Nothing here is designed or built yet; more will be added.

### Accomplishments
Badge-style awards, like Pokémon gym badges or Steam game achievements: each has a silly title and a cute graphic
(graphics to be made later), earned by meeting a goal. Users get them by attending events and going to venues that
fall under categories we define, so they rely on tracking the events and shows each user has attended.

1. **Do it for the moms.** Attend some number of venues that have mom, mother, mama, nana or other maternal
   references in the name (Mama Tried, Don't Tell Mama, etc.). "All in the Family" also counts as an option
   (Waverly, 2026-12-31).
   - Open: how many venues; which words count as a maternal reference.
2. **City never sleeps.** Attend an event that starts within every four-hour window of a day.
   - Open: which six four-hour windows (e.g. starting at midnight or at another hour); how events with no start time
     are treated.
3. **Carmen?** Attend 25 venues and events with different regionally defined cultural focuses.
   - Open: who defines the regional cultural categories, and how venues or events are tagged with them; whether the
     25 counts venues, events or both.
4. **Boroughs Badge.** Attend an event in every borough.
5. **Long distance runaround.** Attend five venues furthest distance from where the app was first downloaded/opened.
   - Open: "furthest" measured how (straight line or travel time/distance); whether "five furthest" is a fixed list
     or recalculated as venues change; where the first-open location comes from, given location is used on the
     device only and never stored (spec.md, Accounts and privacy).
6. **Hoofer.** Go to the 5 venues furthest from any subway stop.
   - Open: "furthest" measured how (straight line or walking distance); whether the top 5 is fixed or recalculated
     as venues are added or close.

Other ideas, not yet defined: going to old venues; venues with Greek in the title; buying a certain number of
tickets; spending a certain amount on tickets; haunted venues; others.

What exists today (from spec.md):
- The Profile page already keeps attended events through the "Did you go?" prompt, so attendance is self-reported.
  "Attendance beyond self-report" is already an open decision (above) and automatic attendance detection is out of
  scope for now.
- Ticket counts and ticket spending would need ticket purchase data; payments are out of scope in spec.md.

### Secondary map view
Still to be incorporated. It may have a random venue selector built into it.

### Account and menu sections
Elements of the account and menu sections still need to be designed; see **account menu contents** under "What
waits on Waverly" above and the Account menu in spec.md (Profile page).

## Data issues seen from the app
- One event lists performers "the House of 1 · 000 Drums" — "1,000 Drums" was split at its comma upstream (performer
  string in `event_points`). Fix in the performer / event display stage, not in the app.
- 36% of mapped events have no start time; about 80% have no price. Both show as "time not listed" / "price not
  listed".
- The data covers December 2026 only. From 1 January the app shows "no shows loaded yet" until the pipelines run for
  January.

## From the test pass (2026-12-07; details in checks.md)
- **Same-night "attended" (medium):** a timed show that has started leaves Upcoming, search and the map, so it can't be ticked as attended until the next morning's "Did you go?" prompt. Option: keep started shows in Upcoming (with the checkbox) until 06:00.
- **After midnight (low/medium):** between 00:00 and 06:00 cards show the coming evening's shows with no day name, so they read like tonight. Option: prefix the day ("Sat 6:30 PM").
- **Dense clusters (medium):** leaders up to 240 px and occasional card overlaps at 390 px (West Village, late New Year's Eve).
- **Browse mode (low):** route dots keep their rings after the fade.
- **Data (low):** a comedy show (Jerry Seinfeld) passes the music filter.
- **Walking-route network: data and speed (medium–high; Waverly, 2026-12-11).** Routes, walk times and the train
  option need the NYC walking network (`data/graph/walk.bin`, ~6 MB). It downloads whole on the first map view and is
  then kept on the device for a week, so a first visit costs ~6 MB on top of the map tiles, and the full composition
  (routes, cards) takes ~11 s on throttled 4G (first map paint 2.9–3.5 s against a 3 s target). That is heavy for
  users on limited data plans or slow connections. Options:
  - split the network into area tiles (e.g. ~1–2 km squares) and fetch only those around the origin and its venues
    (likely well under 1 MB per visit; more requests, a build change and a worker change);
  - precompute walk times from a grid of points to venues, and fetch route lines only for what is shown;
  - show straight-line distances and cards first, then draw routes once the network arrives;
  - a "data saver" setting that skips routes on cellular.
  Decide the target (first-visit download and time to full map) before choosing.
- **Staten Island (low):** St. George Theatre gets no walking route or transit option from the other boroughs: the
  walking network has no ferry link. Option: add the Staten Island Ferry (Whitehall ↔ St. George) as a link in the
  walking network and as a "line" in the transit data. Buses are not needed elsewhere (2026-12-11 check).
- **Street label style (Waverly):** keeping the setlist style (default) for now; `?labels=ticket` is the best current
  alternative (`?labels=liner` also available). Decide before launch.
