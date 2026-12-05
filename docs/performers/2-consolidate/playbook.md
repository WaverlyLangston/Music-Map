# Stage 2 — Consolidate: name–link ledger and performer entities

No separate prompt: this stage came from Waverly's messages during the performer-dataset run (verbatim in
[prompts/README.md](../prompts/README.md#consolidation--chat-performer-dataset-build-2026-12-03-during-the-run)). Code
`musicmap/performers/ledger.py`; methods in [../1-identify/methods.md](../1-identify/methods.md#namelink-ledger-waverly-2026-12-03).

This is the performer pipeline's "dedupe": many sightings of a performer across sources, events and runs are folded
into one **entity** with one `performer_id` for life. Stage 1 is strict and small; the ledger is the wider memory it
grows from.

## What it makes (`data/performers/ledger/`)
| File | Rows (Dec) | What |
|---|---|---|
| `link_observations.parquet` | 10,433 | every sighting of a name with a link (own site / streaming = anchor; platform IDs = supporting): source, family, event, name quality, run. **Append-only across runs** |
| `name_link_pairs.parquet` | 6,286 | per (name, link): events, sources, families, runs, name on the fetched page, conflicts, independent sightings, confidence |
| `entities.parquet` | 805 | one row per performer entity (normalised name + own website / streaming link): `performer_id`, `confirmed`, `confidence_level`, every platform ID, genres |
| `entity_registry.parquet` | 805 | entity key → `performer_id`, append-only: ids never change |

## Rules (Waverly, 2026-12-03)
- **Signals:** performer names and their own website / streaming links. Labels, agents and members are not used.
- **Independent sightings** = distinct (event, source family) pairs in which the same name carries the same link. A
  source relisting one show counts once; another event or another family adds one.
- **Confidence:** 1 single · 2 probable · 3 very likely · 4+ highly certain.
- **One id for life.** `confirmed` (passed stage 1 and Claude's review) and `confidence_level` are fields;
  `performers.parquet` is the confirmed, compiled view of the same ids. No second id system.
- **Highly certain** entities link events by the same name + the same link (settled 2026-12-03); they are shown only
  after stage 3 finds a page that names them.
- **Keep every platform's performer ID** (DoNYC, Songkick, Dice, RA, JamBase) to borrow their dedupe — supporting only,
  because the event dedupe's performer keys partly join on names.
- **Genres whenever available:** `genres_performer` (Songkick artist genres, 124 entities) and `genres_event` (the
  events they play, 436; weaker). Not displayed yet.

## Run
```bash
python -m musicmap.performers.ledger      # after stage 1's build; appends this run's sightings, recomputes the rest
```

## Results (December 2026)
805 entities: single 654, probable 89, very likely 32, highly certain 30 (27 not confirmed). Platform IDs: DoNYC 735,
Songkick 315, Dice 91, RA 58, JamBase 19.

## Known gaps
- **Same performer, two entities.** An entity is a name plus *one* link, and confirmed performers are the only ones
  whose links are joined. For 7 names the website entity and the Spotify entity carry different ids (e.g. Sam Quealy:
  `samquealy.com` vs a Spotify artist; Slauson Malone 1: Bandcamp vs Spotify). Next step: join entities of one name
  whose links are tied by reciprocity or a shared platform ID, keep the older id, and record the other in a
  **redirect table** (old id → surviving id) so nothing that used the old id breaks. Documented only (Waverly,
  2026-12-04); see [open-decisions.md](../open-decisions.md).
- **Highly certain ≠ verified.** All 30 highly-certain entities came from one family (DoNYC repeat listings); several
  links were another act's site. Two families should count for more than many events from one family.
- Variants and members are not related ("X" vs "X Trio" are separate entities).
