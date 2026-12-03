# Events 3 — Display info and map fit (December 2026)

Chooses the value the map shows for every display field of every deduplicated event, scores whether the event belongs
on the map at all, and decides which events are displayable. Code `musicmap/eventdisplay/`, data
`data/eventdisplay/`, docs `docs/eventdisplay/` ([METHODS](../../eventdisplay/METHODS.md),
[audit](../../eventdisplay/audit.md), [LOG](../../eventdisplay/LOG.md), [missing](../../eventdisplay/missing.md)).
Prompt: [prompts/03-display-prompt.md](prompts/03-display-prompt.md).

## Decisions and why
| Choice | Why |
|---|---|
| Displayable = date, venue, name and performers shown **and** fit class `fit`/`likely_fit` (Waverly) | A blank beats a wrong value; users act on what they see |
| Light link check of every candidate ticket/info URL in Actions (`eventdisplay` workflow), 2 s per host, blocks logged | The selling page is the best evidence for date, time, price and status |
| JSON-LD times converted to New York time; starts before 6 am belong to the previous night | Selling pages publish UTC; raw clocks produced "11 pm vs 6 pm" conflicts |
| Source-trust support with measured clock reliability (DoNYC 0.96 … NYC Jazz Record 0.88) | Same approach as venue display; reliability measured in the dedupe stage |
| Title variants grouped by containment, shortest shown | "X Quartet" and "X Quartet with sidemen" agree; the headline is the clean title |
| Performer penalties for title-split event wording and Songkick-only names | The two largest error classes in review |
| Map fit = logistic model on Claude's labels + the hard scope rules in [music-scope.md](music-scope.md) (M2, M3, M5, M7, M8) | Many weak signals; a venue's share of curated-music and DJ listings is the strongest |
| Outside NYC → `out` (M7; Waverly confirmed 2026-12-03, now also dropped at collection) | The collection let in Berlin, Turin, NJ and Long Island events; the map is NYC-only |
| DJ-led nights without vinyl / composer / live evidence → `out` (M5; confirmed 2026-12-03) | Removes most RA and many Dice club listings |
| Grey areas (Nutcracker, opera, Lessons & Carols, drag/cabaret, piano-bar singalongs) → borderline (M8; 2026-12-03) | Waverly's call: kept but not shown until decided |
| Descriptions scored in Actions; only pointers, hashes and features committed | Private-text rule |

## Commands
```bash
python -m musicmap.eventdisplay.targets                    # candidate ticket/info URLs -> link_targets.parquet (12 shards by host)
scripts/run_eventdisplay.sh "linkcheck@0/12 linkcheck@1/12 linkcheck@2/12 linkcheck@3/12 linkcheck@4/12 linkcheck@5/12 linkcheck@6/12 linkcheck@7/12 linkcheck@8/12 linkcheck@9/12 linkcheck@10/12 linkcheck@11/12 descscore" --wait
bash scripts/eventdisplay_all.sh                           # build (~4 min) + report (DuckDB views, missing.md)
python -m musicmap.eventdisplay.review fit_sample          # ~300 events to label for map fit (also hard_sample for fields)
python -m musicmap.eventdisplay.calibrate fit              # refit the fit model and class cut-offs from labels + audits
python -m musicmap.eventdisplay.calibrate fields           # per-field show thresholds -> review/thresholds.json
python -m musicmap.eventdisplay.audit sample <k> ; python -m musicmap.eventdisplay.audit show <k> 0 50 ; python -m musicmap.eventdisplay.audit rates <k>
```
`linkcheck` and `descscore` run in Actions (`eventdisplay.yml`); `descscore` reads the full descriptions from the private
repo there and commits only features, hashes and pointers. Audits: label `review/audit_<k>.csv`; the latest audit is held
out of training (`AUDIT_HOLDOUT` in `calibrate.py`).

## Checking a rule change
```bash
cp data/eventdisplay/map_fit.parquet /tmp/fit_before.parquet && bash scripts/eventdisplay_all.sh
python -c "import pandas as pd;a=pd.read_parquet('/tmp/fit_before.parquet');b=pd.read_parquet('data/eventdisplay/map_fit.parquet');m=a.merge(b,on='event_id');print(pd.crosstab(m.fit_class_x,m.fit_class_y))"
```

## Results (2026-12-03; quality figures are Claude's self-estimates)
- **6,956 events → 1,332 displayable** (1,330 performances, 2 festival parents). Not displayable: missing performers
  and/or name (largest), fit below `likely_fit`, 374 `date_unconfirmed` (316 series parents + 58 with conflicts).
- **Map fit (rules v2):** fit 1,426 · likely_fit 770 · borderline 1,444 · unlikely_fit 2,334 · out 982 (v1, audited: fit 1,430 · likely_fit 771 · borderline 1,442 · unlikely 2,369 · out 944). Out/unlikely
  categories (v2): DJ non-vinyl 506, outside NYC 201, comedy 200, class/workshop 171, theatre 110, grey area 77, other 1,731.
- **Shown coverage:** date 94.6%, venue 86.1%, info link 77.8%, start 70.4%, name 64.9%, performers 53.6%, ticket
  link 50.1%, price 31.0%, age 14.0%, doors 11.0%, status 121 events (104 sold out, 10 rescheduled, 4 postponed, 3 cancelled).
- **Link check:** 11,628 URLs — 7,121 live, 2,954 redirected, 395 dead, 1,115 blocked (RA, Ticketmaster, some
  TicketWeb/AXS/SeeTickets), 43 errors; 5,224 links confirmed same event, 48 same name other date, 5 another event.
- **Final audit (237 events):** name 99.5% [97.3–99.9], date 100% [98.4–100], start 100% [97.7–100], venue 100%
  [98.3–100], ticket 100% [96.8–100], info 100% [97.8–100], price 100% [94.1–100]; **performers 92.8% [88.3–95.7]
  (target missed)**; map fit (displayable truly in scope) 98.3% [95.2–99.4]; 3 of 189 in-scope events missed.
