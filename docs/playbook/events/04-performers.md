# Performers — moved

The performer stages (formerly event stages 4 and 5) have their own playbook since 2026-12-04:
[../performers/README.md](../performers/README.md).

| Was | Now |
|---|---|
| `docs/playbook/events/04-performers.md` | [../performers/01-identify.md](../performers/01-identify.md) and [../performers/02-consolidate.md](../performers/02-consolidate.md) (ledger) |
| `docs/playbook/events/05-performer-display.md` | [../performers/03-display.md](../performers/03-display.md) |
| `docs/playbook/events/prompts/04-performer-dataset-prompt.md` | [../performers/prompts/01-performer-dataset-prompt.md](../performers/prompts/01-performer-dataset-prompt.md) |
| `docs/playbook/events/prompts/05-performer-display-prompt.md` | [../performers/prompts/03-performer-display-prompt.md](../performers/prompts/03-performer-display-prompt.md) |
| `data/performers/display/` | `data/performerdisplay/` |

The performer pipeline runs after this playbook's display stage and reads its outputs without changing them.
