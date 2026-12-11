# Event-source venue ids — accuracy ledger (2026-12-11)

Built only from high-confidence matches (mapped events). `agree`: the venue dataset already carries the id for the same venue; `unlinked`: the venue dataset doesn't carry it (confidence comes from matches alone); `disagree`: the venue dataset carries it for another venue. Tiers by distinct events: 1 single, 2 probable, 3 very likely, 4+ highly certain; an id seen with two venues is `conflict` and never counts.

## By platform

| platform | ids | events | agree | unlinked | disagree | highly certain | conflict |
|---|---|---|---|---|---|---|---|
| dice | 24 | 141 | 141 | 0 | 0 | 14 | 0 |
| donyc | 78 | 662 | 661 | 0 | 1 | 45 | 1 |
| ebv | 39 | 40 | 0 | 40 | 0 | 0 | 0 |
| omr | 56 | 316 | 316 | 0 | 0 | 31 | 0 |
| ra | 4 | 6 | 1 | 5 | 0 | 0 | 0 |
| vs | 24 | 976 | 976 | 0 | 0 | 21 | 0 |

## Which signals carried this run's 1669 high-confidence matches

| signal | share of mapped events |
|---|---|
| name | 100.0% |
| location | 99.9% |
| platform | 83.1% |
| website | 64.3% |
| phone | 40.8% |
| ledger | 77.8% |

## Conflict ids (never used as a signal)

| id | venues | events |
|---|---|---|
| donyc:freddys-bar | 1 | 1 |
