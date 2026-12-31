# Coverage-lead collectors (side work, rough drafts, NOT VETTED)

Built 2026-12-31 on branch `coverage-collectors` (QUEUE row cov-1) for the top leads of the coverage research
(`data/research/continued-by-duet.md` on branch `research-coverage`). Same pattern as `sidework/custom/`: new files
only, nothing is read by the daily collection, nothing reaches the map.

- Venue-site drafts: `configs/<venue_id>.yaml`, `status: building`, not in `config/venuesites`.
- Multi-venue drafts (event sources): `sources.py`, registered only by `run_events.py`, never by the events workflow.
- Test workflow: `.github/workflows/sidework-coverage.yml`, started only by a push to `coverage-collectors` that
  changes `run.txt`. Output goes to the `coverage-out` branch.

## Status: not vetted
Bringing any of these into the project needs the Venue App acceptance process (`accept.py`, a checker who did not
build it) and Waverly's yes.

## Drafts and first results (runs of 2026-12-31, window Dec 31 to Feb 28)

"New" = not matched to a show we hold (`scripts/research/known.py file`, copied from `research-coverage`); tables
in `checks/*_overlap.csv`. Time agreement = for shows we already hold, the draft's start equals our start
(`scripts/research/agree.py`).

| Source | Reader | In window | New | Checks |
|---|---|---|---|---|
| jazz.report | `sources.py: jazzreport` (one API request) | 1,630 | 421: 282 named shows, 139 generic nightly rows (`jr_kind: residency_pattern`) | 5/5 sampled times match the venue's page (`checks/jazzreport_spot_check.csv`); 772 of 1,021 timed matches share a set time with our data, most others are later sets of the same show |
| The Green Room 42 | `plat/venuetix.py` (`route: render`) | 107 (83 main room, 24 Hudson Local) | 105 | 27/27 of the research's browser rows found; two runs identical |
| KEYED UP! | `sources.py: keyedup` | 21 (the calendar shows one week) | 19 | 2/2 matched times agree; 4 out-of-town listings dropped, 5 repeated links dropped |
| Folk Music Society | `sources.py: fmsny` + `fmsny.py` | 215 | 194 | 195/219 research rows found (the rest are the seasonal Gowanus Dredgers jams, dropped on purpose); 12/20 matched times agree, the 8 others are Lucinda's Tuesday bluegrass (newsletter 7pm, Lucinda's own calendar 8pm) |
| Radegast Hall | `plat/amelia_events.py` (`route: render`, browser read) | 32 | 32 | 31/31 research browser rows found. Plain requests got a bot-check page on runs 2 and 3; the browser read (Waverly 2026-12-31) showed no check and matched run 1 exactly. It stops if a check appears |
| Kissa Kissa | `plat/kissa_nights.py` | 30 | 30 | all nights marked `extras.dj`; two runs identical |
| Barzakh Café | existing `viewcy` | 16 | 16 | 16/16 research rows found; two runs identical |

### Open points for Waverly
- jazz.report publishes no reuse terms (API page: "Free, read-only JSON ... Please be gentle"). Waverly 2026-12-31:
  reuse its listings. Keep it to one request a run. The `nycjr` rows (a copy of the NYC Jazz Record, which we read
  directly) are skipped so they don't count as a second source.
- Green Room 42 and Radegast: browser reads, Waverly 2026-12-31. VenueTix's copied-Origin route stays off.
- jazz.report's generic nightly rows (its `residencies` source: Bemelmans, Tomi Jazz, Five Spot, Cellar Dog, Bill's
  Place; 139 to 143 rows a day) are left out of this draft since 2026-12-31 and go to the repeat-nights system
  (branch `repeat-nights`).
- KEYED UP! shows one week ahead, so it needs a weekly read to stay full. Rows are KEYED UP!'s own listings, not
  projected forward.
- Folk Music Society repeating sessions are a standing list the venues did not confirm (`extras.recurrence_basis`);
  Lucinda's shows the list's times can be stale.


## Acceptance check (2026-12-31)

See acceptance/README.md. Barzakh accepted; Radegast incomplete (detail fields unread); Green Room 42, Kissa Kissa, jazz.report, KEYED UP! and FMS failed, each with listed fixes. Branch only, not vetted.
