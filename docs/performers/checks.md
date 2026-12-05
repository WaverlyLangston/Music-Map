# Checks — rerunning every performer review, audit and test

All quality figures so far are **Claude's self-estimates** (Claude built, reviewed and audited). Unclear counts as
wrong. Wilson 95% intervals throughout. The vetting sheets are the only independent check.

## Stage 1 — confirmed performers
| Check | Command | Labels / output | Target (Dec result) |
|---|---|---|---|
| Every check per candidate | `python -m musicmap.performers.gate` | `work/gate.parquet` (`checks_json`, `failed_checks`), `performer_candidates`, `performer_evidence` | — |
| Claude reviews **every** proposal | `python -m musicmap.performers.review export <batch> [--size 60]` → packet in `work/` | `data/performers/review/performer_labels.csv` (performer_key, verdict correct/wrong/unsure, display_name, act_type, note, batch) | only `correct` admitted (93 reviewed, 88 admitted) |
| Claude reviews **every** event link | `python -m musicmap.performers.review events <batch>` | `data/performers/review/event_labels.csv` | — |
| Fresh audit (all if < 100) | `python -m musicmap.performers.audit sample <k> [n]` → `work/audit_<k>.txt` (raw page facts, no verdicts) | `data/performers/review/audit_<k>.csv` | performers ≥99.5% & LB ≥98% (100%, LB 95.8: n too small); anchors ≥99.5% (100% after fix); events ≥99% (100%) |
| Rates | `python -m musicmap.performers.audit rates <k>` | printed; copy to `docs/performers/1-identify/audit.md` | — |

If an audit misses a target: classify the errors, fix the rule (not the row), rebuild, audit a **fresh** sample.
Stop after 3 iterations.

## Stage 2 — ledger
No labelled check yet. After `python -m musicmap.performers.ledger`, compare counts with the last run
(`docs/performers/1-identify/methods.md`): sightings only grow, `entity_registry` keeps every old key, no `performer_id` changes:
```bash
python - <<'EOF'
import pandas as pd
r = pd.read_parquet("data/performers/ledger/entity_registry.parquet")
assert r.entity_key.is_unique and r.performer_id.is_unique, "ids must be one per entity, for life"
e = pd.read_parquet("data/performers/ledger/entities.parquet")
print(e.confidence_level.value_counts(), "\nnames split across ids:", (e.groupby("name_norm").performer_id.nunique() > 1).sum())
EOF
```

## Stage 3 — display values
| Check | How | Labels | Target (Dec result) |
|---|---|---|---|
| Unit tests | `pytest -q tests/test_performerdisplay.py` | — | pass (4) |
| Idempotence | run `python -m musicmap.performerdisplay.build` twice | `display_history` gains 0 rows on unchanged inputs | 0 |
| Claude reviews every performer | read each row (chosen name vs every own-media variant in `display_fields.alternatives`; every link's format) | `data/performerdisplay/review/display_labels.csv` (field `performer` with verdict `ok` / `hold`; `display_name` and `<site>_url` with correct / wrong / unclear) | names ≥99% (100/100), links ≥99% (196/197) |
| Flags first | `performer_display.flags`: `two_links:*`, `case_style_from_website_only`, `profile_name_differs:*`, `website_redirects_*`, `youtube_legacy_form`, `identity_unverified`, `bio_weak` | — | every flagged row reviewed |

## Waverly's vetting sheets
| Sheet | Rows | Columns to label |
|---|---|---|
| Performers https://claude.ai/artifact/VAAA3C6sKtrmwFgSbXWj4P | 88 | correct / wrong / unclear per performer |
| Display values https://claude.ai/artifact/MmHbs18JfzRWSvDnunV9gv | 115 (flagged first) | Name verdict, Links verdict, Notes |

**Reading labels back in:** in a chat with the Claude Docs connector, ask Claude to read the sheet (it keys rows by
`performer_id`), then append the verdicts to the review CSV of that stage with `reviewed_by = waverly`. Any `wrong`
becomes a rule fix and a rebuild; rates are then reported as person-checked. Waverly's labels outrank Claude's.

## Whole repo
`pytest tests/` (imports, collectors, scope rules, billing roles, time zones, performer display).
