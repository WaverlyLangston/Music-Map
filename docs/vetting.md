# Vetting workflow

1. `python -m musicmap vet` draws ~50 rows per kind (venue_match, event, artist_link), stratified by confidence
   band, into `data/vetting/roundN_<kind>.csv`. Items already in the gold set are never redrawn.
2. The rows go to a shared Claude Sheet (round 1: https://claude.ai/artifact/8gBrUtszj8dhnSX3AvyJek).
   Label columns are dropdowns: correct / wrong / unsure.
3. Labels are read back from the Sheet into `data/vetting/roundN_<kind>_labeled.csv` and appended to
   `data/vetting/gold.parquet` with `musicmap.vetting.ingest(path, kind)`.
4. Every item has a fixed `split` from a hash of its key: **tune** (70%) for adjusting thresholds and rules,
   **holdout** (30%) for reported accuracy only (`docs/metrics.md`, "Labeled accuracy").
