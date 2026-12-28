# Event-source venue ids — accuracy ledger (2026-12-28)

Built only from high-confidence matches (mapped events). `agree`: the venue dataset already carries the id for the same venue; `unlinked`: the venue dataset doesn't carry it (confidence comes from matches alone); `disagree`: the venue dataset carries it for another venue. Tiers by distinct events: 1 single, 2 probable, 3 very likely, 4+ highly certain; an id seen with two venues is `conflict` and never counts.

## By platform

| platform | ids | events | agree | unlinked | disagree | highly certain | conflict |
|---|---|---|---|---|---|---|---|
| brooklynpaper_events | 11 | 20 | 0 | 20 | 0 | 1 | 0 |
| dice | 60 | 520 | 512 | 7 | 1 | 31 | 1 |
| donyc | 119 | 1979 | 1917 | 2 | 71 | 77 | 6 |
| ebv | 305 | 400 | 7 | 393 | 0 | 14 | 0 |
| omr | 86 | 880 | 876 | 1 | 3 | 52 | 2 |
| ra | 60 | 214 | 73 | 141 | 0 | 16 | 0 |
| vs | 109 | 5003 | 5003 | 0 | 0 | 88 | 0 |

## Which signals carried this run's 4460 high-confidence matches

| signal | share of mapped events |
|---|---|
| name | 100.0% |
| location | 99.9% |
| platform | 88.6% |
| website | 69.6% |
| phone | 21.8% |
| ledger | 85.7% |

## Conflict ids (never used as a signal)

| id | venues | events |
|---|---|---|
| dice:one-77-ryxyv | 1 | 1 |
| donyc:arlo-hotel-williamsburg | 1 | 1 |
| donyc:bar-bedford-at-moxy-williamsburg | 1 | 2 |
| donyc:freddys-bar | 1 | 1 |
| donyc:jazz-at-lincoln-center | 1 | 55 |
| donyc:lincoln-center | 1 | 1 |
| donyc:lincoln-center-presents | 2 | 24 |
| omr:issue-project-room | 1 | 2 |
| omr:lincoln-center-david-geffen-hall | 1 | 1 |
