# Event-source venue ids — accuracy ledger (2026-12-20)

Built only from high-confidence matches (mapped events). `agree`: the venue dataset already carries the id for the same venue; `unlinked`: the venue dataset doesn't carry it (confidence comes from matches alone); `disagree`: the venue dataset carries it for another venue. Tiers by distinct events: 1 single, 2 probable, 3 very likely, 4+ highly certain; an id seen with two venues is `conflict` and never counts.

## By platform

| platform | ids | events | agree | unlinked | disagree | highly certain | conflict |
|---|---|---|---|---|---|---|---|
| dice | 32 | 285 | 285 | 0 | 0 | 18 | 0 |
| donyc | 94 | 1419 | 1367 | 1 | 51 | 57 | 2 |
| ebv | 198 | 242 | 1 | 241 | 0 | 8 | 0 |
| omr | 67 | 697 | 697 | 0 | 0 | 42 | 0 |
| ra | 12 | 20 | 1 | 19 | 0 | 1 | 0 |
| vs | 45 | 2966 | 2966 | 0 | 0 | 35 | 0 |

## Which signals carried this run's 2211 high-confidence matches

| signal | share of mapped events |
|---|---|
| name | 100.0% |
| location | 99.9% |
| platform | 97.5% |
| website | 65.3% |
| phone | 11.2% |
| ledger | 98.8% |

## Conflict ids (never used as a signal)

| id | venues | events |
|---|---|---|
| donyc:freddys-bar | 1 | 1 |
| donyc:jazz-at-lincoln-center | 1 | 50 |
