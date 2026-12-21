# Event-source venue ids — accuracy ledger (2026-12-20)

Built only from high-confidence matches (mapped events). `agree`: the venue dataset already carries the id for the same venue; `unlinked`: the venue dataset doesn't carry it (confidence comes from matches alone); `disagree`: the venue dataset carries it for another venue. Tiers by distinct events: 1 single, 2 probable, 3 very likely, 4+ highly certain; an id seen with two venues is `conflict` and never counts.

## By platform

| platform | ids | events | agree | unlinked | disagree | highly certain | conflict |
|---|---|---|---|---|---|---|---|
| dice | 32 | 286 | 286 | 0 | 0 | 18 | 0 |
| donyc | 94 | 1435 | 1383 | 1 | 51 | 58 | 2 |
| ebv | 204 | 263 | 2 | 261 | 0 | 10 | 0 |
| omr | 67 | 698 | 698 | 0 | 0 | 42 | 0 |
| ra | 12 | 20 | 1 | 19 | 0 | 1 | 0 |
| vs | 49 | 3112 | 3112 | 0 | 0 | 38 | 0 |

## Which signals carried this run's 2290 high-confidence matches

| signal | share of mapped events |
|---|---|
| name | 100.0% |
| location | 99.9% |
| platform | 98.1% |
| website | 68.8% |
| phone | 10.9% |
| ledger | 97.5% |

## Conflict ids (never used as a signal)

| id | venues | events |
|---|---|---|
| donyc:freddys-bar | 1 | 1 |
| donyc:jazz-at-lincoln-center | 1 | 50 |
