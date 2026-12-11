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
- **App name** ("Tuned In" is the working name, used in the logo), **account menu contents**, **attendance beyond self-report**.
- **Apple / Google developer accounts** before store builds (the native wrap).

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
- **Load (medium):** first map paint 2.9–3.5 s on throttled 4G (target 3 s); routes need the ~6 MB walk graph, so the full composition takes ~11 s on 4G. Option: split the walk graph into tiles by area.
