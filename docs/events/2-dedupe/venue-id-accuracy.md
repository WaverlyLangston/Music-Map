# Event-source venue ids — accuracy ledger (2026-12-23)

Built only from high-confidence matches (mapped events). `agree`: the venue dataset already carries the id for the same venue; `unlinked`: the venue dataset doesn't carry it (confidence comes from matches alone); `disagree`: the venue dataset carries it for another venue. Tiers by distinct events: 1 single, 2 probable, 3 very likely, 4+ highly certain; an id seen with two venues is `conflict` and never counts.

## By platform

| platform | ids | events | agree | unlinked | disagree | highly certain | conflict |
|---|---|---|---|---|---|---|---|
| dice | 37 | 300 | 300 | 0 | 0 | 19 | 0 |
| donyc | 100 | 1478 | 1424 | 2 | 52 | 59 | 3 |
| ebv | 207 | 267 | 3 | 264 | 0 | 10 | 0 |
| omr | 70 | 703 | 701 | 1 | 1 | 42 | 1 |
| ra | 12 | 20 | 1 | 19 | 0 | 1 | 0 |
| vs | 71 | 3550 | 3550 | 0 | 0 | 48 | 0 |

## Which signals carried this run's 2634 high-confidence matches

| signal | share of mapped events |
|---|---|
| name | 100.0% |
| location | 99.9% |
| platform | 98.6% |
| website | 72.7% |
| phone | 10.3% |
| ledger | 98.8% |

## Conflict ids (never used as a signal)

| id | venues | events |
|---|---|---|
| donyc:freddys-bar | 1 | 1 |
| donyc:jazz-at-lincoln-center | 1 | 50 |
| donyc:lincoln-center | 1 | 1 |
| omr:lincoln-center-david-geffen-hall | 1 | 1 |
