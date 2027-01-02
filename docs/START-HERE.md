# Start here

Read this page and [QUEUE.md](QUEUE.md), nothing else, then open a document only when your task needs it. Priorities, in
order: **accuracy**, **little Claude usage**, **more coverage**.

## Where things stand (2027-01-01)
- **2027-01-01: the overnight listings are live**, collected with the single filter stage: 4,853 shows from January 1 to February 28 at 257 venues. [Report](refresh/filters-one-stage/test-report.md). Branch archived as `archive/refresh-filters-test`. Older notes follow.
- **2026-12-30: TicketWeb is in, refresh-2026-12-28 is finished and live.** 4,576 shows from December 27 to February 28 at 242 venues; the app file holds 6,354 with earlier nights. [Report](refresh/refresh-2026-12-28/README.md) · [TicketWeb check](refresh/refresh-2026-12-28/retest.md). Its branch is archived as `archive/refresh-2026-12-28`; start new work from `main`. Older notes follow.
- **January–February 2027, first run:** 2,175 shows at 108 venues. The app holds 3,903 shows including the December nights still to come.
  Details, thin sources and what broke: [janfeb-2027-report.md](janfeb-2027-report.md).
- **Accepted venue-site collectors:** 48 venue ids. Seven changed this session: six pass a live check; Mercury Lounge has two fixes waiting for a look (QUEUE jf-2).
- **Drafts:** 46 side collectors, not vetted; another session is hand-checking 41 of them on branch `vet-drafts`.
- **Performers:** 79 confirmed for these months, December's kept; 174 have a card on the map.

- **Genre round (2026-12-20):** collectors for under-covered music ([prompt](venuesites/prompts/venue-site-genre-round-prompt.md)).
  Accepted Bowery Palace, The Broadway, Groove, Young Ethel's (52 venue ids now); Purgatory rejected; map 2,344
  January–February shows, app 4,310 events. Ranking `data/venuesites/genre_rank.csv`; coverage
  [genre-coverage.md](venuesites/genre-coverage.md). Four link-check slices from run 50713156541 were still running
  at the rebuild; rebuild display once they land.

- **Shared work (Waverly, 2026-12-22):** cloud and duet sessions may take any open row in `docs/QUEUE.md`, whatever
  its owner hint; check it out first and never touch a checked-out row. See the queue header.

## Where things live
| Need | Place |
|---|---|
| Open work, who has what | [QUEUE.md](QUEUE.md); venue batches in [queue-batches.csv](queue-batches.csv) |
| Every rule, with its code | [rules.md](rules.md) |
| Dates being collected | `config/window.json` (rule G8); past months frozen in `data/archive/<month>/` |
| Decisions | [venuesites/decisions-log.md](venuesites/decisions-log.md), [app/decisions.md](app/decisions.md); waiting on Waverly: QUEUE section 2 |
| Venue-site collectors | [venuesites/](venuesites/README.md): playbook (add a venue), platforms, data contract, acceptance notes. Code `musicmap/venuesite/`, configs `config/venuesites/` |
| Drafts, not vetted | `sidework/`; output in `data/venuesites/side/` |
| Other stages | [venues/](venues/README.md) · [events/](events/README.md) · [performers/](performers/README.md) · [linking/](linking/README.md) · [app/](app/README.md), each with a playbook and lessons learned |
| Events kept off the map, and why | `data/events/ruled_out/` (record), `config/ruled_out_events.csv` (read by hand) |
| Waverly's checked facts | `data/curated/` (outrank everything) |
| Hand-checked answer keys | `scrapercheck/samples/<venue_id>.yaml` |
| What past sessions cost | [usage-log.md](usage-log.md) |

## How to run
All fetching runs in GitHub Actions, started by a session with the scripts below; nothing is
scheduled (`change-monitor` and `eventchanges` are disabled in GitHub; leave them off unless Waverly says otherwise). `--wait` blocks
until the run ends. Local setup: `pip install -r requirements.txt pyyaml pytest`, then `pytest tests/`.

| # | Step | Command |
|---|---|---|
| 1 | Event sources | `scripts/run_events.sh "<sources>" --wait`, in two passes, then `"ticketvenue geocode+summary"` ([order](events/1-collect/playbook.md)) |
| 2 | Venue sites | `scripts/run_venuesites.sh "collect,<ids>" --wait`; drafts `"side,<ids>"`; then `python -m musicmap.venuesite emit` |
| 3 | Pre-checks, no agent | `python -m musicmap.venuesite.compare`, `python -m musicmap.venuesite.accept stability <id>`, `python -m scrapercheck.score` |
| 4 | Event dedupe | `bash scripts/eventdedupe_all.sh 4` |
| 5 | Event display | `python -m musicmap.eventdisplay.targets`; commit; `scripts/run_eventdisplay.sh "linkcheck@0/12 … linkcheck@11/12 descscore" --wait`; `bash scripts/eventdisplay_all.sh` |
| 6 | Linking, core data, app file | `bash scripts/run_linking.sh` |
| 7 | Performers, then step 6 again | [performers/README.md](performers/README.md) |

Jobs that fetch the same site must not run side by side (Dice and Eventbrite appear in both steps 1 and 2). Pushing
`app/**` to `main` redeploys the site.

Collectors that need attention: [venuesites/collector-review.md](venuesites/collector-review.md).

## Rules in force
- **Data processes run only when Waverly instructs it**, one by name or as a group; see [processes.md](processes.md).
- **Acceptance:** an agent that did not build the collector checks the live site: recall ≥98%, every checked field
  correct, stable across two runs. No pooling across venues. Report counts and the page formats covered.
- **Check cheaply:** scripts first. An agent sees a collector only when a script flags it or its code or config changed.
  One checker per batch; after a fix, re-check only the defects and a few other events. Save what a checker reads as a sample.
- **Fetching:** robots.txt is flagged, not obeyed, on venue sites (VS5); crawl-delay is kept. Never sign in, solve a
  CAPTCHA or get around a 403 or 429.
- **Access:** `fetch` items in cloud sessions, `browser` items (DICE above all) in duet sessions.
- **Waverly:** message her when starting a check that needs her approvals. Unanswered prompts time out and block the
  rest. Put all decisions in one message per session.
- **A blank beats a wrong value** (G1). Her curated facts win (G2).

## End of every session
Close or release your queue items · one line in [usage-log.md](usage-log.md) · new rules in [rules.md](rules.md),
decisions in the log · update the numbers above · a short report: what changed, counts, what waits on Waverly, what's next.
