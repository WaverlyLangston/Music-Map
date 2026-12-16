# Event-source venue ids — accuracy ledger (2026-12-16)

Built only from high-confidence matches (mapped events). `agree`: the venue dataset already carries the id for the same venue; `unlinked`: the venue dataset doesn't carry it (confidence comes from matches alone); `disagree`: the venue dataset carries it for another venue. Tiers by distinct events: 1 single, 2 probable, 3 very likely, 4+ highly certain; an id seen with two venues is `conflict` and never counts.

## By platform

| platform | ids | events | agree | unlinked | disagree | highly certain | conflict |
|---|---|---|---|---|---|---|---|
| dice | 31 | 271 | 271 | 0 | 0 | 17 | 0 |
| donyc | 91 | 1317 | 1315 | 1 | 1 | 57 | 1 |
| ebv | 42 | 43 | 0 | 43 | 0 | 0 | 0 |
| omr | 67 | 678 | 678 | 0 | 0 | 41 | 0 |
| ra | 11 | 18 | 1 | 17 | 0 | 0 | 0 |
| vs | 44 | 2713 | 2713 | 0 | 0 | 34 | 0 |

## Which signals carried this run's 1919 high-confidence matches

| signal | share of mapped events |
|---|---|
| name | 100.0% |
| location | 99.8% |
| platform | 98.9% |
| website | 68.4% |
| phone | 11.8% |
| ledger | 95.5% |

## Conflict ids (never used as a signal)

| id | venues | events |
|---|---|---|
| donyc:freddys-bar | 1 | 1 |
