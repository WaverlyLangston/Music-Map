# Event-source venue ids — accuracy ledger (2026-12-25)

Built only from high-confidence matches (mapped events). `agree`: the venue dataset already carries the id for the same venue; `unlinked`: the venue dataset doesn't carry it (confidence comes from matches alone); `disagree`: the venue dataset carries it for another venue. Tiers by distinct events: 1 single, 2 probable, 3 very likely, 4+ highly certain; an id seen with two venues is `conflict` and never counts.

## By platform

| platform | ids | events | agree | unlinked | disagree | highly certain | conflict |
|---|---|---|---|---|---|---|---|
| dice | 38 | 321 | 321 | 0 | 0 | 21 | 0 |
| donyc | 102 | 1518 | 1464 | 2 | 54 | 61 | 4 |
| ebv | 208 | 269 | 4 | 265 | 0 | 10 | 0 |
| omr | 72 | 714 | 712 | 1 | 1 | 43 | 1 |
| ra | 12 | 21 | 1 | 20 | 0 | 1 | 0 |
| vs | 91 | 3988 | 3988 | 0 | 0 | 68 | 0 |

## Which signals carried this run's 2878 high-confidence matches

| signal | share of mapped events |
|---|---|
| name | 100.0% |
| location | 99.9% |
| platform | 98.9% |
| website | 74.1% |
| phone | 9.8% |
| ledger | 98.9% |

## Conflict ids (never used as a signal)

| id | venues | events |
|---|---|---|
| donyc:freddys-bar | 1 | 1 |
| donyc:jazz-at-lincoln-center | 1 | 50 |
| donyc:lincoln-center | 1 | 1 |
| donyc:lincoln-center-presents | 2 | 4 |
| omr:lincoln-center-david-geffen-hall | 1 | 1 |
