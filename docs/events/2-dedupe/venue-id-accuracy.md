# Event-source venue ids — accuracy ledger (2026-12-31)

Built only from high-confidence matches (mapped events). `agree`: the venue dataset already carries the id for the same venue; `unlinked`: the venue dataset doesn't carry it (confidence comes from matches alone); `disagree`: the venue dataset carries it for another venue. Tiers by distinct events: 1 single, 2 probable, 3 very likely, 4+ highly certain; an id seen with two venues is `conflict` and never counts.

## By platform

| platform | ids | events | agree | unlinked | disagree | highly certain | conflict |
|---|---|---|---|---|---|---|---|
| brooklynpaper_events | 13 | 30 | 0 | 30 | 0 | 2 | 0 |
| dice | 61 | 540 | 531 | 8 | 1 | 32 | 1 |
| donyc | 120 | 2037 | 1989 | 2 | 73 | 80 | 6 |
| ebv | 326 | 449 | 27 | 422 | 0 | 15 | 0 |
| omr | 89 | 904 | 900 | 1 | 3 | 53 | 2 |
| ra | 60 | 222 | 78 | 144 | 0 | 17 | 0 |
| vs | 123 | 5537 | 5537 | 0 | 0 | 99 | 0 |

## Which signals carried this run's 4898 high-confidence matches

| signal | share of mapped events |
|---|---|
| name | 100.0% |
| location | 99.9% |
| platform | 89.7% |
| website | 69.2% |
| phone | 19.8% |
| ledger | 77.8% |

## Conflict ids (never used as a signal)

| id | venues | events |
|---|---|---|
| dice:one-77-ryxyv | 1 | 1 |
| donyc:arlo-hotel-williamsburg | 1 | 1 |
| donyc:bar-bedford-at-moxy-williamsburg | 1 | 2 |
| donyc:freddys-bar | 1 | 1 |
| donyc:jazz-at-lincoln-center | 2 | 57 |
| donyc:lincoln-center | 1 | 1 |
| donyc:lincoln-center-presents | 2 | 25 |
| omr:issue-project-room | 1 | 2 |
| omr:lincoln-center-david-geffen-hall | 1 | 1 |
