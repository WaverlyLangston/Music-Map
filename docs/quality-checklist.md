# Periodic quality checklist

Run these against **whatever version is live** (https://waverlylangston.github.io/Music-Map/), whenever a rebuild lands or every couple of weeks, and fix what turns up while it is fresh. Nothing here runs on a schedule; the old automatic app-checks run was retired on 2026-12-27 because it failed in the background for weeks without anyone acting on it.

Each run writes `docs/quality/<date>.md` and adds a row to `data/quality/history.csv`, so the next run can compare.

## A. Data checks (script, ~10 seconds)

```
python scripts/quality_checks.py --sample 60
```

| # | Check | What to look for | Usual fix |
|---|---|---|---|
| Q1 | Counts: app events, venues with events, shown-class events, pool | A drop of more than ~5% since the last run | Find the collector or source that shrank (`docs/venuesites/`, source health) |
| Q2 | Links: dead, page says the event isn't there, redirects to a general page, no link, not yet checked, blocked by the site | Any dead or "gone" link; a host with many | Prefer another source's link (`choose_links`), or fix the collector's ticket_url |
| Q3 | Missing prices (free counts as priced), by venue | Venues where every event lacks a price, when the venue does post prices | Add price reading to that venue's collector |
| Q4 | Music events that never reach the map, by reason: not displayable (missing name / performers / venue name), no venue match, venue has no pin | Big reasons and big venue names | Collector field fixes; venue matching or new venue records |
| Q5 | Duplicates (same venue, night, start, title) and events with no start | Any duplicate pair | Dedupe rules |
| Q6 | Accepted collectors whose venue shows nothing in the window | A venue that should have listings | Re-run or repair the collector |
| Q7 | Comedy-guard and DJ-rule spot lists (10 random each) | A real concert held back, or a party let through | Adjust `musicmap/eventdisplay/fit.py`, record in `docs/events/music-scope.md` |
| Q9 | Performers read from the event name (rule ES12c): how many, venues whose titles now disagree with listed lineups, ten at random | An event, party or series name shown as if it were a performer; any venue marked "check" | Mark the venue `no` in `config/title_formats.csv`, or answer the title in `data/curated/title_acts.csv` |
| Q10 | Names that may be a showcase series or presenter shown as the performer (rule ES21) | A name that is not an act | Add it to `config/series_names.csv` |
| Q8 | Accuracy sample (`data/quality/accuracy_sample_<date>.csv`) | — | Feeds section C |

## B. UI checks (live site)

Automated, on demand: GitHub → Actions → **app-checks** → Run workflow (target `live`, the default; `build` tests a fresh build of main instead). Results land on the `app-checks` branch.

By hand, on a phone and a laptop:

- [ ] First load: dots appear within ~3 s on a normal connection; no blank map, no console errors.
- [ ] Today/tonight shows by default; day switching works, including days loaded in the background.
- [ ] Search finds a performer, a venue and a title word **immediately**, including for shows weeks out.
- [ ] Tapping a dot opens the card; card shows time, price (or "price not listed"), link, transit line (`6→Q` transfer arrow), walking time.
- [ ] Ticket link opens the right event page (try 5).
- [ ] Save a show, reload, it is still saved; "Did you go?" appears after the date.
- [ ] Sold-out, cancelled and free labels show correctly.
- [ ] Keyboard and screen reader: cards and buttons reachable and named.

## C. Independent accuracy review (every month or two)

1. Take the Q8 sample (60 shown events, random, seeded by date).
2. Give it to reviewers that have **not** seen the pipeline (fresh agents, or people), split into batches of ~10. Each researches every event on its own — the venue's own site first, then ticketing sites and listings — **without** opening the map's link first, and records for each field (date, start time, venue, performers, price, sold-out/cancelled, link): `correct`, `wrong` (with the right value and source), `missing on map but found`, `not verifiable`.
3. Score: % correct per field and overall (of verifiable fields), % missing, % wrong; then look for patterns by source/platform, venue type, event type (DJ, jazz residency, classical, festival) and field.
4. Write the result to `docs/quality/accuracy-<date>.md` and add fix rows to `docs/QUEUE.md`.

## History

| Date | Run | Notes |
|---|---|---|
| 2026-12-27 | first run | data: `docs/quality/2026-12-27.md`; accuracy: `docs/quality/accuracy-2026-12-27.md` (93% of verifiable fields correct, prices 59%) |
| 2026-12-27 | app-checks, live, after split loading | 107 pass, 5 fail: subway-tube zoom check times out (3 viewports, older issue); NYE 23:30 no-location fallback lands near 1 venue, not 3 (2, data-dependent, also fails with the old loader). Load on 4G + 4× CPU: first map paint 2.50 s (3.87 s before), map data 1.0 s, all days 4.1 s |
