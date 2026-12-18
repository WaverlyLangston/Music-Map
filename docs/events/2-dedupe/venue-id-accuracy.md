# Event-source venue ids — accuracy ledger (2026-12-18)

Built only from high-confidence matches (mapped events). `agree`: the venue dataset already carries the id for the same venue; `unlinked`: the venue dataset doesn't carry it (confidence comes from matches alone); `disagree`: the venue dataset carries it for another venue. Tiers by distinct events: 1 single, 2 probable, 3 very likely, 4+ highly certain; an id seen with two venues is `conflict` and never counts.

## By platform

| platform | ids | events | agree | unlinked | disagree | highly certain | conflict |
|---|---|---|---|---|---|---|---|
| dice | 32 | 276 | 276 | 0 | 0 | 18 | 0 |
| donyc | 94 | 1410 | 1358 | 1 | 51 | 57 | 2 |
| ebv | 192 | 225 | 1 | 224 | 0 | 5 | 0 |
| omr | 67 | 696 | 696 | 0 | 0 | 42 | 0 |
| ra | 12 | 20 | 1 | 19 | 0 | 1 | 0 |
| vs | 45 | 2955 | 2955 | 0 | 0 | 35 | 0 |

## Which signals carried this run's 2172 high-confidence matches

| signal | share of mapped events |
|---|---|
| name | 100.0% |
| location | 99.9% |
| platform | 98.5% |
| website | 66.0% |
| phone | 11.4% |
| ledger | 99.8% |

## Conflict ids (never used as a signal)

| id | venues | events |
|---|---|---|
| donyc:freddys-bar | 1 | 1 |
| donyc:jazz-at-lincoln-center | 1 | 50 |
