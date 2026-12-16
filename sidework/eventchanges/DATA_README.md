# eventchanges data

Written by the `eventchanges` workflow (code and method: `sidework/eventchanges/` on main). Do not edit by hand;
the monitor appends to these files and keeps its place in `state.json`.

- `SUMMARY.md`: counts by change type, by days before the show, by venue or source; flagged rows left out.
- `changes/<YYYY-MM>.csv`: one row per change seen (`detected_at` month).
- `comparisons.csv`: one row per pair of runs compared, with the listing counts used as denominators.
- `summary_counts.csv`: unflagged counts by stream, venue or source, and change type.
- `state.json`: the last run processed per venue or source, and the main commit it was read from.

To start over, delete this branch; the next run rebuilds it, replaying the venue-site history stored on main.
