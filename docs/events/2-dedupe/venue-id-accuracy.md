# Event-source venue ids — accuracy ledger (2026-12-16)

Built only from high-confidence matches (mapped events). `agree`: the venue dataset already carries the id for the same venue; `unlinked`: the venue dataset doesn't carry it (confidence comes from matches alone); `disagree`: the venue dataset carries it for another venue. Tiers by distinct events: 1 single, 2 probable, 3 very likely, 4+ highly certain; an id seen with two venues is `conflict` and never counts.

## By platform

| platform | ids | events | agree | unlinked | disagree | highly certain | conflict |
|---|---|---|---|---|---|---|---|
| dice | 32 | 276 | 276 | 0 | 0 | 18 | 0 |
| donyc | 92 | 1401 | 1349 | 1 | 51 | 57 | 2 |
| ebv | 192 | 222 | 0 | 222 | 0 | 5 | 0 |
| omr | 67 | 693 | 693 | 0 | 0 | 42 | 0 |
| ra | 12 | 20 | 1 | 19 | 0 | 1 | 0 |
| vs | 44 | 2908 | 2908 | 0 | 0 | 34 | 0 |

## Which signals carried this run's 2128 high-confidence matches

| signal | share of mapped events |
|---|---|
| name | 100.0% |
| location | 99.9% |
| platform | 97.2% |
| website | 66.2% |
| phone | 11.4% |
| ledger | 95.9% |

## Conflict ids (never used as a signal)

| id | venues | events |
|---|---|---|
| donyc:freddys-bar | 1 | 1 |
| donyc:jazz-at-lincoln-center | 1 | 50 |
