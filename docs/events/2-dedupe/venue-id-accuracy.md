# Event-source venue ids — accuracy ledger (2026-12-08)

Built only from high-confidence matches (mapped events). `agree`: the venue dataset already carries the id for the same venue; `unlinked`: the venue dataset doesn't carry it (confidence comes from matches alone); `disagree`: the venue dataset carries it for another venue. Tiers by distinct events: 1 single, 2 probable, 3 very likely, 4+ highly certain; an id seen with two venues is `conflict` and never counts.

## By platform

| platform | ids | events | agree | unlinked | disagree | highly certain | conflict |
|---|---|---|---|---|---|---|---|
| dice | 24 | 141 | 141 | 0 | 0 | 14 | 0 |
| donyc | 77 | 658 | 658 | 0 | 0 | 45 | 0 |
| ebv | 39 | 40 | 0 | 40 | 0 | 0 | 0 |
| omr | 56 | 316 | 316 | 0 | 0 | 31 | 0 |
| ra | 4 | 6 | 1 | 5 | 0 | 0 | 0 |
| vs | 20 | 679 | 679 | 0 | 0 | 19 | 0 |

## Which signals carried this run's 1426 high-confidence matches

| signal | share of mapped events |
|---|---|
| name | 100.0% |
| location | 99.9% |
| platform | 79.5% |
| website | 67.1% |
| phone | 47.9% |
| ledger | 57.9% |
