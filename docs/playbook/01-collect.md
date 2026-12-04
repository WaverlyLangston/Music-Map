# Moved — where the playbook files are now

On 2026-12-04 the playbooks were reorganised into one folder per pipeline. This file used to be the venue
collection stage; it now only says where everything went. Build prompts and chats written before that date cite the
old paths below.

## Venue playbook → `docs/playbook/venues/`
| Old path | New path |
|---|---|
| `docs/playbook/README.md` (venue playbook) | [venues/README.md](venues/README.md) (`docs/playbook/README.md` is now the index of all three playbooks) |
| `docs/playbook/01-collect.md` | [venues/01-collect.md](venues/01-collect.md) |
| `docs/playbook/02-dedupe.md` | [venues/02-dedupe.md](venues/02-dedupe.md) |
| `docs/playbook/03-display.md` | [venues/03-display.md](venues/03-display.md) |
| `docs/playbook/lessons-learned.md` | [venues/lessons-learned.md](venues/lessons-learned.md) |
| `docs/playbook/open-decisions.md` | [venues/open-decisions.md](venues/open-decisions.md) |
| `docs/playbook/pilot-appendix.md` | [venues/pilot-appendix.md](venues/pilot-appendix.md) |
| `docs/playbook/prompts/` (venue prompts + planning messages) | [venues/prompts/](venues/prompts/README.md) |

## Event playbook — unchanged at `docs/playbook/events/`, except the performer stages
| Old path | New path |
|---|---|
| `docs/playbook/events/04-performers.md` | [performers/01-identify.md](performers/01-identify.md), [performers/02-consolidate.md](performers/02-consolidate.md) (the old file is now a pointer) |
| `docs/playbook/events/05-performer-display.md` | [performers/03-display.md](performers/03-display.md) |
| `docs/playbook/events/prompts/04-performer-dataset-prompt.md` | [performers/prompts/01-performer-dataset-prompt.md](performers/prompts/01-performer-dataset-prompt.md) |
| `docs/playbook/events/prompts/05-performer-display-prompt.md` | [performers/prompts/03-performer-display-prompt.md](performers/prompts/03-performer-display-prompt.md) |
| Performer sections of `events/lessons-learned.md` and `events/open-decisions.md` | [performers/lessons-learned.md](performers/lessons-learned.md), [performers/open-decisions.md](performers/open-decisions.md) |

## New: performer playbook → `docs/playbook/performers/`
[performers/README.md](performers/README.md), plus [performers/checks.md](performers/checks.md) (every review, audit and
test command).

## Data
| Old path | New path |
|---|---|
| `data/performers/display/` (performer display values) | `data/performerdisplay/` (outputs identical after the move) |

Code paths are unchanged (`musicmap/performers/`, `musicmap/performerdisplay/`).
