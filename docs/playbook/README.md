# Music Map playbooks — index

Three pipelines, each with its own playbook (run order, commands, sources, decisions and reasoning, results, the
original prompts verbatim, lessons learned, open decisions). Start at the one you need.

| Pipeline | Playbook | Stages | Code | Data | Docs per stage |
|---|---|---|---|---|---|
| **Venues** | [venues/](venues/README.md) | 1 collect · 2 dedupe · 3 display | `musicmap/collect`, `dedupe`, `display` | `data/collect`, `dedupe`, `display` | `docs/collect`, `dedupe`, `display` |
| **Events** | [events/](events/README.md) | 1 collect · 2 dedupe · 3 display + map fit | `musicmap/events`, `eventdedupe`, `eventdisplay`, `eventscope.py` | `data/events`, `eventdedupe`, `eventdisplay` | `docs/events`, `eventdedupe`, `eventdisplay` |
| **Performers** | [performers/](performers/README.md) | 1 identify · 2 consolidate (ledger) · 3 display | `musicmap/performers`, `performerdisplay` | `data/performers` (+ `ledger/`), `performerdisplay` | `docs/performers`, `performerdisplay` |

```
VENUES      collect -> dedupe -> display                                   (venue linkage of events: not built yet)
EVENTS      collect -> dedupe -> display + map fit  ->  1,332 displayable events
PERFORMERS                                   reads  ->  identify -> consolidate -> display  ->  performer cards
```

- Same pattern everywhere: one sighting per source → one row per real thing (venue, event, performer) with every
  value and its provenance → the best value per field, shown only when confident. Each stage reads earlier stages and
  writes only its own `musicmap/<stage>/`, `data/<stage>/`, `docs/<stage>/`.
- Fetching runs in GitHub Actions (`.github/workflows/<stage>.yml`, triggered by the first line of
  `triggers/<stage>.txt` or `scripts/run_<stage>.sh`); everything else runs locally. Environment notes:
  [venues/README.md](venues/README.md#environment-facts-that-shape-everything).
- What counts as a music event: [events/music-scope.md](events/music-scope.md).
- Performer data improves event listings only where the match is certain and the information is better
  ([performers/open-decisions.md](performers/open-decisions.md)); otherwise events show what the event pipeline selected.

**Moved on 2026-12-04:** the venue playbook files that used to sit here (`01-collect.md`, `02-dedupe.md`,
`03-display.md`, `lessons-learned.md`, `open-decisions.md`, `pilot-appendix.md`, `prompts/`, and this README's old
content) are now in [venues/](venues/README.md); see [01-collect.md](01-collect.md) for the full map. Prompts written
before then cite the old paths.
