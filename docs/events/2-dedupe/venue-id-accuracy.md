# Event-source venue ids — accuracy ledger (2026-12-23)

Built only from high-confidence matches (mapped events). `agree`: the venue dataset already carries the id for the same venue; `unlinked`: the venue dataset doesn't carry it (confidence comes from matches alone); `disagree`: the venue dataset carries it for another venue. Tiers by distinct events: 1 single, 2 probable, 3 very likely, 4+ highly certain; an id seen with two venues is `conflict` and never counts.

## By platform

| platform | ids | events | agree | unlinked | disagree | highly certain | conflict |
|---|---|---|---|---|---|---|---|
| dice | 37 | 302 | 302 | 0 | 0 | 19 | 0 |
| donyc | 100 | 1484 | 1430 | 2 | 52 | 59 | 3 |
| ebv | 207 | 268 | 4 | 264 | 0 | 10 | 0 |
| omr | 70 | 703 | 701 | 1 | 1 | 42 | 1 |
| ra | 12 | 20 | 1 | 19 | 0 | 1 | 0 |
| vs | 78 | 3732 | 3732 | 0 | 0 | 53 | 0 |

## Which signals carried this run's 2724 high-confidence matches

| signal | share of mapped events |
|---|---|
| name | 100.0% |
| location | 99.9% |
| platform | 98.8% |
| website | 73.9% |
| phone | 10.1% |
| ledger | 96.0% |

## Conflict ids (never used as a signal)

| id | venues | events |
|---|---|---|
| donyc:freddys-bar | 1 | 1 |
| donyc:jazz-at-lincoln-center | 1 | 50 |
| donyc:lincoln-center | 1 | 1 |
| omr:lincoln-center-david-geffen-hall | 1 | 1 |
