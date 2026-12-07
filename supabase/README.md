# Supabase setup (accounts)

The app runs in guest mode (saves on the device only) until two build variables exist. Everything else is already
built: once the variables are set and the Pages workflow re-runs, the Sign in panel turns on by itself.

Takes about 10 minutes. Free plan is enough.

## 1. Create the project
1. Go to https://supabase.com → **Start your project** → sign in (GitHub sign-in is fine).
2. **New project**. Organization: your personal one. Name: `tuned-in`. Database password: generate one and keep it
   in your password manager (the app never needs it). Region: **East US (North Virginia)**. Plan: **Free**.
3. **Create new project** and wait until the dashboard says it is ready (1–2 minutes).

## 2. Create the table
1. Left sidebar → **SQL Editor** → **New query**.
2. Paste the whole of `supabase/migrations/0001_user_events.sql` from this repo.
3. **Run**. Expect "Success. No rows returned".
4. Check: left sidebar → **Table Editor** → `user_events` exists and shows **RLS enabled** (no "RLS disabled" warning).

## 3. Turn on email magic links
1. Left sidebar → **Authentication** → **Sign In / Providers** (older dashboards: **Providers**).
2. **Email**: enabled. **Confirm email**: on (default). Save.
3. Leave all other providers off for now (Google / Apple come later).

## 4. Allow the app's addresses
1. **Authentication** → **URL Configuration**.
2. **Site URL**: `https://waverlylangston.github.io/Music-Map/` → Save.
3. **Redirect URLs** → **Add URL**, add each of these:
   - `https://waverlylangston.github.io/Music-Map/`
   - `https://waverlylangston.github.io/Music-Map/**`
   - `http://localhost:5173/**` (local `npm run dev`)
   - `http://localhost:4173/**` (local `npm run preview`)

   The app asks Supabase to send people back to `…/Music-Map/?p=profile`; the `**` entries allow that.

## 5. Give the build the two public values
1. Supabase: **Project Settings** (gear) → **API** (or **Data API** / **API Keys**).
   - Copy **Project URL** (looks like `https://abcdefghij.supabase.co`).
   - Copy the **anon public** key (newer dashboards: the **publishable** key, `sb_publishable_…`).
2. GitHub: https://github.com/WaverlyLangston/Music-Map → **Settings** → **Secrets and variables** → **Actions** →
   **Variables** tab → **New repository variable**:
   - Name `VITE_SUPABASE_URL`, value = the Project URL.
   - Name `VITE_SUPABASE_ANON_KEY`, value = the anon / publishable key.
3. **Actions** tab → **pages** workflow → **Run workflow** (branch `main`). When it finishes, open the app →
   Profile → account button → **Sign in**.

**The anon / publishable key is public by design**: it ships inside the app's JavaScript and only allows what the
row-level security policies allow (each signed-in user sees only their own rows). That is why these are plain
*Variables*, not secrets. **Never** put the `service_role` / secret key anywhere in the repo, the app or GitHub.

## Local development with accounts
Create `app/.env.local` (git-ignored) with the same two values:
```
VITE_SUPABASE_URL=https://abcdefghij.supabase.co
VITE_SUPABASE_ANON_KEY=eyJ...
```

## Notes
- Free projects pause after a week without traffic; the dashboard has a **Restore** button. While paused the app
  keeps working in guest mode and shows a "couldn't reach your account" toast.
- Supabase's built-in email sender is rate-limited (a few emails an hour) — fine for testing. For real use, add your
  own SMTP under **Authentication** → **Emails** → **SMTP settings**.
- Deleting a user (Authentication → Users) deletes their rows (`on delete cascade`).
