# Open decisions and things waiting on Waverly

## What waits on Waverly
- **Accounts (milestone 7) — create the Supabase project.** Everything is built and tested in guest mode and against a
  mocked Supabase; it switches on by itself once the build has the two values. Steps (≈10 min, free plan):
  `supabase/README.md` — create the project, run `supabase/migrations/0001_user_events.sql` in the SQL editor, keep
  email magic links on, set Site URL / redirect URLs to `https://waverlylangston.github.io/Music-Map/` (+ `/**`,
  localhost for dev), then add repo Actions variables `VITE_SUPABASE_URL` and `VITE_SUPABASE_ANON_KEY` and re-run
  the `pages` workflow. Optional later: own SMTP (Supabase's built-in sender is rate-limited to a few emails an hour).
