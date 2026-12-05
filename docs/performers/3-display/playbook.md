# Stage 3 — Performer display values

Build prompt: [prompts/03-performer-display-prompt.md](../prompts/03-performer-display-prompt.md) (Project doc
`claude/performer-display-prompt.md`). Methods, audit and log: [methods.md](methods.md), [audit.md](audit.md), [log.md](log.md).

## What it makes
For every performer that is **confirmed** or **highly certain** in the performer ledger: the name as the performer
styles it on their own media, exactly one canonical link per site, best / second bio pointers and every identifier
(`data/performerdisplay/`). The app reads the DuckDB view `performer_card`.

## Run order
```bash
python -m musicmap.performerdisplay.build        # after every stage 1 / 2 update; ~3 s, no fetching
python -m pytest -q tests/test_performerdisplay.py
# review: every performer with a flag, plus a pass over all names and links -> data/performerdisplay/review/display_labels.csv (checks.md)
```
A rerun recomputes every candidate and merges with the stored values: a better value (e.g. a newly verified Spotify
profile with the performer's own styling) replaces the old one, which goes to `display_history.parquet` with the
reason; values whose inputs vanished stay, marked `stale`. `performer_id` never changes.

## Decisions and why
- **Own media first; votes per profile; ties → listings → profile type.** Websites add design caps and furniture
  ("Official Site", "| Saxophonist"), streaming / Bandcamp / YouTube names are deliberate profile names.
- **All caps / lowercase only from a name field**, never from an `<h1>` heading; when it is a website's only form it is
  kept but flagged (Waverly's rule allows it).
- **Highly certain needs a page that names the performer** before any link is shown; with none the performer is held
  (`display_ok = false`). All highly-certain performers came from DoNYC alone and some links were another act's.
- **Same profile ≠ two links:** YouTube pages carry their own channel ID, so `/user/`, `/c/`, `@handle` and
  `/channel/` links are compared by channel.
- **Blank beats a guess:** two different profiles on a site, a dead or parked site, or a redirect to a domain without
  the performer's name → blank + flag.

## Results (December 2026, self-estimated)
115 performers → 100 on the card (88 confirmed + 12 highly certain). Names: 100/100 correct (84 high, 16 medium
confidence); 3 differ from the performer dataset. Links: 197 (website 99, YouTube 60, Bandcamp 35, Spotify 3),
196/197 correct (one legacy YouTube URL unclear); 1 site blank for two links. Vetting sheet:
https://claude.ai/artifact/MmHbs18JfzRWSvDnunV9gv.
