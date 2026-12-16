# Event-source venue ids — accuracy ledger (2026-12-16)

Built only from high-confidence matches (mapped events). `agree`: the venue dataset already carries the id for the same venue; `unlinked`: the venue dataset doesn't carry it (confidence comes from matches alone); `disagree`: the venue dataset carries it for another venue. Tiers by distinct events: 1 single, 2 probable, 3 very likely, 4+ highly certain; an id seen with two venues is `conflict` and never counts.

## By platform

| platform | ids | events | agree | unlinked | disagree | highly certain | conflict |
|---|---|---|---|---|---|---|---|
| dice | 31 | 273 | 273 | 0 | 0 | 17 | 0 |
| donyc | 91 | 1333 | 1331 | 1 | 1 | 57 | 1 |
| ebv | 191 | 220 | 0 | 220 | 0 | 5 | 0 |
| omr | 67 | 682 | 682 | 0 | 0 | 41 | 0 |
| ra | 12 | 19 | 1 | 18 | 0 | 0 | 0 |
| vs | 44 | 2848 | 2848 | 0 | 0 | 34 | 0 |

## Which signals carried this run's 2049 high-confidence matches

| signal | share of mapped events |
|---|---|
| name | 100.0% |
| location | 99.9% |
| platform | 97.1% |
| website | 67.8% |
| phone | 11.5% |
| ledger | 93.8% |

## Conflict ids (never used as a signal)

| id | venues | events |
|---|---|---|
| donyc:freddys-bar | 1 | 1 |
