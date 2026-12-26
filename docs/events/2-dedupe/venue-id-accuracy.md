# Event-source venue ids — accuracy ledger (2026-12-26)

Built only from high-confidence matches (mapped events). `agree`: the venue dataset already carries the id for the same venue; `unlinked`: the venue dataset doesn't carry it (confidence comes from matches alone); `disagree`: the venue dataset carries it for another venue. Tiers by distinct events: 1 single, 2 probable, 3 very likely, 4+ highly certain; an id seen with two venues is `conflict` and never counts.

## By platform

| platform | ids | events | agree | unlinked | disagree | highly certain | conflict |
|---|---|---|---|---|---|---|---|
| dice | 40 | 338 | 338 | 0 | 0 | 21 | 0 |
| donyc | 105 | 1621 | 1567 | 2 | 54 | 64 | 4 |
| ebv | 208 | 269 | 4 | 265 | 0 | 10 | 0 |
| omr | 76 | 750 | 748 | 1 | 1 | 46 | 1 |
| ra | 12 | 21 | 1 | 20 | 0 | 1 | 0 |
| vs | 92 | 4004 | 4004 | 0 | 0 | 68 | 0 |

## Which signals carried this run's 3044 high-confidence matches

| signal | share of mapped events |
|---|---|
| name | 100.0% |
| location | 99.9% |
| platform | 97.9% |
| website | 70.6% |
| phone | 9.7% |
| ledger | 97.5% |

## Conflict ids (never used as a signal)

| id | venues | events |
|---|---|---|
| donyc:freddys-bar | 1 | 1 |
| donyc:jazz-at-lincoln-center | 1 | 50 |
| donyc:lincoln-center | 1 | 1 |
| donyc:lincoln-center-presents | 2 | 24 |
| omr:lincoln-center-david-geffen-hall | 1 | 1 |
