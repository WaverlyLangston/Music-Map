# Acceptance check of the coverage drafts (2026-12-31)

Waverly asked for the acceptance check (2026-12-31 14:52 UTC). Standard: docs/venuesites/playbook.md section 6
(recall >= 98%, every field >= 97%, two stable runs). Checkers were fresh agents that did not build the collectors;
they read each venue's or source's own pages (WebFetch or the cloud browser) before opening our rows, then checked
a random sample field by field. No bot checks or sign-ins were met. Rules they followed: RULES.md here.
Rows sampled from run 52979830887 (run 5); stability compared with run 52985505870 (run 6).

Event sources have no formal acceptance process in the repo. The same thresholds were used, with the truth taken
from the venue's own page where possible (jazz.report, KEYED UP!) or the source document (FMS newsletter).

| Source | Verdict | Recall | Field sample | What was wrong |
|---|---|---|---|---|
| Barzakh Cafe | accepted | 16/16 | all 16 rows, 96/96 fields | nothing judged; NYE sold out and doors not captured |
| Radegast Hall | incomplete | 32/32 | 30 rows: date, time, title 30/30; performers, price, ticket not read | detail popups not opened (shared browser window); one DJ label likely wrong |
| The Green Room 42 | failed | 37/37 (Dec 31-Jan 21) | 30 rows: performers 20/27 | performers blank when named only in the header or card |
| Kissa Kissa | failed | 30/30 | 30 rows: price 18/30 | "Free, no cover" missed on 10 cards; NYE prices blank |
| jazz.report | failed | 35/37 (9 venues, Jan 3 and Jan 8) | 30 rows: performers 10/29, price 21/29 | missing sidemen and leaders; price_max never filled; 2 Birdland shows missing; 1 bad time (Bar Bayeux) |
| KEYED UP! | failed | 12/15 NYC events | 12 rows: 69/84 fields | 3 events missed; performers blank on 8; 2 venue fields; one $1.50 oyster price; Bar Lunatico's own site disagrees (NYE show, closed Jan 1) |
| Folk Music Society | failed | 53/59 (Jan 1-15) | 30 rows: performers 26/30 | Gowanus Dredgers sessions and Peoples' Voice Cafe missing; hosts not kept; boroughs guessed for 5 bars |

Stability: all four venue sites, jazz.report and FMS identical between runs 5 and 6. KEYED UP! went 14 to 21 rows
(its calendar changed or loaded more), so it is not stable.

Per-source files: <source>_checker_list.csv (blind list), <source>_recall.csv, <source>_fields.csv, and *_sample.csv /
*_all.csv (our rows as checked). Rows for the four venue sites are in data/venuesites/acceptance.csv on this branch.
Only Barzakh's sidework config is set to accepted; nothing is in config/venuesites and nothing goes live until Waverly vets it.
