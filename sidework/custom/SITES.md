# Custom venue sites: per-site log (rough drafts, not vetted)

Waverly's plan (2026-12-14, repeated 2026-12-15): a quick draft per site that gets the right information most of the
time, a quick check, then the next site. A deeper check comes later. Each entry: time spent, approach, what was hard,
quick-check result. Pages were fetched from GitHub's runners (`run.txt`: `fetch`) and the configs run offline against
them with `sidework/wordpress/local.py`, then live in one `collect` run.

## 1. Kaufman Music Center (v_918e3aa1bee8), kaufmanmusiccenter.org
- Time: about 10 minutes, including a small new reader, `musicmap/venuesite/plat/month_grid.py` (new file): month-grid
  calendars whose day cells show only the day number; the month comes from the URL the page was opened for.
- Approach: `/kc/calendar/{year}/{mm}/`, the whole-building calendar (Merkin Hall and the school halls). One link per
  event with time and title. "Holiday Break - Closed" cells dropped.
- Hard parts: none. Performers are not split from titles; prices are on the event pages only.
- Quick check (page fetched 2026-12-15): 15 of 15 December events became shows with the right day, time and title.

## 2. Zürcher Gallery (v_f5238798bc2f), galeriezurcher.com
- Time: about 5 minutes. Existing `text_lines` reader on the Concerts page, which is plain text, one line per concert
  with the year ("December 10, 2026 Bahar Badiei & Niloufar Shiri"). Squarespace site, but not a Squarespace events
  collection, so the repo's `squarespace` reader does not apply.
- Hard parts: none. No times or prices on the page; each title is the list of players, split on commas, "&" and "and".
- Quick check: 2 of 2 December concerts (Dec 5 Yacouba Sissoko, Dec 10 Bahar Badiei & Niloufar Shiri).

## 3. The Church of Saint Mary the Virgin (v_a5f335684ccc), stmvirgin.org
- Time: about 5 minutes. Existing `text_lines` reader on the 2026-2027 Concerts & Events page: a "December 5, 2026 -"
  line, then the presenter on the next line.
- Hard parts: no times on the page (rental concerts; times are on the presenters' sites). "Offerings" is a series whose
  programme isn't named. A play in February is dropped.
- Quick check: 7 of 7 December lines became shows.

## 4. 11th St. Bar (v_3fc10bae2b34), 11thstbar.com
- Time: about 8 minutes. Existing `html` reader on the SpotHopper events page: each event's add-to-calendar block gives
  start and end in New York time. No SpotHopper collector exists; Mehanata, The Laurels, Fandi Mata and Margarita
  Island also use SpotHopper and may take the same settings.
- Hard parts: the bar lists football matches, "Open for Christmas Eve" and closures as events; those are dropped by
  title. Weekly nights (Monday jazz, Sunday Irish session) appear only once, at their next date.
- Quick check: 10 of 10 music events from Dec 15 to Dec 31 became shows with the right start time.

## 5. H0l0 (v_5dc906215dc9), h0l0.nyc
- Time: about 8 minutes. Existing `html` reader on the home page (Next.js, rendered on the server): h2 title, then
  "Fri, Dec 18 10:00pm", then a lineup, and a Resident Advisor ticket link.
- Hard parts: the first card has a style tag between title and date, so the date selector is "the first p after the
  h2". The page has no year, and the selectors use MUI class names that can change on a redeploy. Club nights: the DJ
  rule (M5) is left to the event pipeline. Lineups are not split into performers yet.
- Quick check: 5 of 5 December nights (Dec 17, 18, 19, 30, 31).

## 6. Christ and St. Stephen's Church (v_f2847b0a29ca), csschurch.org
- Time: about 8 minutes, including a small new reader, `musicmap/venuesite/plat/date_lines.py` (new file): text pages
  where the title is the line before the date line. It drops script and style text before reading lines.
- Approach: "Upcoming Music Events" page: title, then "Monday, December 14 — 7:30 PM".
- Hard parts: the admission price is in the blurb and not read yet.
- Quick check: 2 of 2 December events (Dec 14 An Enchanted Christmas 7:30 pm, Dec 20 Family Carol Sing-Along 3 pm).
