# Event-source venue ids — accuracy ledger (2027-01-01)

Built only from high-confidence matches (mapped events). `agree`: the venue dataset already carries the id for the same venue; `unlinked`: the venue dataset doesn't carry it (confidence comes from matches alone); `disagree`: the venue dataset carries it for another venue. Tiers by distinct events: 1 single, 2 probable, 3 very likely, 4+ highly certain; an id seen with two venues is `conflict` and never counts.

## By platform

| platform | ids | events | agree | unlinked | disagree | highly certain | conflict |
|---|---|---|---|---|---|---|---|
| brooklynpaper_events | 15 | 32 | 0 | 32 | 0 | 2 | 0 |
| dice | 68 | 615 | 605 | 9 | 1 | 34 | 1 |
| donyc | 123 | 2149 | 2099 | 2 | 80 | 83 | 8 |
| ebv | 398 | 529 | 34 | 495 | 0 | 15 | 0 |
| omr | 91 | 938 | 934 | 1 | 3 | 54 | 2 |
| ra | 70 | 316 | 149 | 167 | 0 | 22 | 0 |
| vs | 123 | 5932 | 5932 | 0 | 0 | 102 | 0 |

## Which signals carried this run's 5193 high-confidence matches

| signal | share of mapped events |
|---|---|
| name | 100.0% |
| location | 99.9% |
| platform | 91.1% |
| website | 69.0% |
| phone | 18.4% |
| ledger | 85.0% |

## Conflict ids (never used as a signal)

| id | venues | events |
|---|---|---|
| dice:one-77-ryxyv | 1 | 1 |
| donyc:arlo-hotel-williamsburg | 1 | 1 |
| donyc:bar-bedford-at-moxy-williamsburg | 1 | 2 |
| donyc:freddys-bar | 1 | 1 |
| donyc:jazz-at-lincoln-center | 2 | 58 |
| donyc:lincoln-center | 1 | 1 |
| donyc:lincoln-center-presents | 2 | 25 |
| donyc:smalls-jazz-club | 2 | 150 |
| donyc:tba-not-the-venue | 1 | 1 |
| omr:issue-project-room | 1 | 2 |
| omr:lincoln-center-david-geffen-hall | 1 | 1 |
