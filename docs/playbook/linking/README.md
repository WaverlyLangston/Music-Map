# Linking playbook — events → venues → map points

Fourth pipeline. Reads the event and venue pipelines' outputs (never writes them) and gives each displayable
performance one venue and that venue's display pin, or a place on the review list with the reason.

| Stage | File | Code | Data | Docs |
|---|---|---|---|---|
| 1 link | [01-link.md](01-link.md) | `musicmap/linking/` (`prep`, `match`, `outputs`, `checkmap`) | `data/linking/` | `docs/linking/` |
| 1a end-of-stage checks (run inside `outputs`) | [01-link.md](01-link.md#end-of-stage-add-ons) | `closedcheck`, `ledgers` | `data/linking/closed_venue_review.parquet`, `data/linking/ledger/` | `closed_venue_review.md`, `id_accuracy.md` |

Prompt (verbatim): [prompts/event-venue-linking-prompt.md](prompts/event-venue-linking-prompt.md).
Lessons: [lessons-learned.md](lessons-learned.md). Choices for Waverly: [open-decisions.md](open-decisions.md).

## Run order

Needs the venue pipeline (dedupe + display + `venuefix`) and the event pipeline (collect + `ticketvenue` + dedupe +
display) done for the month.

```bash
pip install -r requirements.txt geopandas
scripts/run_linking.sh            # prep (~1 min) → match (~2.5 min) → outputs → check-map data
python -m pytest -q tests         # includes tests/test_norm_address.py
```

- `prep` rebuilds the dedupe prep with the fixed address normaliser into `data/linking/work/` (gitignored, ~180 MB).
- `match` reads `data/linking/thresholds.json` and `venue_link_ledger.parquet` (only entries from earlier days count).
- `outputs` writes the map points, review list, pair decisions, ledger (merged with the old one: rejections kept,
  first_seen kept) and `linking.duckdb` (views `map_points`, `unmatched_review`, `flagged_points`).
- Check map: `data/linking/checkmap/index.html` + `data.json` + `zcta.json`; republish to the check-map artifact.
- No fetching. If verification fetching is added later, it goes in Actions like the other stages.

## December 2026 result

Second pass (current): 1,332 performances → **1,168 mapped (87.7%)**, 164 on the review list, after fixing DoNYC's
SmallsLIVE umbrella label and 17 venue corrections. The first pass (1,074 mapped) had 49 wrong points at Smalls that
its audit missed; re-scored, its audit was 94.2% (LB 91.0%). The same sample now: 307/307. Details:
[`docs/linking/METHODS.md`](../../linking/METHODS.md), [`audit.md`](../../linking/audit.md).
