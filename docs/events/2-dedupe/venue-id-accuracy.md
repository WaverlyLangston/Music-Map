# Event-source venue ids — accuracy ledger (2026-12-28)

Built only from high-confidence matches (mapped events). `agree`: the venue dataset already carries the id for the same venue; `unlinked`: the venue dataset doesn't carry it (confidence comes from matches alone); `disagree`: the venue dataset carries it for another venue. Tiers by distinct events: 1 single, 2 probable, 3 very likely, 4+ highly certain; an id seen with two venues is `conflict` and never counts.

## By platform

| platform | ids | events | agree | unlinked | disagree | highly certain | conflict |
|---|---|---|---|---|---|---|---|
| brooklynpaper_events | 13 | 28 | 0 | 28 | 0 | 2 | 0 |
| dice | 61 | 523 | 515 | 7 | 1 | 31 | 1 |
| donyc | 120 | 2002 | 1956 | 2 | 71 | 78 | 6 |
| ebv | 308 | 410 | 9 | 401 | 0 | 15 | 0 |
| omr | 88 | 894 | 890 | 1 | 3 | 53 | 2 |
| ra | 60 | 216 | 75 | 141 | 0 | 16 | 0 |
| vs | 112 | 5142 | 5142 | 0 | 0 | 91 | 0 |

## Which signals carried this run's 4515 high-confidence matches

| signal | share of mapped events |
|---|---|
| name | 100.0% |
| location | 99.9% |
| platform | 89.4% |
| website | 68.9% |
| phone | 21.3% |
| ledger | 72.0% |

## Conflict ids (never used as a signal)

| id | venues | events |
|---|---|---|
| dice:one-77-ryxyv | 1 | 1 |
| donyc:arlo-hotel-williamsburg | 1 | 1 |
| donyc:bar-bedford-at-moxy-williamsburg | 1 | 2 |
| donyc:freddys-bar | 1 | 1 |
| donyc:jazz-at-lincoln-center | 2 | 55 |
| donyc:lincoln-center | 1 | 1 |
| donyc:lincoln-center-presents | 2 | 24 |
| omr:issue-project-room | 1 | 2 |
| omr:lincoln-center-david-geffen-hall | 1 | 1 |
