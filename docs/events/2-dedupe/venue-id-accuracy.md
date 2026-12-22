# Event-source venue ids — accuracy ledger (2026-12-21)

Built only from high-confidence matches (mapped events). `agree`: the venue dataset already carries the id for the same venue; `unlinked`: the venue dataset doesn't carry it (confidence comes from matches alone); `disagree`: the venue dataset carries it for another venue. Tiers by distinct events: 1 single, 2 probable, 3 very likely, 4+ highly certain; an id seen with two venues is `conflict` and never counts.

## By platform

| platform | ids | events | agree | unlinked | disagree | highly certain | conflict |
|---|---|---|---|---|---|---|---|
| dice | 33 | 289 | 289 | 0 | 0 | 18 | 0 |
| donyc | 97 | 1472 | 1420 | 1 | 51 | 59 | 2 |
| ebv | 205 | 264 | 2 | 262 | 0 | 10 | 0 |
| omr | 68 | 701 | 701 | 0 | 0 | 42 | 0 |
| ra | 12 | 20 | 1 | 19 | 0 | 1 | 0 |
| vs | 63 | 3495 | 3495 | 0 | 0 | 46 | 0 |

## Which signals carried this run's 2591 high-confidence matches

| signal | share of mapped events |
|---|---|
| name | 100.0% |
| location | 99.9% |
| platform | 98.6% |
| website | 72.5% |
| phone | 10.5% |
| ledger | 89.3% |

## Conflict ids (never used as a signal)

| id | venues | events |
|---|---|---|
| donyc:freddys-bar | 1 | 1 |
| donyc:jazz-at-lincoln-center | 1 | 50 |
