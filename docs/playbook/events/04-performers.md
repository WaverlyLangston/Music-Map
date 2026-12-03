# Stage 4 — Performer dataset

Build prompt: [prompts/04-performer-dataset-prompt.md](prompts/04-performer-dataset-prompt.md) (Project doc
`claude/performer-dataset-prompt.md`). Methods, audit, LOG and source families: [../../performers/](../../performers/).

## What it makes
- **Confirmed performers** (`data/performers/performers.parquet` + names, links, events, descriptions, evidence,
  candidates, registry): strict, every one reviewed by Claude. December: **88 performers**, 190 identity links,
  111 links to displayable events, bio pointers for 78.
- **Name–link ledger** (`data/performers/ledger/`): every observed (performer name, website / streaming / platform link)
  pairing with source, family, event and run; a pair summary with counts, fetch facts, conflicts and a provisional
  score. This is the memory later runs build confidence from (Waverly, 2026-12-03): the same name with the same link,
  seen again from independent sources, raises confidence; promotion to `performers` still needs the strict rule.

## Run order
```bash
python -m musicmap.performers.targets && python -m musicmap.performers.families
scripts/run_performers.sh "fetch+bioscore mb" --wait     # Actions ~1.5 h; then "mbretry" until name searches finish
git pull
python -m musicmap.performers.gate                        # checks -> proposals / candidates
python -m musicmap.performers.review export <batch>       # Claude reviews each proposal -> review/performer_labels.csv
python -m musicmap.performers.build                       # output tables, registry, DuckDB views
python -m musicmap.performers.ledger                      # name–link ledger (append per run)
python -m musicmap.performers.audit sample <k> ; python -m musicmap.performers.audit rates <k>
```

## Decisions and why
- Identity links come almost only from DoNYC artist socials and Eventbrite performer URLs; Dice / Songkick / JamBase
  artist pages list no artist links, so admission is by **reciprocity**: the source-attached site and a profile it
  links to (YouTube channel, Bandcamp) link back to each other and both show the name.
- One-way links (site → Spotify / Instagram) are **not** reciprocity (strict reading; 145 candidates wait on this).
- MusicBrainz name collisions disqualify unless the matched link maps to one MusicBrainz artist; a name whose search
  never completed counts as unchecked.
- Event links need the **same billed name** (variants stay separate) and a backing observation (matched link, tied
  platform ID, or the seller's own lineup).
- IDs `pf_<random>`; the registry keys on anchor links, so a later run attaches events only by exact link match.

## Results (December 2026, self-estimated)
2,011 performers on displayable events → 464 candidates → 90 proposed → 88 admitted. Audit of all 88: performers 100%
[95.8–100], anchor links 100% after one normalisation fix (99.47% before), event links 100% [96.7–100]. Vetting sheet:
https://claude.ai/artifact/VAAA3C6sKtrmwFgSbXWj4P.
