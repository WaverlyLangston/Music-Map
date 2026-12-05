# Linking — events → venues → map points (the final dataset)

Reads the venue, event and performer pipelines' outputs (never writes them) and gives each displayable performance
one confirmed venue and that venue's display pin, or a place on a review list with the reason. The result is the
dataset the map will read. Run instructions for all pipelines: [top README](../../README.md#how-to-run).

| Read | For |
|---|---|
| [playbook.md](playbook.md) | Decisions and why, results, the end-of-stage add-ons |
| [methods.md](methods.md) · [audit.md](audit.md) · [log.md](log.md) | Full method, the audit, the three-list log |
| [review-unmatched.md](review-unmatched.md) · [closed-venue-review.md](closed-venue-review.md) | Generated review lists |
| [lessons-learned.md](lessons-learned.md) · [open-decisions.md](open-decisions.md) · [prompts/](prompts/event-venue-linking-prompt.md) | Next time; choices for Waverly; the build prompt (verbatim) |

## What it does
- **Link:** every displayable performance (festival and series parents excluded) gets candidate venues from shared
  keys and a 250 m ring; a link needs ≥ 2 independent signals, an eligible venue (music candidate; name, address and
  pin shown; not possibly closed), a 2.0-point margin, agreeing event sources and the venue's shown name (or a
  confirmed room/alias). Everything else goes to `review_unmatched` with its most likely venue.
- **Closed-venue review:** confident events matching only a venue marked closed are listed for a person to check
  (`docs/linking/closed-venue-review.md`); the outcome goes in `data/curated/venues.csv` (`set_status`).
- **Rooms and aliases** (`data/linking/ledger/venue_relations.parquet`): names under which confident events are placed
  at a confirmed venue; 1–4 tiers by distinct events, confirmed at 4+ events from 2+ sources; Waverly's additions and
  rejections in `data/curated/aliases.csv` win. Confirmed names count as the venue's names in the next run. The map
  shows the venue only, never the room.
- **Event-site venue ids:** updated here (only linking knows which events matched with high confidence) but stored
  with the event pipeline: `data/eventdedupe/venue_id_ledger/`.
- **Final dataset:** `data/linking/event_points.parquet` (GeoParquet) + `.geojson`, DuckDB view `map_points`, with
  trusted performers' cards. Then `python -m musicmap.core` writes the high-confidence datasets (`data/core/`) and
  `python -m musicmap.sources` the master source list.

## Run
```bash
pip install -r requirements.txt geopandas
bash scripts/run_linking.sh     # ~4 min, local, no fetching: venuefix → prep → match → outputs → check map → core → sources
```
Ledger entries from the same day never count as evidence for that day's run. Check map:
`data/linking/checkmap/index.html` (+ `data.json`, `zcta.json`); republish to the check-map artifact after a run.

## December 2026 result
1,332 displayable performances → **1,161 mapped** on 148 venues, 150 on the review list, 21 on the closed-venue
review. Audit (self-estimated): right venue 307/307 after the SmallsLIVE fix (LB 98.8%); the first pass had looked
like 99.35% but was 94.2% once ticket pages showed 49 Jazzcultural/Mezzrow shows pinned at Smalls.
