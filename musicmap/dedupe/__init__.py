"""Venue deduplication of the citywide collection (data/collect -> data/dedupe).

Stages (python -m musicmap.dedupe <stage> ...):
  prep     roles + normalization                -> data/dedupe/work/recs.parquet
  keys     deterministic links + shared-key guard -> work/key_edges.parquet
  splink   blocking + Fellegi-Sunter (EM)        -> work/splink_pairs.parquet
  pairs    rules on top of splink + keys         -> work/pairs.parquet (decision per pair)
  cluster  constrained greedy clustering, attach evidence, merge -> data/dedupe/*.parquet
  audit    sampling helpers for the self-audit
  db       rebuild data/dedupe/dedupe.duckdb
Inputs in data/collect/ are never modified.
"""
