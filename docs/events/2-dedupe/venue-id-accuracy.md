# Event-source venue ids — accuracy ledger (2026-12-15)

Built only from high-confidence matches (mapped events). `agree`: the venue dataset already carries the id for the same venue; `unlinked`: the venue dataset doesn't carry it (confidence comes from matches alone); `disagree`: the venue dataset carries it for another venue. Tiers by distinct events: 1 single, 2 probable, 3 very likely, 4+ highly certain; an id seen with two venues is `conflict` and never counts.

## By platform

| platform | ids | events | agree | unlinked | disagree | highly certain | conflict |
|---|---|---|---|---|---|---|---|
| dice | 24 | 144 | 144 | 0 | 0 | 14 | 0 |
| donyc | 78 | 667 | 666 | 0 | 1 | 45 | 1 |
| ebv | 40 | 41 | 0 | 41 | 0 | 0 | 0 |
| omr | 56 | 319 | 319 | 0 | 0 | 31 | 0 |
| ra | 5 | 7 | 1 | 6 | 0 | 0 | 0 |
| vs | 41 | 1115 | 1115 | 0 | 0 | 30 | 0 |

## Which signals carried this run's 1730 high-confidence matches

| signal | share of mapped events |
|---|---|
| name | 100.0% |
| location | 99.9% |
| platform | 84.7% |
| website | 64.9% |
| phone | 39.6% |
| ledger | 79.9% |

## Conflict ids (never used as a signal)

| id | venues | events |
|---|---|---|
| donyc:freddys-bar | 1 | 1 |
