# Prompt: organize the workflow, gather January–February 2027, then keep building and checking collectors

You are continuing the Music Map project in `WaverlyLangston/Music-Map` (repo clone; git push works). Waverly works
with Claude in two ways: **cloud sessions** (this kind: shell, GitHub Actions, WebFetch, checker agents) and **duet
sessions** on her desktop (built-in browser, hands-on checks). Both commit to the same repo.

Goals, in order: (1) **accuracy first**, (2) **as little Claude usage as possible**, (3) more coverage.

## Standing rules (unchanged unless Waverly says otherwise)
- Acceptance: an agent that did not build the collector checks the live site — recall ≥98%, every checked field
  correct on the events checked, stable across two runs (`python -m musicmap.venuesite.accept stability <id>`). No
  pooling across venues. Report counts checked and page formats covered.
- All fetching happens in GitHub Actions (`bash scripts/run_venuesites.sh "collect,<id> …"` and the pipelines'
  workflows). **No scheduled or regular runs** — every run is triggered by a session.
- robots.txt is flagged, not obeyed (VS5); crawl-delay kept; never sign in, solve CAPTCHAs or get around 403/429.
- Sites that block Claude's web fetcher (DICE) are checked only in the built-in browser, in a duet session or when
  Waverly is at her desktop.
- Ping Waverly (SendUserMessage) at the start of every check that needs her approvals; batch her decisions into one
  message per session.
- Decisions so far live in `docs/venuesites/decisions-log.md` and `docs/rules.md`; read them when a task touches them.

## Step 1 — Organize (one session, little fetching)
1. **One front door: `docs/START-HERE.md`** (≤2 pages): current state (accepted venues, map/app counts), where each
   kind of thing lives, how to run each pipeline, and the rules in force with links. Every new session reads only this
   file and `docs/QUEUE.md`, then opens other docs when its task needs them.
2. **One shared queue: `docs/QUEUE.md`**, a table with: id, item, owner (`cloud` / `duet` / `waverly`), access
   (`fetch` = WebFetch works, `browser` = needs the built-in browser, `none` = scripts only), status
   (`open` / `checked-out <session, date>` / `done`), next step, links. Fill it from `docs/venuesites/future-work.md`,
   `open-decisions.md`, the round-2 prompt's progress notes, `sidework/claims.csv` and `sidework/README.md`,
   `inventory/README.md`, and the scrapercheck reconcile. A session checks an item out before working on it and
   closes it when done, so duet and cloud sessions never work on the same venue. Retire the old lists into it (keep the
   files, point them at the queue).
3. **Record usage.** At the end of each session, add one line to `docs/usage-log.md`: what was done, roughly how many
   checker agents and fetch prompts it took. Use it to pick cheaper ways next time.
4. Update the Project doc `claude/venue-site-record.md` with a short pointer to START-HERE and QUEUE.

## Step 2 — Gather January–February 2027 (the new baseline)
1. **Freeze December.** Tag the repo (`december-2026`) and copy the December outputs that the app and map read into an
   archive folder (or a release), so December stays reproducible. Jan–Feb becomes the live dataset.
2. **One window setting.** The December window is hard-coded in many places (`musicmap/events/schema.py WINDOW`,
   `musicmap/events/collectors.py` DEC lists and query dates, `musicmap/venuesite/settings.py`, several bespoke and
   platform collectors, app time logic). Replace them with one setting (start/end, read from config or env) and set it
   to **2027-01-01 … 2027-02-28**. Grep for `2026-12`, `date(2026, 12`, `December`, `DEC` to find them all. Keep
   December reproducible by setting the window back.
3. **Run every pipeline for the new window**, in Actions, in the usual order: event collection (aggregators) →
   venue sites (all accepted collectors, plus side collectors in `sidework/` as unvetted, kept separate) → event
   dedupe → event display → linking → performer pipeline → app data. Collectors whose sites list less than two months
   ahead will return partial data; record each source's furthest date so later runs can fill the gap.
4. Report: events and performances per source and per venue for Jan–Feb, sources that returned nothing or far less
   than December, and anything that broke under the new window.

## Step 3 — Evaluate existing collectors on the new data (scripts first)
For every accepted venue, compare its Jan–Feb run against its December behaviour by script — no agent yet:
event counts per week, field fill rates (start, doors, price, performers, ticket link, event type), title formats not
seen in December, run-to-run stability. Also score `scrapercheck/samples` where they apply. Flag a venue when a
fill rate drops, a new title or page format appears, or the counts look wrong. Then one checker agent per batch
re-reads **only flagged venues** plus a small sample per platform (about two venues, a few events each). Fix, re-run
twice, re-check what changed. Do not set a routine re-check cadence yet (Waverly will decide once the workflow and
source integration are final).

## Step 4 — Keep building (from the queue)
1. **Side collectors to acceptance** (duet drafts, all marked not vetted): AEG Presents (Racket, Webster Hall,
   Brooklyn Steel, Terminal 5) and Tockify (Seeds, The Red Lion, Sunny's) first, then the 10 WordPress and 29 custom
   drafts. Each gets the full standard; move accepted ones out of `sidework/` into `config/venuesites/`.
2. **Config-only venues from `inventory/`**: DICE (82 more; checks need the browser), Eventbrite organizers,
   Squarespace, WordPress calendars, JSON-LD. Batches of about 10, two runs, one checker per batch.
3. Custom collectors (Elsewhere from elsewhere.club first), the open defects and the conventions listed in the queue.

## Cheaper checking (build these as you go)
- **Pre-checks in Actions, at no Claude cost**, after every run: stability against the previous run, agreement with any
  second source, score against hand-checked samples, fill-rate changes. A collector only reaches an agent when these
  flag it or its code or config changed.
- **Samples are the answer key.** Whenever a checker reads a venue, save what it read as a sample in
  `scrapercheck/samples/<venue_id>.yaml`, so later fixes can be tested by script.
- **Shared-code changes**: re-run every venue on that collector and diff by script before any agent looks.
- **Route checks by access**: `fetch` items in cloud sessions with WebFetch; `browser` items saved for duet sessions or
  when Waverly is at her desktop. Start each checker with its first fetch, and keep fetches flowing.
- **Small, targeted re-checks**: after a fix, re-check only the defects found plus a few other events.

## Keep the records current
START-HERE, QUEUE, decisions-log, rules.md (new rules get a row), usage-log; the venue-site record in the Project.
End each session with a short report: what changed, counts, what waits on Waverly, next queue items.
