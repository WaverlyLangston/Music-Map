# Event-source venue ids — accuracy ledger (2026-12-27)

Built only from high-confidence matches (mapped events). `agree`: the venue dataset already carries the id for the same venue; `unlinked`: the venue dataset doesn't carry it (confidence comes from matches alone); `disagree`: the venue dataset carries it for another venue. Tiers by distinct events: 1 single, 2 probable, 3 very likely, 4+ highly certain; an id seen with two venues is `conflict` and never counts.

## By platform

| platform | ids | events | agree | unlinked | disagree | highly certain | conflict |
|---|---|---|---|---|---|---|---|
| dice | 44 | 396 | 396 | 0 | 0 | 26 | 0 |
| donyc | 107 | 1687 | 1633 | 2 | 54 | 68 | 4 |
| ebv | 224 | 285 | 4 | 281 | 0 | 10 | 0 |
| omr | 79 | 775 | 773 | 1 | 1 | 48 | 1 |
| ra | 37 | 119 | 22 | 97 | 0 | 10 | 0 |
| vs | 92 | 4057 | 4057 | 0 | 0 | 73 | 0 |

## Which signals carried this run's 3162 high-confidence matches

| signal | share of mapped events |
|---|---|
| name | 100.0% |
| location | 99.9% |
| platform | 97.5% |
| website | 69.8% |
| phone | 9.7% |
| ledger | 98.4% |

## Conflict ids (never used as a signal)

| id | venues | events |
|---|---|---|
| donyc:freddys-bar | 1 | 1 |
| donyc:jazz-at-lincoln-center | 1 | 50 |
| donyc:lincoln-center | 1 | 1 |
| donyc:lincoln-center-presents | 2 | 24 |
| omr:lincoln-center-david-geffen-hall | 1 | 1 |
