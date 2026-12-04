# Event-source venue ids — accuracy ledger (2026-12-04)

Built only from high-confidence matches (mapped events). `agree`: the venue dataset already carries the id for the same venue; `unlinked`: the venue dataset doesn't carry it (confidence comes from matches alone); `disagree`: the venue dataset carries it for another venue. Tiers by distinct events: 1 single, 2 probable, 3 very likely, 4+ highly certain; an id seen with two venues is `conflict` and never counts.

## By platform

| platform | ids | events | agree | unlinked | disagree | highly certain | conflict |
|---|---|---|---|---|---|---|---|
| dice | 24 | 139 | 139 | 0 | 0 | 13 | 0 |
| donyc | 77 | 523 | 523 | 0 | 0 | 41 | 0 |
| ebv | 39 | 39 | 0 | 39 | 0 | 0 | 0 |
| omr | 56 | 307 | 307 | 0 | 0 | 30 | 0 |
| ra | 4 | 6 | 1 | 5 | 0 | 0 | 0 |

## Which signals carried this run's 1161 high-confidence matches

| signal | share of mapped events |
|---|---|
| name | 100.0% |
| location | 99.8% |
| platform | 52.6% |
| website | 58.1% |
| phone | 51.9% |
| ledger | 0.0% |
