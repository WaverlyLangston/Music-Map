# Event-source venue ids — accuracy ledger (2026-12-23)

Built only from high-confidence matches (mapped events). `agree`: the venue dataset already carries the id for the same venue; `unlinked`: the venue dataset doesn't carry it (confidence comes from matches alone); `disagree`: the venue dataset carries it for another venue. Tiers by distinct events: 1 single, 2 probable, 3 very likely, 4+ highly certain; an id seen with two venues is `conflict` and never counts.

## By platform

| platform | ids | events | agree | unlinked | disagree | highly certain | conflict |
|---|---|---|---|---|---|---|---|
| dice | 37 | 303 | 303 | 0 | 0 | 19 | 0 |
| donyc | 100 | 1489 | 1435 | 2 | 52 | 60 | 3 |
| ebv | 208 | 269 | 4 | 265 | 0 | 10 | 0 |
| omr | 71 | 706 | 704 | 1 | 1 | 42 | 1 |
| ra | 12 | 21 | 1 | 20 | 0 | 1 | 0 |
| vs | 82 | 3777 | 3777 | 0 | 0 | 54 | 0 |

## Which signals carried this run's 2733 high-confidence matches

| signal | share of mapped events |
|---|---|
| name | 100.0% |
| location | 99.9% |
| platform | 98.8% |
| website | 74.1% |
| phone | 10.2% |
| ledger | 96.0% |

## Conflict ids (never used as a signal)

| id | venues | events |
|---|---|---|
| donyc:freddys-bar | 1 | 1 |
| donyc:jazz-at-lincoln-center | 1 | 50 |
| donyc:lincoln-center | 1 | 1 |
| omr:lincoln-center-david-geffen-hall | 1 | 1 |
